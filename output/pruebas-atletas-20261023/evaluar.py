"""Incremental fixed-model evaluation; combined no-rep labels are not depth truth."""

import collections
import hashlib
import importlib.util
import json
import os
import sys
import time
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
    from depth_motion_quality import repetition_motion_quality
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    spec = importlib.util.spec_from_file_location('proposals', ROOT/'output/ampliacion-datos-20261023/contrastar_lote_videos.py')
    proposals = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(proposals)
    models, thresholds, hashes = {}, {}, {}
    for name, folder, file in [
        ('v4', 'depth-mediapipe-v4-normalized-20261023', 'classifier.npz'),
        ('mixed_previous', 'depth-mixed-research-20261023', 'research-classifier.npz'),
        ('participant_only', 'depth-person-balanced-only-20261023', 'research-classifier.npz'),
    ]:
        path = ROOT/'data/models'/folder/file
        meta = json.loads((path.with_suffix('.contract.json') if name == 'v4' else path.parent/'research-report.json').read_text(encoding='utf-8'))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == meta['model_sha256' if name == 'v4' else 'candidate_sha256']
        models[name] = load_network(path, meta['architecture']['units'] if name == 'v4' else meta['selected_units'], 6)
        thresholds[name], hashes[name] = meta['threshold'], digest
    catalog = {r['file']: r for r in json.loads((OUT/'catalogo.json').read_text())}
    views = {r['file']: r for r in json.loads((OUT/'revision-encuadres.json').read_text())}
    results = {}
    while len(results) < len(catalog):
        try:
            extracted = json.loads((OUT/'extracciones.json').read_text())
        except (OSError, json.JSONDecodeError):
            time.sleep(3)
            continue
        for extraction in extracted:
            key = extraction['file']
            if key in results:
                continue
            row = catalog[key]
            result = dict(file=key, previous_duplicate=row['previous_duplicate'], intervals=[], depth_label=None)
            if 'error' in extraction:
                result['error'] = extraction['error']
            else:
                with np.load(ROOT/extraction['pose'], allow_pickle=False) as data:
                    raw, times = data['raw'].copy(), data['timestamps'].copy()
                    metadata = json.loads(str(data['metadata']))
                assert metadata['detector'] == 'holistic' and metadata['mediapipe_version'] == '0.10.21'
                result.update(raw_frames=len(raw), frames_with_pose=int((raw.reshape(-1, 33, 4)[:, :, 3].max(axis=1) > 0).sum()),
                              extracted_end=float(times[-1]) if len(times) else None)
                if views[key]['view'] != 'side_candidate':
                    result['inference_skipped'] = 'Non-side view; tracking diagnostic only'
                elif row['previous_duplicate']:
                    result['inference_skipped'] = 'Exact prior download; no new independent prediction counted'
                elif row.get('publisher_annotation_verified') is False:
                    result['inference_skipped'] = 'Publisher frame segments overlap; excluded pending reconciliation'
                else:
                    intervals = []
                    if row['annotations']:
                        for annotation in row['annotations']:
                            indices = np.flatnonzero((times >= annotation['start']/row['fps']-1e-6) &
                                                     (times <= annotation['end']/row['fps']+1e-6))
                            if len(indices):
                                intervals.append((int(indices[0]), int(indices[-1]), annotation['label'], 'publisher'))
                    elif len(times):
                        fps = 1/float(np.median(np.diff(times))) if len(times) > 1 else row['fps']
                        intervals = [(a, b, None, 'automatic_proposal') for a, b in proposals.standing_proposals(raw, times, fps)]
                        if not intervals and times[-1]-times[0] <= 10:
                            intervals = [(0, len(times)-1, None, 'whole_short_clip_unconfirmed_repetition')]
                    for a, b, label, boundary in intervals:
                        item = dict(start=float(times[a]), end=float(times[b]), raw_frames=b-a+1,
                                    publisher_combined_validity=label, boundary_source=boundary, depth_label=None)
                        try:
                            sequence, quality = prepare_normalized_side(raw[a:b+1], times[a:b+1])
                            quality.update(repetition_motion_quality(sequence))
                            item['quality'], item['predictions'] = quality, {}
                            for name, model in models.items():
                                probability = model(sequence[None], training=False).numpy()[0]
                                if probability.shape != (2,) or not np.isfinite(probability).all() or not np.isclose(probability.sum(), 1):
                                    raise ValueError('Invalid model output')
                                score = float(probability[1])
                                item['predictions'][name] = dict(score=score, result='standard_reference' if score >= thresholds[name]
                                                                else 'shallow_reference' if score <= .4 else 'uncertain')
                        except ValueError as exc:
                            item['no_evaluable'] = str(exc)
                        result['intervals'].append(item)
            results[key] = result
            all_items = [i for r in results.values() for i in r['intervals']]
            source_summary = {}
            for name in models:
                counts = collections.Counter()
                for item in all_items:
                    label = item['publisher_combined_validity']
                    if label is None:
                        continue
                    prefix = 'publisher_valid' if label == 'rep' else 'publisher_combined_invalid_not_depth_truth'
                    counts[prefix+'_total'] += 1
                    counts[prefix+'_'+item.get('predictions', {}).get(name, {}).get('result', 'not_evaluable')] += 1
                source_summary[name] = dict(counts)
            report = dict(scope='New source diagnostics with fixed models; publisher combined validity is not depth-only/IPF ground truth. No training.',
                          tracking_scope='Full-video Holistic reused for intervals; not a fresh detector per repetition in the application.',
                          model_sha256=hashes, thresholds=thresholds, summary=dict(
                              processed=len(results), expected=len(catalog), intervals=len(all_items),
                              evaluable=sum('predictions' in i for i in all_items), source_reference=source_summary),
                          videos=list(results.values()))
            (OUT/'resultados.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
            print(len(results), len(catalog), Path(key).name, len(result['intervals']), flush=True)
        if len(results) < len(catalog):
            time.sleep(3)


if __name__ == '__main__':
    main()
