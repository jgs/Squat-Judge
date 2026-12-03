"""Verify the implemented guard against cached regressions and the actual worker."""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS','0')


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    from depth_tracking_quality import tracking_geometry_quality
    from normalized_side import prepare_normalized_side
    experiment=read(OUT/'ajustes-con-pedro-20261026.json')
    human=read(OUT/'comparacion-pedro-20261026.json')
    human_index={r['case_id']:r for r in human['rows']}
    rehab_index={r['clip']:r for r in read(ROOT/'output/isotropico-20261023/extracciones.json') if r['split']=='test'}
    source=ROOT/'output/pruebas-atletas-20261023'
    pose_index={r['file']:r['pose'] for r in read(source/'extracciones.json') if 'pose' in r}
    catalog={r['file']:r for r in read(source/'catalogo.json')}
    checks=0
    for group,rows in experiment['rows'].items():
        for row in rows:
            baseline=row['policies']['baseline']
            actual=baseline
            if baseline in ('sufficient','insufficient'):
                path=human_index[row['case_id']]['pose'] if group=='pedro' else (
                    rehab_index[row['clip']]['pose_file'] if group=='rehab26_seen' else pose_index[row['file']])
                with np.load(ROOT/path,allow_pickle=False) as archive:
                    raw,times=archive['raw'],archive['timestamps']
                    size=json.loads(str(archive['metadata']))['upright_size']
                if group=='cfrep_seen':
                    fps=catalog[row['file']]['fps']
                    mask=(times>=row['start_frame']/fps-1e-6)&(times<=row['end_frame']/fps+1e-6)
                    raw,times=raw[mask],times[mask]
                _,quality=prepare_normalized_side(raw,times)
                try:tracking_geometry_quality(raw,times,size,quality['visible_side'])
                except ValueError:actual='not_evaluable'
            assert actual==row['policies']['collapse_guard'],(group,row,actual)
            checks+=1
    from evaluate_depth_video import evaluate
    import tensorflow as tf
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    model=ROOT/human['models']['v4']['path']
    assert hashlib.sha256(model.read_bytes()).hexdigest()==human['models']['v4']['sha256']
    live=[]
    for case in ('Caso 01','Caso 09'):
        row=human_index[case]
        result=evaluate(argparse.Namespace(video=str(ROOT/row['file']),model=str(model),start=row['start'],end=row['end'],
                        roi=None,target_confirmed=True,side_view=True,bottom_visible=True,pose_python=sys.executable,
                        compare_candidate=True))
        if case=='Caso 01':
            assert result['status']=='No evaluable' and result['reason_code']=='unstable_tracking'
            assert 'score_valid' not in result and 'comparison' not in result
        else:
            assert result['score_valid']>=.6 and result['quality']['tracking_geometry_checked']
        live.append(dict(case_id=case,result=result))
        print(case,result['status'],flush=True)
    report=dict(scope='Seen development regressions plus fresh actual worker execution, not independent accuracy.',
                cached_regression_intervals=checks,actual_video_executions=2,
                policy_applied_to_worker=True,model_weights_unchanged=True,results=live)
    (OUT/'control-seguimiento-aplicado-20261026.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print('Regression intervals checked',checks,flush=True)


if __name__=='__main__':main()
