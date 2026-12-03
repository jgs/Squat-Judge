"""Etiquetas de sentadilla superficial de REHAB26, con separación por persona."""
import csv
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np

from normalized_side import NORMALIZED_SIDE_CONTRACT, normalize_visible_sequence
from visible_side import prepare_visible_side

REHAB_CONTRACT = dict(NORMALIZED_SIDE_CONTRACT, version=5, detector='mediapipe_pose',
                      detector_version='0.10.20', pose_model_complexity=1,
                      coordinates='image_normalized_then_isotropic_pixels',
                      task='rehab26_correct_vs_explicit_shallow',
                      source_doi='10.5281/zenodo.23018128')
PEOPLE = {'Honza': 'train', 'Mima': 'train', 'Petra': 'train', 'Terka': 'validation', 'Vasil': 'test'}


def source_label(row):
    errors = {code.strip() for code in (row['error_description'] + ',' + row['additional_errors']).split(',') if code.strip()}
    if row['correctness_score'] == '1':
        if errors:
            raise ValueError('Una etiqueta correcta no puede contener errores simultáneos')
        return 1
    if row['correctness_score'] == '5' and 'ERR_SHALLOW_SQUAT' in errors:
        return 0
    return None


def selected_camera(orientation):
    angle = int(orientation)
    if angle in (0, 10, 20):
        return 3
    if angle in (70, 80, 90):
        return 1
    return None


def prepare_rehab_side(raw, width, height, timestamps=None):
    if (not isinstance(width, (int, float)) or not isinstance(height, (int, float)) or
            isinstance(width, bool) or isinstance(height, bool) or
            not np.isfinite([width, height]).all() or min(width, height) <= 0):
        raise ValueError('Dimensiones de imagen no válidas')
    points = np.asarray(raw, dtype=np.float64).copy()
    if points.ndim != 2 or points.shape[1] != 132:
        raise ValueError('Secuencia MediaPipe incompatible')
    points = points.reshape(-1, 33, 4)
    if not np.isfinite(points).all() or ((points[:, :, 3] < 0) | (points[:, :, 3] > 1)).any():
        raise ValueError('Coordenadas o visibilidades no válidas')
    original_in_frame = ((points[:, :, :2] >= 0) & (points[:, :, :2] <= 1)).all(axis=2)
    points[:, :, 3] = np.where(original_in_frame, points[:, :, 3], 0)
    # Misma unidad para X e Y: evita depender de la forma rectangular de la imagen.
    points[:, :, 0] *= width / max(width, height)
    points[:, :, 1] *= height / max(width, height)
    sequence, quality = prepare_visible_side(points.reshape(-1, 132), timestamps)
    normalized, scale = normalize_visible_sequence(sequence)
    return normalized, dict(quality, torso_scale=scale, scale_normalized=True, aspect_corrected=True)


def prepare_dataset(root):
    root = Path(root)
    with (root / 'Segmentation.csv').open(encoding='utf-8-sig') as stream:
        annotations = list(csv.DictReader(stream, delimiter=';'))
    selected = [row for row in annotations if row['exercise_id'] == '6' and
                source_label(row) is not None and selected_camera(row['person_orientation'])]
    cache, dimensions = {}, {}
    records, rejected = [], []
    for row in selected:
        camera = selected_camera(row['person_orientation'])
        video_id = f'{row["video_id"]}_cam{camera}'
        video = root / 'videos/ex6' / (video_id + '.mp4')
        skeleton = root / 'mediapipe/ex6' / (video_id + '_2d.npy')
        if video_id not in cache:
            cache[video_id] = np.load(skeleton, allow_pickle=False)
            capture = cv2.VideoCapture(str(video))
            try:
                if not capture.isOpened():
                    raise ValueError('Falta un vídeo requerido para verificar dimensiones')
                if capture.get(cv2.CAP_PROP_ORIENTATION_META) not in (0, 360):
                    raise ValueError('Revisar orientación de vídeo y poses antes de preparar')
                dimensions[video_id] = (int(capture.get(cv2.CAP_PROP_FRAME_WIDTH)), int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)))
            finally:
                capture.release()
        first, last = int(row['first_frame']), int(row['last_frame'])
        source = cache[video_id]
        if source.ndim != 3 or source.shape[1:] != (33, 4) or not 0 <= first < last < len(source):
            raise ValueError('Anotación o estructura de poses fuera de rango')
        width, height = dimensions[video_id]
        points = source[first:last+1].copy()
        # El registro declara píxeles, pero los diez NPY descargados contienen
        # coordenadas normalizadas. Confirmado por rango y superposición en vídeo
        # de entrenamiento. No volver a dividir por ancho/alto.
        if not np.isfinite(points).all() or np.percentile(np.abs(points[:, :, :2]), 99) > 2:
            raise ValueError('Revisar el formato de coordenadas de la fuente antes de preparar')
        item = dict(clip=f'{video_id}:{first}-{last}', person=row['person'], split=PEOPLE[row['person']],
                    label=source_label(row), first_frame=first, last_frame=last, camera=camera,
                    orientation=int(row['person_orientation']), width=width, height=height,
                    source_error=row['error_description'], source_correctness=row['correctness_score'],
                    source_coordinates='image_normalized_verified_training_overlay',
                    sha256=hashlib.sha256(np.ascontiguousarray(points).tobytes()).hexdigest())
        try:
            # Tiempo usado solo para fase relativa del esqueleto. No mide velocidad.
            sequence, quality = prepare_rehab_side(points.reshape(-1, 132), width, height)
            records.append(dict(item, sequence=sequence, quality=quality))
        except ValueError as error:
            rejected.append(dict(item, reason=str(error)))
    return records, rejected


def write_prepared(root, output):
    records, rejected = prepare_dataset(root)
    metadata = dict(features=REHAB_CONTRACT, records=[{k: v for k, v in row.items() if k != 'sequence'} for row in records],
                    rejected=rejected, source_labels='Physiotherapist: correct vs ERR_SHALLOW_SQUAT; not IPF',
                    person_split=PEOPLE, source_files={name: hashlib.sha256((Path(root)/name).read_bytes()).hexdigest()
                                                     for name in ['Segmentation.csv', 'Error_types.csv', 'Segmentation.txt']})
    destination = Path(output)
    if destination.exists():
        raise ValueError('No sobrescribir una caché preparada')
    np.savez_compressed(destination, sequences=np.stack([row['sequence'] for row in records]), metadata=json.dumps(metadata))
    return metadata
