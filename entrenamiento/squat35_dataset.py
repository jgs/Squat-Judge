"""Importar coordenadas públicas de Zenodo 19550070, conservando las etiquetas de origen."""
import _raiz  # noqa: F401  (añade la raíz del proyecto a la ruta de importación)
import csv
import hashlib
import io
import re
import zipfile
from pathlib import Path

import numpy as np

from normalized_side import prepare_normalized_side
from depth_motion_quality import repetition_motion_quality

SOURCE = 'https://zenodo.org/records/19550070'
PATTERN = re.compile(r'(?P<folder>00_Standard|01_Err_Shallow)/(?P<person>p\d{2})_(?P<kind>Standard|Shallow)_(?P<rep>\d+)\.csv')
VALIDATION_PEOPLE = {'p05', 'p21', 'p22', 'p23'}
TEST_PEOPLE = {'p06', 'p24', 'p25', 'p26', 'p27', 'p28', 'p29'}


def partition(person):
    if not re.fullmatch(r'p\d{2}', person):
        raise ValueError('Identificador de participante no válido.')
    return 'test' if person in TEST_PEOPLE else 'validation' if person in VALIDATION_PEOPLE else 'train'


def parse_pose_csv(content):
    text = content.decode('utf-8-sig').replace('\r\r\n', '\n')
    reader = csv.DictReader(io.StringIO(text))
    columns = [f'{axis}_{joint}' for joint in range(33) for axis in ('x', 'y', 'z', 'v')]
    if reader.fieldnames != ['Frame', *columns]:
        raise ValueError('Columnas distintas de Frame y 33 puntos MediaPipe x/y/z/v.')
    rows = list(reader)
    try:
        frames = np.array([float(row['Frame']) for row in rows])
        raw = np.array([[float(row[col]) for col in columns] for row in rows], dtype=np.float64)
    except (TypeError, KeyError, ValueError) as error:
        raise ValueError('CSV no numérico o incompleto.') from error
    if len(raw) < 30 or not np.isfinite(raw).all() or not np.isfinite(frames).all() or (np.diff(frames) <= 0).any():
        raise ValueError('Secuencia corta, no finita o fotogramas no crecientes.')
    if ((raw.reshape(-1, 33, 4)[:, :, 3] < 0) | (raw.reshape(-1, 33, 4)[:, :, 3] > 1)).any():
        raise ValueError('Visibilidad fuera de rango.')
    return raw, frames


def read_archive(path):
    records, ignored = [], []
    seen = {}
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            match = PATTERN.fullmatch(entry.filename)
            if not match:
                ignored.append(entry.filename)
                continue
            label = 1 if match['folder'] == '00_Standard' else 0
            if match['kind'] != ('Standard' if label else 'Shallow'):
                raise ValueError('Etiqueta del directorio y nombre contradictorios.')
            if entry.file_size > 8_000_000:
                raise ValueError('CSV inesperadamente grande.')
            content = archive.read(entry)
            digest = hashlib.sha256(content).hexdigest()
            if digest in seen:
                if seen[digest] != (label, match['person']):
                    raise ValueError('Contenido duplicado con etiqueta o persona distinta.')
                continue
            seen[digest] = label, match['person']
            records.append(dict(clip=entry.filename, person=match['person'], label=label,
                                split=partition(match['person']), sha256=digest, content=content))
    return records, ignored


def prepare_dataset(path):
    records, ignored = read_archive(path)
    accepted, rejected, sequences = [], [], []
    for record in records:
        row = {key: value for key, value in record.items() if key != 'content'}
        try:
            raw, frames = parse_pose_csv(record['content'])
            sequence, quality = prepare_normalized_side(raw, frames)
            quality.update(repetition_motion_quality(sequence))
        except ValueError as error:
            rejected.append(dict(row, reason=str(error)))
            continue
        sequences.append(sequence)
        accepted.append(dict(row, quality=quality))
    if not sequences:
        raise ValueError('No hay secuencias utilizables.')
    # Detectar contenido numérico repetido aunque cambie su serialización CSV.
    numeric = {}
    unique, unique_sequences = [], []
    for row, sequence in zip(accepted, sequences):
        digest = hashlib.sha256(sequence.tobytes()).hexdigest()
        if digest in numeric:
            prior = numeric[digest]
            if prior['label'] != row['label'] or prior['person'] != row['person']:
                raise ValueError('Secuencias numéricas repetidas entre etiquetas o personas.')
            rejected.append(dict(row, reason='Duplicado numérico de ' + prior['clip']))
            continue
        numeric[digest] = row
        unique.append(row)
        unique_sequences.append(sequence)
    return np.stack(unique_sequences), dict(source=SOURCE, records=unique, rejected=rejected,
                                            ignored=ignored, source_archive_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest())
