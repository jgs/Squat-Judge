"""Preparación común del experimento MediaPipe; sin dependencias de TensorFlow."""
import hashlib
from pathlib import Path

import numpy as np

LANDMARKS = [0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
FEATURE_CONTRACT = {
    'version': 2, 'detector': 'mediapipe_holistic', 'landmarks': LANDMARKS,
    'channels': ['x', 'y', 'z'], 'coordinates': 'image_normalized',
    'centering': 'hip_xyz', 'window': 30,
    'sampling': 'whole_clip_uniform_relative_phase_linear',
    'quality': {'min_visibility': .5, 'max_missing_fraction': .2, 'min_frames': 30},
}


def prepare_sequence(raw, timestamps=None):
    """Remuestrear un clip completo; la fase relativa no estima segundos ni velocidad.

    Archivo sin tiempos: índice de fotograma. Vídeo: POS_MSEC reales. No mezclar
    ventanas de clips ni sustituir confianza por Z. Los huecos cortos se interpolan.
    """
    points = np.asarray(raw, dtype=float)
    if points.ndim != 2 or points.shape[1] != 132 or len(points) < 30 or not np.isfinite(points).all():
        raise ValueError('Se necesitan al menos 30 fotogramas MediaPipe de 33×4 finitos.')
    points = points.reshape(-1, 33, 4)
    if ((points[:, :, 3] < 0) | (points[:, :, 3] > 1)).any():
        raise ValueError('Visibilidad fuera de rango.')
    if ((points[:, :, :2] < 0) | (points[:, :, :2] > 1)).any():
        raise ValueError('Puntos fuera de imagen: revise el encuadre.')
    time = np.arange(len(points), dtype=float) if timestamps is None else np.asarray(timestamps, dtype=float)
    if time.shape != (len(points),) or not np.isfinite(time).all() or (np.diff(time) <= 0).any():
        raise ValueError('Marcas temporales incompletas o no crecientes.')
    good = (points[:, [23, 24, 25, 26], 3] >= .5).all(axis=1)
    if good.sum() < 30 or 1 - good.mean() > .2:
        raise ValueError('Seguimiento insuficiente de caderas o rodillas.')
    indices = np.flatnonzero(good)
    # Un hueco prolongado en el fondo no se puede reconstruir con fiabilidad.
    if len(indices) > 1 and np.diff(indices).max() > max(3, int(len(points) * .1)):
        raise ValueError('Oclusión prolongada: clip no evaluable.')
    xyz = points[good][:, LANDMARKS, :3].copy()
    xyz -= xyz[:, [11, 12], :].mean(axis=1, keepdims=True)
    sample_time = np.linspace(time[good][0], time[good][-1], 30)
    flat = xyz.reshape(-1, 51)
    sequence = np.stack([np.interp(sample_time, time[good], flat[:, col]) for col in range(51)], axis=1)
    return sequence.astype(np.float32), {'frames': len(points), 'usable_frames': int(good.sum()),
                                       'missing_fraction': float(1 - good.mean()),
                                       'time_source': 'frame_index' if timestamps is None else 'video_timestamps'}


def load_dataset(root, preparer=prepare_sequence):
    records = []
    rejected = []
    for label, category in enumerate(('Invalid', 'Valid')):
        for folder in sorted((Path(root) / category).iterdir(), key=lambda p: int(p.name)):
            files = sorted(folder.glob('*.npy'), key=lambda p: int(p.stem))
            numbers = [int(path.stem) for path in files]
            if len(numbers) < 30 or any(b - a != 1 for a, b in zip(numbers, numbers[1:])):
                rejected.append({'clip': f'{category}/{folder.name}', 'reason': 'Fotogramas ausentes o secuencia incompleta.'})
                continue
            raw = np.stack([np.load(path, allow_pickle=False) for path in files])
            digest = hashlib.sha256(np.ascontiguousarray(raw).tobytes()).hexdigest()
            try:
                sequence, quality = preparer(raw)
            except ValueError as error:
                rejected.append({'clip': f'{category}/{folder.name}', 'reason': str(error)})
                continue
            records.append({'clip': f'{category}/{folder.name}', 'group': folder.name,
                            'label': label, 'sha256': digest, 'sequence': sequence, 'quality': quality})
            if len(records) % 30 == 0:
                print(f'Preparados {len(records)} clips', flush=True)
    return records, rejected


def split_records(records, seed=20261002):
    """Mismo número de clip, incluso entre clases, queda en una única partición.

    No hay identificadores de atleta: esto NO prueba independencia por persona.
    Rechazar duplicados en vez de intentar decidir qué etiqueta es correcta.
    """
    hashes = [record['sha256'] for record in records]
    if len(hashes) != len(set(hashes)):
        raise ValueError('Clips duplicados: revisar etiquetas y procedencia antes de entrenar.')
    groups = sorted({record['group'] for record in records}, key=int)
    if len(groups) < 10:
        raise ValueError('Datos insuficientes para tres particiones independientes por clip.')
    np.random.default_rng(seed).shuffle(groups)
    train_end, val_end = int(len(groups) * .7), int(len(groups) * .85)
    assignments = {group: name for name, subset in (
        ('train', groups[:train_end]), ('validation', groups[train_end:val_end]), ('test', groups[val_end:])) for group in subset}
    return {name: [record for record in records if assignments[record['group']] == name]
            for name in ('train', 'validation', 'test')}


def classification_metrics(labels, scores, threshold=.5):
    labels, scores = np.asarray(labels), np.asarray(scores, dtype=float)
    if labels.shape != scores.shape or not len(labels) or not np.isfinite(scores).all():
        raise ValueError('Resultados incompletos o no finitos.')
    if not np.isin(labels, [0, 1]).all() or ((scores < 0) | (scores > 1)).any() or not 0 <= threshold <= 1:
        raise ValueError('Etiquetas o puntuaciones fuera de rango.')
    predicted = scores >= threshold
    tn = int(((labels == 0) & ~predicted).sum())
    fp = int(((labels == 0) & predicted).sum())
    fn = int(((labels == 1) & ~predicted).sum())
    tp = int(((labels == 1) & predicted).sum())
    return {'n': len(labels), 'true_invalid': tn, 'false_accept': fp,
            'false_reject': fn, 'true_valid': tp, 'accuracy': (tn + tp) / len(labels),
            'invalid_count': tn + fp, 'valid_count': fn + tp, 'threshold': float(threshold)}
