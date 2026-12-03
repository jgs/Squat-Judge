"""Freeze the available human reference set and test policies without retraining."""
import collections
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from normalized_side import prepare_normalized_side
from comprobar_coherencia import collapse_diagnostic


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))


def outcome(value):
    return {'standard_reference':'sufficient','shallow_reference':'insufficient'}.get(value,value)


def policies(base,mixed,raw,times,size):
    variants={'baseline':base,'collapse_guard':base,'consensus_guard':base}
    diagnostic=None
    if base in ('sufficient','insufficient'):
        _,quality=prepare_normalized_side(raw,times)
        diagnostic=collapse_diagnostic(raw,times,size,quality['visible_side'])
        if diagnostic['flagged']:variants['collapse_guard']='not_evaluable'
        if mixed!=base:variants['consensus_guard']='uncertain'
    return variants,diagnostic


def metrics(rows):
    result={}
    for policy in ('baseline','collapse_guard','consensus_guard'):
        counts=collections.Counter()
        for row in rows:
            label,pred=row['reference'],row['policies'][policy]
            if label is None:counts['no_depth_reference']+=1
            elif pred in ('uncertain','not_evaluable'):counts[pred]+=1
            elif pred==label:counts['reference_agreement']+=1
            elif label=='insufficient':counts['false_acceptance_against_reference']+=1
            else:counts['false_rejection_against_reference']+=1
        result[policy]=dict(total=len(rows),counts=dict(counts),
            outputs=dict(collections.Counter(r['policies'][policy] for r in rows)))
    return result


def load_pose(path):
    with np.load(ROOT/path,allow_pickle=False) as archive:
        return archive['raw'].copy(),archive['timestamps'].copy(),json.loads(str(archive['metadata']))['upright_size']


def main():
    human=read(OUT/'comparacion-pedro-20261026.json')
    for model in human['models'].values():
        assert hashlib.sha256((ROOT/model['path']).read_bytes()).hexdigest()==model['sha256']
    cohort=[];reference_rows=[]
    for row in human['rows']:
        raw,times,size=load_pose(row['pose'])
        variants,diagnostic=policies(row['predictions']['v4']['result'],row['predictions']['mixed_previous']['result'],raw,times,size)
        cohort.append(dict(case_id=row['case_id'],reference=row['reviewer_label'],policies=variants,geometry_diagnostic=diagnostic))
        reference_rows.append({k:row[k] for k in ('case_id','file','source_sha256','source_identity_group','start','end','reviewer_label','reviewer_aliases','pose','pose_sha256')})
    reference=dict(schema='human_depth_development_reference_v1',review_collection_closed=True,
        supplied_observations=12,unique_intervals=11,unlabelled_not_required=14,
        further_annotations_requested=False,label_source='Single reviewer supplied by user, not consensus.',
        intended_use='Development regression and candidate comparison. Not an independent test after tuning.',
        export_sha256=human['export_sha256'],independent_review_validated=False,training_approved=False,rows=reference_rows)
    (OUT/'referencia-pedro-20261026.json').write_text(json.dumps(reference,indent=2),encoding='utf-8')
    previous=read(ROOT/'output/isotropico-20261023/comparacion-final.json')
    rehab_index={r['clip']:r for r in read(ROOT/'output/isotropico-20261023/extracciones.json') if r['split']=='test'}
    rehab=[]
    for row in previous['rehab26_full_observations']:
        raw,times,size=load_pose(rehab_index[row['clip']]['pose_file'])
        variants,diagnostic=policies(outcome(row['models']['v4_current']['result']),outcome(row['models']['mixed_previous']['result']),raw,times,size)
        rehab.append(dict(clip=row['clip'],reference='sufficient' if row['label']==1 else 'insufficient',
                          policies=variants,geometry_diagnostic=diagnostic))
    source=ROOT/'output/pruebas-atletas-20261023'
    poses={r['file']:r['pose'] for r in read(source/'extracciones.json') if 'pose' in r}
    catalog={r['file']:r for r in read(source/'catalogo.json')}
    external=[];cache={}
    for row in previous['cfrep_intervals']:
        if row['file'] not in cache:cache[row['file']]=load_pose(poses[row['file']])
        raw,times,size=cache[row['file']]
        fps=catalog[row['file']]['fps']
        mask=(times>=row['start_frame']/fps-1e-6)&(times<=row['end_frame']/fps+1e-6)
        variants,diagnostic=policies(outcome(row['models']['v4_current']['result']),outcome(row['models']['mixed_previous']['result']),raw[mask],times[mask],size)
        external.append(dict(file=row['file'],start_frame=row['start_frame'],end_frame=row['end_frame'],
            publisher_combined_validity=row['publisher_combined_validity'],
            reference='sufficient' if row['publisher_combined_validity']=='rep' else None,
            policies=variants,geometry_diagnostic=diagnostic))
    result=dict(scope='Development policy experiments using available Pedro labels plus seen regressions. '
                      'No training, threshold optimization, new people or independent accuracy claim.',
        production_changed=False,model_sha256={name:r['sha256'] for name,r in human['models'].items()},
        policies=dict(collapse_guard='Existing exploratory threshold <0.35 projected limb reference for >=0.08s; abstain when flagged.',
                      consensus_guard='Abstain on v4/mixed disagreement; never turn disagreement into a negative label.'),
        reference_collection_closed=True,
        summary=dict(pedro=metrics(cohort),rehab26_seen=metrics(rehab),
                     cfrep_seen_combined_validity=metrics(external)),
        rows=dict(pedro=cohort,rehab26_seen=rehab,cfrep_seen=external))
    (OUT/'ajustes-con-pedro-20261026.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    for name,summary in result['summary'].items():print(name,json.dumps(summary))


if __name__=='__main__':main()
