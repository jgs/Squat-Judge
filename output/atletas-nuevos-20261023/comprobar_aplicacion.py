"""Fresh per-repetition Holistic extraction on the preselected 20-person sample."""
import concurrent.futures
import hashlib
import json
import subprocess
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PYTHON = 'C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe'
DATA = ROOT/'data/datasets/atletas-nuevos-20261023/fresh-third-reps'


def extract(job):
    row, interval = job
    dest = DATA/(row['participant_group']+'.npz')
    if not dest.exists():
        with dest.with_suffix('.log').open('w', encoding='utf-8') as log:
            result = subprocess.run([PYTHON, str(ROOT/'extract_depth_pose.py'), str(ROOT/row['file']),
                                     str(dest), '--start', str(interval['start']), '--end', str(interval['end'])],
                                    stdout=log, stderr=log, cwd=ROOT, timeout=300)
        if result.returncode:
            return dict(participant_group=row['participant_group'], error='Extraction failed; log retained')
    return dict(participant_group=row['participant_group'], source=row['file'],
                start=interval['start'], end=interval['end'], pose=dest.relative_to(ROOT).as_posix(),
                sha256=hashlib.sha256(dest.read_bytes()).hexdigest())


def infer():
    import collections
    import os
    os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
    os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')
    sys.path.insert(0, str(ROOT))
    import numpy as np
    import tensorflow as tf
    from depth_network import load_network
    from normalized_side import prepare_normalized_side
    from isotropic_side import prepare_isotropic_side
    from depth_motion_quality import repetition_motion_quality
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    plan = json.loads((OUT/'plan-previo.json').read_text())
    references = {r['participant_group']: r['label'] for r in json.loads((OUT/'revision-visual-previa.json').read_text())['labels']}
    models, thresholds = {}, {}
    for name, row in plan['models'].items():
        path = ROOT/row['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row['sha256']
        meta = json.loads((path.parent/'research-report.json' if name == 'mixed_previous' else path.with_suffix('.contract.json')).read_text())
        models[name] = load_network(path, meta['selected_units'] if name == 'mixed_previous' else meta['architecture']['units'], 6)
        thresholds[name] = meta['threshold']
    rows = json.loads((OUT/'extracciones-fresh.json').read_text())
    for row in rows:
        row['reference'] = references[row['participant_group']]
        row['predictions'] = {}
        if 'error' in row:
            continue
        with np.load(ROOT/row['pose'], allow_pickle=False) as archive:
            raw, times = archive['raw'], archive['timestamps']
            meta = json.loads(str(archive['metadata']))
        assert meta['detector'] == 'holistic' and meta['mediapipe_version'] == '0.10.21'
        row['raw_frames'] = len(raw)
        for name, model in models.items():
            try:
                seq, quality = (prepare_isotropic_side(raw, *meta['upright_size'], times) if name == 'v6'
                                else prepare_normalized_side(raw, times))
                quality.update(repetition_motion_quality(seq))
                scores = model(seq[None], training=False).numpy()[0]
                assert np.isfinite(scores).all() and np.isclose(scores.sum(), 1)
                score = float(scores[1])
                row['predictions'][name] = dict(score=score, quality=quality,
                    result='standard_reference' if score >= thresholds[name] else 'shallow_reference' if score <= .4 else 'uncertain')
            except ValueError as error:
                row['predictions'][name] = dict(result='not_evaluable', reason=str(error))
    summary = {}
    for name in models:
        counts = collections.Counter()
        distribution = collections.Counter()
        for row in rows:
            prediction = row['predictions'].get(name, {'result': 'not_evaluable'})['result']
            distribution[prediction] += 1
            reference = row['reference']
            if reference is None:
                counts['unscored_visual_ambiguity'] += 1
            elif prediction in ('not_evaluable', 'uncertain'):
                counts[prediction] += 1
            elif prediction == reference:
                counts['agreement_with_provisional_visual_reference'] += 1
            elif reference == 'shallow_reference':
                counts['apparent_false_acceptance_requires_independent_review'] += 1
            else:
                counts['apparent_false_rejection_requires_independent_review'] += 1
        summary[name] = dict(all_twenty=dict(distribution), provisional_visual_audit=dict(counts))
    report = dict(scope='Fresh detector per selected repetition, matching application extraction/preparation/motion gates. '
                        'Provisional assistant visual references are not independent expert ground truth.',
                  model_sha256={k:v['sha256'] for k,v in plan['models'].items()}, thresholds=thresholds,
                  summary=summary, rows=rows)
    (OUT/'comprobacion-aplicacion.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(summary), flush=True)


def main():
    if '--infer' in sys.argv:
        infer()
        return
    DATA.mkdir(parents=True, exist_ok=True)
    jobs = [(r, next(i for i in r['annotations'] if i['rep'] == 3))
            for r in json.loads((OUT/'catalogo.json').read_text()) if r['cohort']]
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for future in concurrent.futures.as_completed([pool.submit(extract, j) for j in jobs]):
            result = future.result()
            results.append(result)
            (OUT/'extracciones-fresh.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
            print(len(results), len(jobs), result['participant_group'], flush=True)
    subprocess.run([PYTHON, str(Path(__file__)), '--infer'], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
