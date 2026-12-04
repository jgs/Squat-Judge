"""Compare genuine reviewer exports against fixed models on exact reviewed intervals."""
import collections
import concurrent.futures
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
PYTHON='C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe'
EXPORT=ROOT/'data/reviews/revision-independiente-20261026/observaciones-c136fa923b1f2567.json'
DATA=ROOT/'data/reviews/revision-independiente-20261026/poses'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def extract(row):
    key=hashlib.sha256(json.dumps([row['file'],row['source_sha256'],row['start'],row['end']],separators=(',',':')).encode()).hexdigest()[:24]
    dest=DATA/(key+'.npz')
    if not dest.exists():
        with dest.with_suffix('.log').open('w',encoding='utf-8') as log:
            try:
                result=subprocess.run([PYTHON,str(ROOT/'extract_depth_pose.py'),str(ROOT/row['file']),str(dest),
                                       '--start',str(row['start']),'--end',str(row['end'])],
                                      stdout=log,stderr=log,cwd=ROOT,timeout=300)
            except subprocess.TimeoutExpired:
                return dict(row,extraction_error='Extraction timeout; log retained')
        if result.returncode:
            return dict(row,extraction_error='Extraction failed; log retained')
    return dict(row,pose=dest.relative_to(ROOT).as_posix(),pose_sha256=hashlib.sha256(dest.read_bytes()).hexdigest())


def infer():
    os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
    os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS','0')
    import numpy as np
    import tensorflow as tf
    from depth_network import load_network
    from normalized_side import prepare_normalized_side
    from isotropic_side import prepare_isotropic_side
    from depth_motion_quality import repetition_motion_quality
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    plan=read(OUT/'plan-previo.json')
    models,thresholds={},{}
    for name,row in plan['models'].items():
        path=ROOT/row['path']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
        meta=read(path.parent/'research-report.json' if name=='mixed_previous' else path.with_suffix('.contract.json'))
        models[name]=load_network(path,meta['selected_units'] if name=='mixed_previous' else meta['architecture']['units'],6)
        thresholds[name]=meta['threshold']
    rows=read(OUT/'extracciones-revision-pedro-20261026.json')
    for row in rows:
        row['predictions']={}
        if 'extraction_error' in row:
            row['predictions']={name:dict(result='not_evaluable',reason=row['extraction_error']) for name in models}
            continue
        with np.load(ROOT/row['pose'],allow_pickle=False) as archive:
            raw,times=archive['raw'],archive['timestamps']
            metadata=json.loads(str(archive['metadata']))
        assert metadata['detector']=='holistic' and metadata['mediapipe_version']=='0.10.21'
        assert np.isfinite(times).all() and (np.diff(times)>0).all()
        assert len(times)==0 or (times.min()>=row['start']-1e-6 and times.max()<=row['end']+1e-6)
        row['raw_frames']=len(raw)
        for name,model in models.items():
            try:
                sequence,quality=(prepare_isotropic_side(raw,*metadata['upright_size'],times) if name=='v6'
                                  else prepare_normalized_side(raw,times))
                quality.update(repetition_motion_quality(sequence))
                scores=model(sequence[None],training=False).numpy()[0]
                assert scores.shape==(2,) and np.isfinite(scores).all() and np.isclose(scores.sum(),1)
                score=float(scores[1])
                row['predictions'][name]=dict(score=score,result='sufficient' if score>=thresholds[name] else 'insufficient' if score<=.4 else 'uncertain',quality=quality)
            except ValueError as error:
                row['predictions'][name]=dict(result='not_evaluable',reason=str(error))
        print(row['case_id'],row['reviewer_label'],{k:v['result'] for k,v in row['predictions'].items()},flush=True)
    summaries={}
    for name in models:
        counts=collections.Counter()
        by_label={label:collections.Counter() for label in ('sufficient','insufficient','not_evaluable')}
        by_domain=collections.defaultdict(collections.Counter)
        for row in rows:
            reference,prediction=row['reviewer_label'],row['predictions'][name]['result']
            by_label[reference][prediction]+=1
            by_domain[row['movement']][prediction]+=1
            if reference=='not_evaluable':counts['unscored_reviewer_uncertainty']+=1
            elif prediction in ('not_evaluable','uncertain'):counts[prediction]+=1
            elif reference==prediction:counts['agreement_with_single_reviewer']+=1
            elif reference=='insufficient':counts['false_acceptance_relative_to_single_reviewer']+=1
            else:counts['false_rejection_relative_to_single_reviewer']+=1
        summaries[name]=dict(total=len(rows),counts=dict(counts),by_reviewer_label={k:dict(v) for k,v in by_label.items()},
                             by_domain={k:dict(v) for k,v in by_domain.items()})
    result=dict(scope='Comparison to genuine user-supplied single-reviewer observations. Selected previously seen development cases, '
                      'not a new blind benchmark or verified expert consensus. Models and thresholds fixed. No training.',
                export_sha256=hashlib.sha256(EXPORT.read_bytes()).hexdigest(),
                observations_received=12,unique_intervals=len(rows),same_reviewer_duplicate=1,
                reviewer_aliases=sorted({a for r in rows for a in r['reviewer_aliases']}),
                pending_review_cases=25-len(rows),models=plan['models'],thresholds=thresholds,
                independent_review_validated=False,training_approved=False,summary=summaries,rows=rows)
    (OUT/'comparacion-pedro-20261026.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(summaries),flush=True)


def main():
    if '--infer' in sys.argv:
        infer();return
    from manual_depth_review import audit_reviews
    catalog=read(OUT/'catalogo-revision-independiente.json')
    export=read(EXPORT)
    audit=audit_reviews(catalog,[export])
    if audit['rejected_observations']:
        raise ValueError('Rejected observations must be resolved before comparison')
    by_file={r['file']:r for r in catalog['rows']}
    rows=[]
    for interval in audit['intervals']:
        if len(interval['observed_labels'])!=1:
            raise ValueError('Conflicting reviews require resolution, no majority vote')
        source=by_file[interval['file']]
        assert hashlib.sha256((ROOT/source['file']).read_bytes()).hexdigest()==source['sha256']
        aliases=sorted({r['reviewer'] for r in export['observations'] if r['file']==interval['file']
                        and r['start']==interval['start'] and r['end']==interval['end']})
        rows.append(dict(file=source['file'],source_sha256=source['sha256'],case_id=source['case_id'],movement=source['movement'],
                         source_identity_group=source['source_identity_group'],reviewer_aliases=aliases,
                         reviewer_label=interval['observed_labels'][0],start=interval['start'],end=interval['end'],
                         canonical_start=source['review_start'],canonical_end=source['review_end'],
                         reviewer_adjusted_boundaries=(interval['start'],interval['end'])!=(source['review_start'],source['review_end'])))
    DATA.mkdir(parents=True,exist_ok=True)
    results=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for future in concurrent.futures.as_completed([pool.submit(extract,row) for row in rows]):
            results.append(future.result())
            (OUT/'extracciones-revision-pedro-20261026.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
            print('Extracted',len(results),len(rows),flush=True)
    subprocess.run([PYTHON,str(Path(__file__)),'--infer'],cwd=ROOT,check=True)


if __name__=='__main__':main()
