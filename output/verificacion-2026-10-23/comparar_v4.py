"""Comparación posterior en casos observados; no selecciona pesos ni umbrales."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from depth_network import load_network
from normalized_side import normalize_visible_sequence, prepare_normalized_side
from visible_side import prepare_visible_side
from depth_training import classification_metrics

OUT = Path(__file__).resolve().parent / 'reentrenamiento-v4'
DATA = ROOT / 'data/video-review/external-2026-10-23'
MODELS = {name: ROOT / 'data/models' / folder / 'classifier.npz' for name, folder in (
    ('v3', 'depth-mediapipe-v3-visible-final'), ('v4', 'depth-mediapipe-v4-normalized-20261023'))}
contracts = {name: json.loads(path.with_suffix('.contract.json').read_text(encoding='utf-8')) for name, path in MODELS.items()}
networks = {name: load_network(path, contracts[name]['architecture']['units'], 6) for name, path in MODELS.items()}
for index, start, end in [(1, 8.5, 12.1), (2, 15., 18.5)]:
    output = OUT / f'rohan-rep{index}-pose.npz'
    if not output.exists():
        completed = subprocess.run([sys.executable, str(ROOT / 'extract_depth_pose.py'), str(DATA / 'rohan-squat.mp4'),
                                    str(output), '--start', str(start), '--end', str(end)],
                                   capture_output=True, timeout=300, cwd=ROOT)
        (OUT / f'rohan-rep{index}-extraccion.log').write_bytes(completed.stdout + b'\n' + completed.stderr)
        if completed.returncode:
            raise ValueError('No se pudo extraer una repetición de comparación')
paths = list(OUT.glob('rohan-rep*-pose.npz'))
paths += list((OUT.parent / 'externa').glob('*-pose.npz'))
paths += [ROOT / 'data/video-review/external' / file for file in ['mike-pose.npz', 'rclow-pose-upright.npz']]


def label(score, threshold):
    return 'Clase local válida' if score >= threshold else 'Clase local inválida' if score <= .4 else 'No concluyente'


results = []
for path in sorted(paths):
    with np.load(path, allow_pickle=False) as data:
        raw, times = data['raw'].copy(), data['timestamps'].copy()
    row = dict(case=path.stem, scope='Desarrollo/regresión ya observado, sin etiqueta independiente', results={})
    if path.name.startswith('rohan'):
        row['scope'] = 'Perfil lateral revisado, sin etiqueta independiente'
    for version, preparer in [('v3', prepare_visible_side), ('v4', prepare_normalized_side)]:
        try:
            sequence, quality = preparer(raw, times)
            score = float(networks[version](sequence[None, ...], training=False).numpy()[0, 1])
            row['results'][version] = dict(score=score, label=label(score, contracts[version]['threshold']), quality=quality)
        except ValueError as error:
            row['results'][version] = dict(label='No evaluable', reason=str(error))
    # Prueba controlada de escala sobre coordenadas centradas: no es aumento físico de resolución.
    original, _ = prepare_visible_side(raw, times)
    scale_scores = {version: [] for version in networks}
    for factor in (.65, 1., 1.35):
        scaled = original * factor
        for version in networks:
            values = normalize_visible_sequence(scaled)[0] if version == 'v4' else scaled
            scale_scores[version].append(float(networks[version](values[None, ...], training=False).numpy()[0, 1]))
    row['coordinate_scale_probe'] = dict(factors=[.65, 1., 1.35], scores=scale_scores,
                                         purpose='Invariancia matemática a escala uniforme, no validación física')
    results.append(row)
    print(path.stem, {version: item['label'] for version, item in row['results'].items()}, flush=True)

# Auditoría posterior de atajos con los mismos clips; nunca se utiliza para elegir candidato.
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
directory = MODELS['v4'].parent
manifest = json.loads((directory / 'split-manifest.json').read_text(encoding='utf-8'))
with np.load(ROOT / 'data/models/depth-dataset-v4-normalized-20261023.npz', allow_pickle=False) as data:
    metadata = json.loads(str(data['metadata']))
    lookup = {row['clip']: (row, seq) for row, seq in zip(metadata['records'], data['sequences'])}
audits = {}
for feature in ('first_pose_only', 'frame_count_only'):
    arrays = {}
    for split, records in manifest.items():
        values = [lookup[row['clip']][1][0] if feature == 'first_pose_only' else
                  [lookup[row['clip']][0]['quality']['frames']] for row in records]
        arrays[split] = np.asarray(values), np.array([row['label'] for row in records])
    baseline = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=20261023))
    baseline.fit(*arrays['train'])
    audits[feature] = {split: classification_metrics(y, baseline.predict_proba(x)[:, 1])
                       for split, (x, y) in arrays.items() if split != 'train'}
report = dict(scope='Comparación de desarrollo posterior al entrenamiento; no prueba externa ciega',
              models={name: dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), threshold=contracts[name]['threshold'])
                      for name, path in MODELS.items()}, cases=results, shortcut_audit=audits,
              independent_external_labels=0, external_accuracy=None)
(OUT / 'comparacion.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
print('Auditoría de atajos:', json.dumps(audits), flush=True)
