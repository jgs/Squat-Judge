"""Auditoría de atajos del conjunto; no modifica ni selecciona el clasificador."""
import _raiz  # noqa: F401  (añade la raíz del proyecto a la ruta de importación)
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from depth_training import classification_metrics


def main():
    directory = Path('data/models/depth-mediapipe-v2-final')
    manifest = json.loads((directory / 'split-manifest.json').read_text(encoding='utf-8'))
    with np.load('data/models/depth-dataset-v2.npz', allow_pickle=False) as archive:
        metadata = json.loads(str(archive['metadata']))
        lookup = {row['clip']: (row, seq) for row, seq in zip(metadata['records'], archive['sequences'])}
    results = {}
    for feature in ('first_pose_only', 'frame_count_only'):
        arrays = {}
        for split, rows in manifest.items():
            x = [lookup[row['clip']][1][0] if feature == 'first_pose_only'
                 else [lookup[row['clip']][0]['quality']['frames']] for row in rows]
            arrays[split] = np.asarray(x), np.array([row['label'] for row in rows])
        baseline = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, random_state=20261002))
        baseline.fit(*arrays['train'])
        results[feature] = {split: classification_metrics(y, baseline.predict_proba(x)[:, 1])
                            for split, (x, y) in arrays.items() if split != 'train'}
    report = {'purpose': 'auditoría posterior; no utilizada para elegir modelo ni umbral', 'baselines': results,
              'interpretation': 'Un resultado alto con postura inicial o duración sugiere atajos de captura; no prueba juicio anatómico de profundidad.'}
    (directory / 'shortcut-audit.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
