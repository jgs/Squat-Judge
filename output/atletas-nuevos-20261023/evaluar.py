"""Fixed-model external cohort audit. Visual labels are explicitly provisional."""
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
    from normalized_side import prepare_normalized_side
    from isotropic_side import prepare_isotropic_side
    from depth_motion_quality import repetition_motion_quality

    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    plan = json.loads((OUT/'plan-previo.json').read_text())
    review_path = OUT/'revision-visual-previa.json'
    review = json.loads(review_path.read_text())
    references = {(r['participant_group'], r['rep']): r for r in review['labels']}
    models, thresholds = {}, {}
    for name, row in plan['models'].items():
        path = ROOT/row['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256']
        metadata_path = path.parent/'research-report.json' if name == 'mixed_previous' else path.with_suffix('.contract.json')
        meta = json.loads(metadata_path.read_text())
        assert row['sha256'] == meta['candidate_sha256' if name == 'mixed_previous' else 'model_sha256']
        models[name] = load_network(path, meta['selected_units'] if name == 'mixed_previous' else meta['architecture']['units'], 6)
        thresholds[name] = meta['threshold']

    extraction = {r['file']: r for r in json.loads((OUT/'extracciones.json').read_text())}
    videos = []
    for row in json.loads((OUT/'catalogo.json').read_text()):
        if not row['cohort']:
            continue
        record = dict(file=row['file'], participant_group=row['participant_group'], intervals=[])
        extracted = extraction.get(row['file'])
        if extracted is None:
            record['pending_extraction'] = True
            videos.append(record)
            continue
        if 'error' in extracted:
            record['error'] = extracted['error']
            videos.append(record)
            continue
        with np.load(ROOT/extracted['pose'], allow_pickle=False) as archive:
            raw, times = archive['raw'].copy(), archive['timestamps'].copy()
            metadata = json.loads(str(archive['metadata']))
        assert metadata['detector'] == 'holistic' and metadata['mediapipe_version'] == '0.10.21'
        assert np.isfinite(times).all() and (np.diff(times) > 0).all()
        record['frames'] = len(raw)
        record['extraction'] = metadata
        for annotation in row['annotations']:
            item = dict(annotation, predictions={})
            reference = references.get((row['participant_group'], annotation['rep']))
            item['provisional_visual_reference'] = reference['label'] if reference else None
            item['visual_audit_selected'] = reference is not None
            indices = np.flatnonzero((times >= annotation['start']-1e-6) & (times <= annotation['end']+1e-6))
            item['raw_frames'] = len(indices)
            for name, model in models.items():
                try:
                    if name == 'v6':
                        sequence, quality = prepare_isotropic_side(raw[indices], *metadata['upright_size'], times[indices])
                    else:
                        sequence, quality = prepare_normalized_side(raw[indices], times[indices])
                    quality.update(repetition_motion_quality(sequence))
                    scores = model(sequence[None], training=False).numpy()[0]
                    assert scores.shape == (2,) and np.isfinite(scores).all() and np.isclose(scores.sum(), 1)
                    score = float(scores[1])
                    item['predictions'][name] = dict(score=score, quality=quality,
                        result='standard_reference' if score >= thresholds[name] else
                               'shallow_reference' if score <= .4 else 'uncertain')
                except ValueError as error:
                    item['predictions'][name] = dict(result='not_evaluable', reason=str(error))
            record['intervals'].append(item)
        videos.append(record)
        print(row['participant_group'], len(record['intervals']), flush=True)

    intervals = [i for v in videos for i in v['intervals']]
    summary = {}
    for name in models:
        all_counts = collections.Counter(i['predictions'][name]['result'] for i in intervals)
        audit_counts = collections.Counter()
        for item in intervals:
            if not item['visual_audit_selected']:
                continue
            label = item['provisional_visual_reference']
            result = item['predictions'][name]['result']
            if label is None:
                audit_counts['unscored_visual_ambiguity'] += 1
            elif result in ('uncertain', 'not_evaluable'):
                audit_counts[result] += 1
            elif result == label:
                audit_counts['agreement_with_provisional_visual_reference'] += 1
            elif label == 'shallow_reference':
                audit_counts['apparent_false_acceptance_requires_independent_review'] += 1
            else:
                audit_counts['apparent_false_rejection_requires_independent_review'] += 1
        summary[name] = dict(all_intervals=dict(all_counts), provisional_visual_audit=dict(audit_counts))
    result = dict(scope='New external source, fixed models. No expert depth labels. '
                        'Assistant visual agreement is exploratory, not validated accuracy or IPF certification.',
                  tracking_scope='Full-video Holistic state reused across intervals, not fresh application extraction per repetition.',
                  expected_participant_ids=20, expected_intervals=100,
                  processed_participants=sum(bool(v['intervals']) for v in videos), processed_intervals=len(intervals),
                  plan_sha256=hashlib.sha256((OUT/'plan-previo.json').read_bytes()).hexdigest(),
                  provisional_review_sha256=hashlib.sha256(review_path.read_bytes()).hexdigest(),
                  models=plan['models'], thresholds=thresholds, summary=summary, videos=videos)
    (OUT/'resultados.json').write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
