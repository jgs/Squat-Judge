"""Compare saved retrainings without modifying or selecting production weights."""

import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

OUT = Path(__file__).resolve().parent
BUNDLES = {
    'v4': 'depth-mediapipe-v4-normalized-20261023',
    'mixed_previous': 'depth-mixed-research-20261023',
    'participant_and_time': 'depth-participant-balanced-20261023',
    'participant_only': 'depth-person-balanced-only-20261023',
    'time_only': 'depth-time-augmented-only-20261023',
}


def main():
    import numpy as np
    import tensorflow as tf
    from depth_augmentation import temporal_warp
    from depth_network import load_network
    from train_squat35 import outcomes
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    with np.load(ROOT/'data/datasets/squat35/mixed-development-v4.npz', allow_pickle=False) as cache:
        x = cache['sequences'].copy()
        records = json.loads(str(cache['metadata']))['records']
    index = {s: [i for i, r in enumerate(records) if r['split'] == s] for s in ('train', 'validation', 'test')}
    hashes = {s: {hashlib.sha256(x[i].tobytes()).hexdigest() for i in indices} for s, indices in index.items()}
    cross_duplicates = {a+'/'+b: len(hashes[a] & hashes[b]) for a, b in [('train', 'validation'), ('train', 'test'), ('validation', 'test')]}
    if any(cross_duplicates.values()):
        raise ValueError('Exact normalized sequences overlap partitions')
    result = {'scope': 'Already-observed development/regression; source labels are not independent IPF judgments',
              'models': {}, 'normalized_cross_partition_duplicates': cross_duplicates,
              'production_weights_changed': False, 'comparison_weights_changed': False}
    for name, folder in BUNDLES.items():
        directory = ROOT/'data/models'/folder
        if name == 'v4':
            weights = directory/'classifier.npz'
            report = json.loads(weights.with_suffix('.contract.json').read_text())
            units, threshold = report['architecture']['units'], report['threshold']
        else:
            weights = directory/'research-classifier.npz'
            report = json.loads((directory/'research-report.json').read_text(encoding='utf-8'))
            units, threshold = report['selected_units'], report['threshold']
            assert hashlib.sha256(weights.read_bytes()).hexdigest() == report['candidate_sha256']
        network = load_network(weights, units, 6)
        scores = network(x, training=False).numpy()[:, 1]
        item = {'sha256': hashlib.sha256(weights.read_bytes()).hexdigest(), 'threshold': threshold,
                'units': units, 'partitions': {}}
        for split, indices in index.items():
            labels = np.array([records[i]['label'] for i in indices])
            split_scores = scores[indices]
            sources = np.array([records[i]['source_dataset'] for i in indices])
            people = np.array([records[i]['person'] for i in indices])
            item['partitions'][split] = dict(
                overall=outcomes(labels, split_scores, threshold),
                by_source={s: outcomes(labels[sources == s], split_scores[sources == s], threshold) for s in np.unique(sources)},
                by_person={p: outcomes(labels[people == p], split_scores[people == p], threshold) for p in np.unique(people)},
            )
        test_x = x[index['test']]
        def classify(s):
            return np.where(s >= threshold, 1, np.where(s <= .4, 0, -1))
        original = classify(scores[index['test']])
        changes = np.zeros(len(test_x), dtype=int)
        for seed in range(5):
            warped = temporal_warp(test_x, np.random.default_rng(700 + seed))
            changes += classify(network(warped, training=False).numpy()[:, 1]) != original
        item['time_consistency_diagnostic'] = {
            'original_intervals': len(test_x), 'variants_per_interval': 5,
            'intervals_with_any_changed_prediction': int((changes > 0).sum()),
            'scope': 'Prediction consistency only; interpolated variants are not new labeled examples or new people',
        }
        result['models'][name] = item
        print(name, item['partitions']['test']['overall'], flush=True)
    (OUT/'comparacion-final.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
