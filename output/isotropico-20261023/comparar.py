"""Fixed-model transfer and coordinate invariance; external labels are not IPF truth."""

import collections
import hashlib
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
    from isotropic_side import prepare_isotropic_side
    from normalized_side import prepare_normalized_side
    from depth_motion_quality import repetition_motion_quality
    from train_squat35 import outcomes
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    with np.load(ROOT/'data/datasets/rehab26/isotropic-local/prepared.npz', allow_pickle=False) as data:
        control_x, iso_x = data['control'].copy(), data['isotropic'].copy()
        records = json.loads(str(data['metadata']))['records']
    test_ids = [i for i, r in enumerate(records) if r['split'] == 'test']
    labels = np.array([records[i]['label'] for i in test_ids])
    models = {}
    for name, folder, representation, artifact in [
        ('v4_current', 'depth-mediapipe-v4-normalized-20261023', 'control', 'classifier.npz'),
        ('mixed_previous', 'depth-mixed-research-20261023', 'control', 'research-classifier.npz'),
        ('fresh_control', 'depth-holistic-aspect-control-20261023', 'control', 'classifier.npz'),
        ('isotropic_v6', 'depth-holistic-isotropic-v6-20261023', 'isotropic', 'classifier.npz'),
    ]:
        path = ROOT/'data/models'/folder/artifact
        if name == 'v4_current':
            meta = json.loads(path.with_suffix('.contract.json').read_text())
            units = meta['architecture']['units']
        else:
            meta = json.loads((path.parent/'research-report.json').read_text())
            units = meta['selected_units']
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == meta.get('model_sha256', meta.get('candidate_sha256'))
        models[name] = dict(network=load_network(path, units, 6), representation=representation,
                            threshold=meta['threshold'], sha256=digest)

    def predict(model, sequence):
        probs = model['network'](sequence[None], training=False).numpy()[0]
        assert probs.shape == (2,) and np.isfinite(probs).all() and np.isclose(probs.sum(), 1)
        score = float(probs[1])
        return dict(score=score, result='standard_reference' if score >= model['threshold'] else
                    'shallow_reference' if score <= .4 else 'uncertain')

    heldout = {}
    for name, model in models.items():
        sequences = iso_x if model['representation'] == 'isotropic' else control_x
        scores = model['network'](sequences[test_ids], training=False).numpy()[:, 1]
        heldout[name] = outcomes(labels, scores, model['threshold'])
    full_heldout = {name: dict(total=0, correct=0, errors=0, uncertain=0, not_evaluable=0, false_accepts=0,
                               false_rejects=0, shallow=0, standard=0) for name in models}
    full_observations = []
    for row in json.loads((OUT/'extracciones.json').read_text()):
        if row['split'] != 'test':
            continue
        item = dict(clip=row['clip'], label=row['label'], models={})
        with np.load(ROOT/row['pose_file'], allow_pickle=False) as data:
            raw, times = data['raw'].copy(), data['timestamps'].copy()
            width, height = json.loads(str(data['metadata']))['upright_size']
        for name, model in models.items():
            counts = full_heldout[name]
            counts['total'] += 1
            counts['shallow' if row['label'] == 0 else 'standard'] += 1
            try:
                sequence, quality = (prepare_isotropic_side(raw, width, height, times)
                                     if model['representation'] == 'isotropic' else prepare_normalized_side(raw, times))
                quality.update(repetition_motion_quality(sequence))
                prediction = predict(model, sequence)
                item['models'][name] = prediction
                decision = {'standard_reference': 1, 'shallow_reference': 0, 'uncertain': None}[prediction['result']]
                if decision is None:
                    counts['uncertain'] += 1
                elif decision == row['label']:
                    counts['correct'] += 1
                else:
                    counts['errors'] += 1
                    counts['false_accepts' if row['label'] == 0 else 'false_rejects'] += 1
            except ValueError as exc:
                counts['not_evaluable'] += 1
                item['models'][name] = dict(result='not_evaluable', reason=str(exc))
        full_observations.append(item)
    sources = ROOT/'output/pruebas-atletas-20261023'
    catalog = json.loads((sources/'catalogo.json').read_text())
    poses = {r['file']: r for r in json.loads((sources/'extracciones.json').read_text())}
    external = []
    for row in catalog:
        if not row.get('publisher_annotation_verified') or row['previous_duplicate']:
            continue
        with np.load(ROOT/poses[row['file']]['pose'], allow_pickle=False) as data:
            raw, times = data['raw'].copy(), data['timestamps'].copy()
            metadata = json.loads(str(data['metadata']))
        width, height = metadata['upright_size']
        for annotation in row['annotations']:
            mask = (times >= annotation['start']/row['fps']-1e-6) & (times <= annotation['end']/row['fps']+1e-6)
            item = dict(file=row['file'], start_frame=annotation['start'], end_frame=annotation['end'],
                        publisher_combined_validity=annotation['label'], depth_only_label=None, models={})
            for name, model in models.items():
                try:
                    sequence, quality = (prepare_isotropic_side(raw[mask], width, height, times[mask])
                                         if model['representation'] == 'isotropic' else prepare_normalized_side(raw[mask], times[mask]))
                    quality.update(repetition_motion_quality(sequence))
                    item['models'][name] = dict(predict(model, sequence), quality=quality)
                except ValueError as exc:
                    item['models'][name] = dict(result='not_evaluable', reason=str(exc))
            external.append(item)
    external_summary = {}
    for name in models:
        external_summary[name] = {label: dict(collections.Counter(item['models'][name]['result'] for item in external
                                                               if item['publisher_combined_validity'] == label))
                                  for label in ('rep', 'no-rep')}
    invariance = {name: dict(variants=0, prediction_changes=0, max_sequence_difference=0., max_score_difference=0.) for name in models}
    for i in test_ids:
        row = records[i]
        with np.load(ROOT/row['pose_file'], allow_pickle=False) as data:
            raw, times = data['raw'].copy(), data['timestamps'].copy()
            width, height = json.loads(str(data['metadata']))['upright_size']
        for new_width, new_height, pad_x, pad_y in [(2*width, height, width/2, 0), (width, 2*height, 0, height/2)]:
            transformed = raw.reshape(-1, 33, 4).copy()
            originally_in_frame = ((transformed[:, :, :2] >= 0) & (transformed[:, :, :2] <= 1)).all(axis=2)
            transformed[:, :, 3] = np.where(originally_in_frame, transformed[:, :, 3], 0)
            transformed[:, :, 0] = (transformed[:, :, 0]*width+pad_x)/new_width
            transformed[:, :, 1] = (transformed[:, :, 1]*height+pad_y)/new_height
            transformed = transformed.reshape(-1, 132)
            for name, model in models.items():
                original = iso_x[i] if model['representation'] == 'isotropic' else control_x[i]
                altered = (prepare_isotropic_side(transformed, new_width, new_height, times)[0]
                           if model['representation'] == 'isotropic' else prepare_normalized_side(transformed, times)[0])
                before, after = predict(model, original), predict(model, altered)
                result = invariance[name]
                result['variants'] += 1
                result['prediction_changes'] += before['result'] != after['result']
                result['max_sequence_difference'] = max(result['max_sequence_difference'], float(np.max(np.abs(original-altered))))
                result['max_score_difference'] = max(result['max_score_difference'], abs(before['score']-after['score']))
    report = dict(scope='Already-observed development/regression. CFRep entirely excluded from training/selection. Not IPF accuracy.',
                  models={name: {k: v for k, v in m.items() if k != 'network'} for name, m in models.items()},
                  rehab26_paired_heldout=heldout, rehab26_full_heldout=full_heldout,
                  rehab26_full_observations=full_observations, cfrep_summary=external_summary, cfrep_intervals=external,
                  coordinate_padding_invariance=invariance,
                  invariance_scope='Synthetic coordinate transformation preserving original visibility and masking originally out-of-frame points; not new footage/people or detector invariance',
                  source_identity_overlap='Real identities across anonymous sources cannot be verified', production_changed=False)
    (OUT/'comparacion-final.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(dict(heldout=heldout, cfrep=external_summary, invariance=invariance)), flush=True)


if __name__ == '__main__':
    main()
