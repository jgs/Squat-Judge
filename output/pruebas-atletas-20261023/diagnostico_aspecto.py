"""Coordinate sensitivity on one video; not an alternative production pipeline."""

import json
import os
import sys
from pathlib import Path

os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))


def main():
    import numpy as np
    import tensorflow as tf
    from depth_network import load_network
    from normalized_side import prepare_normalized_side, normalize_visible_sequence
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    row = next(r for r in json.loads((OUT/'catalogo.json').read_text()) if Path(r['file']).stem == 'squat_side_m32_9_3')
    extraction = next(r for r in json.loads((OUT/'extracciones.json').read_text()) if r['file'] == row['file'])
    with np.load(ROOT/extraction['pose'], allow_pickle=False) as data:
        raw, times = data['raw'].copy(), data['timestamps'].copy()
        metadata = json.loads(str(data['metadata']))
    sequences = []
    for a in row['annotations']:
        mask = (times >= a['start']/row['fps']-1e-6) & (times <= a['end']/row['fps']+1e-6)
        sequences.append(prepare_normalized_side(raw[mask], times[mask])[0])
    sequences = np.stack(sequences)
    width, height = metadata['upright_size']
    result = dict(scope='Sensitivity to x/y coordinate aspect on a previously observed video; not accuracy, not a deployed correction.',
                  source_file=row['file'], image_size=[width, height], intervals=len(sequences), factors=[])
    models = {}
    for name, folder in [('v4', 'depth-mediapipe-v4-normalized-20261023'),
                         ('mixed_previous', 'depth-mixed-research-20261023'),
                         ('participant_only', 'depth-person-balanced-only-20261023')]:
        directory = ROOT/'data/models'/folder
        path = directory/('classifier.npz' if name == 'v4' else 'research-classifier.npz')
        meta = json.loads((path.with_suffix('.contract.json') if name == 'v4' else directory/'research-report.json').read_text(encoding='utf-8'))
        models[name] = (load_network(path, meta['architecture']['units'] if name == 'v4' else meta['selected_units'], 6), meta['threshold'])
    for factor in (height/width, 1., width/height):
        modified = sequences.copy()
        modified[:, :, ::2] *= factor
        modified = np.stack([normalize_visible_sequence(s)[0] for s in modified])
        item = dict(x_coordinate_factor=factor, results={})
        for name, (model, threshold) in models.items():
            scores = model(modified, training=False).numpy()[:, 1]
            item['results'][name] = dict(standard=int((scores >= threshold).sum()),
                                         shallow=int((scores <= .4).sum()),
                                         uncertain=int(((scores > .4) & (scores < threshold)).sum()),
                                         scores=scores.tolist())
        result['factors'].append(item)
    (OUT/'sensibilidad-aspecto.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
