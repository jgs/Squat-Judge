"""Recargar los pesos exportados y reproducir las puntuaciones de prueba."""
import _raiz  # noqa: F401  (añade la raíz del proyecto a la ruta de importación)
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from depth_network import load_network
from depth_training import FEATURE_CONTRACT, classification_metrics
from visible_side import SIDE_CONTRACT
from normalized_side import NORMALIZED_SIDE_CONTRACT
from rehab26_dataset import REHAB_CONTRACT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', default='data/models/depth-mediapipe-v2-final')
    parser.add_argument('--cache', default='data/models/depth-dataset-v2.npz')
    args = parser.parse_args()
    directory = Path(args.directory)
    contract = json.loads((directory / 'classifier.contract.json').read_text(encoding='utf-8'))
    report = json.loads((directory / 'training-report.json').read_text(encoding='utf-8'))
    if report['prepared_data_sha256'] != hashlib.sha256(Path(args.cache).read_bytes()).hexdigest():
        raise ValueError('La caché de datos no es la utilizada en este entrenamiento.')
    if contract['features'] not in (FEATURE_CONTRACT, SIDE_CONTRACT, NORMALIZED_SIDE_CONTRACT, REHAB_CONTRACT) or contract['model_sha256'] != hashlib.sha256((directory / 'classifier.npz').read_bytes()).hexdigest():
        raise ValueError('Huella o contrato distinto.')
    with np.load(args.cache, allow_pickle=False) as cache:
        metadata = json.loads(str(cache['metadata']))
        lookup = {row['clip']: (row, sequence) for row, sequence in zip(metadata['records'], cache['sequences'])}
    observations = report['test_observations']
    sequences = np.stack([lookup[row['clip']][1] for row in observations])
    labels = [lookup[row['clip']][0]['label'] for row in observations]
    if labels != [row['label'] for row in observations]:
        raise ValueError('Etiquetas de prueba distintas.')
    model = load_network(directory / 'classifier.npz', contract['architecture']['units'], contract['architecture'].get('features', 51))
    scores = model(sequences, training=False).numpy()[:, 1]
    maximum = float(np.max(np.abs(scores - np.asarray([row['score_valid'] for row in observations]))))
    if maximum > 1e-5:
        raise ValueError('El artefacto recargado no reproduce la evaluación.')
    result = {'artifact_verified': True, 'max_score_difference': maximum,
              'test_metrics': classification_metrics(labels, scores, contract['threshold']),
              'competition_valid': None}
    (directory / 'verification.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result))


if __name__ == '__main__':
    main()
