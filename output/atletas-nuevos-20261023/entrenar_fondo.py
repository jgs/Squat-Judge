"""Fit a separate static bottom classifier; Pedro labels are excluded from fitting."""
import collections
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from depth_bottom import locate_bottom,bottom_features
from depth_tracking_quality import tracking_geometry_quality
from depth_motion_quality import repetition_motion_quality
from normalized_side import prepare_normalized_side


def prepare(path):
    with np.load(ROOT/path,allow_pickle=False) as a:
        raw,times=a['raw'],a['timestamps'];meta=json.loads(str(a['metadata']))
    assert meta['detector']=='holistic' and meta['mediapipe_version']=='0.10.21'
    _,q=prepare_normalized_side(raw,times)
    seq,_=prepare_normalized_side(raw,times);repetition_motion_quality(seq)
    tracking_geometry_quality(raw,times,meta['upright_size'],q['visible_side'])
    bottom=locate_bottom(raw,times,meta['upright_size'],q['visible_side'])
    return bottom_features(raw,meta['upright_size'],bottom),bottom


def sigmoid(z):return 1/(1+np.exp(-np.clip(z,-40,40)))


def main():
    source=json.loads((ROOT/'output/isotropico-20261023/extracciones.json').read_text())
    rows=[]
    for r in source:
        row=dict(clip=r['clip'],person=r['person'],split=r['split'],label=r['label'])
        try:row['features'],row['bottom']=prepare(r['pose_file'])
        except ValueError as e:row['excluded']=str(e)
        rows.append(row)
    train=[r for r in rows if r['split']=='train' and 'features' in r]
    validation=[r for r in rows if r['split']=='validation' and 'features' in r]
    assert not ({r['person'] for r in train}&{r['person'] for r in validation})
    people={split:{r['person'] for r in rows if r['split']==split} for split in ('train','validation','test')}
    assert not (people['train']&people['test'] or people['validation']&people['test'])
    x=np.array([r['features'] for r in train]);y=np.array([r['label'] for r in train])
    mirrored=x.copy();mirrored[:,[0,2,4]]*=-1
    x=np.concatenate([x,mirrored]);y=np.tile(y,2)
    mean=x.mean(axis=0);scale=x.std(axis=0);scale[scale<1e-6]=1
    design=np.column_stack([np.ones(len(x)),(x-mean)/scale])
    vx=np.column_stack([np.ones(len(validation)),(np.array([r['features'] for r in validation])-mean)/scale])
    vy=np.array([r['label'] for r in validation])
    weights=np.array([1/(y==label).sum() for label in y]);weights*=len(y)/weights.sum()
    vw=np.array([1/(vy==label).sum() for label in vy]);vw/=vw.sum()
    candidates=[]
    for l2 in (.01,.1,1.,10.):
        beta=np.zeros(7);penalty=np.diag([0]+[l2]*6)
        for _ in range(80):
            p=sigmoid(design@beta)
            gradient=design.T@(weights*(p-y))+penalty@beta
            hessian=design.T@((weights*p*(1-p))[:,None]*design)+penalty+np.eye(7)*1e-8
            step=np.linalg.solve(hessian,gradient);beta-=step
            if np.linalg.norm(step)<1e-8:break
        vp=sigmoid(vx@beta)
        loss=float(-(vw*(vy*np.log(np.clip(vp,1e-9,1))+(1-vy)*np.log(np.clip(1-vp,1e-9,1)))).sum())
        candidates.append((loss,l2,beta))
    loss,l2,beta=min(candidates,key=lambda r:r[:2])
    model_dir=ROOT/'data/models/depth-bottom-v1-20261026';model_dir.mkdir(parents=True,exist_ok=True)
    model=model_dir/'classifier.npz'
    np.savez_compressed(model,mean=mean,scale=scale,coefficients=beta[1:],intercept=beta[0])
    contract=dict(architecture='logistic_bottom_v1',features='median_5_frames_at_observed_hip_bottom_pixel_torso_normalized_6',
        model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),threshold=.6,lower_threshold=.4,
        task='bottom_standard_vs_shallow',label_source='REHAB26 standard vs explicit shallow, not IPF certification',
        selected_l2=l2,validation_loss=loss,classes={'0':'Invalid','1':'Valid'},input_dimensions=6,
        detector='holistic',mediapipe_version='0.10.21',pedro_used_for_training=False)
    model.with_suffix('.contract.json').write_text(json.dumps(contract,indent=2),encoding='utf-8')
    def predict(features):
        score=float(sigmoid(((features-mean)/scale)@beta[1:]+beta[0]))
        return score,'sufficient' if score>=.6 else 'insufficient' if score<=.4 else 'uncertain'
    result=[]
    for r in json.loads((OUT/'comparacion-pedro-20261026.json').read_text())['rows']:
        item=dict(case_id=r['case_id'],label=r['reviewer_label'])
        try:
            features,bottom=prepare(r['pose']);item['score'],item['prediction']=predict(features);item['bottom']=bottom
        except ValueError as e:item.update(prediction='not_evaluable',reason=str(e))
        result.append(item)
    heldout=collections.Counter()
    for r in rows:
        if r['split']!='test':continue
        if 'excluded' in r:heldout['not_evaluable']+=1;continue
        _,prediction=predict(r['features'])
        label='sufficient' if r['label']==1 else 'insufficient'
        heldout['agreement' if prediction==label else 'uncertain' if prediction=='uncertain' else
                'false_acceptance' if label=='insufficient' else 'false_rejection']+=1
    for r in rows:
        if 'features' in r:r['features']=r['features'].tolist()
    counts=collections.Counter('agreement' if r['prediction']==r['label'] else r['prediction'] if r['prediction'] in ('uncertain','not_evaluable') else 'disagreement' for r in result)
    report=dict(scope='New static classifier on bottom observations only. Whole clip used solely for tracking/motion quality and event selection. Seen development sources, no independent accuracy claim.',
        contract=contract,training_eligible=len(train),validation_eligible=len(validation),
        candidates=[dict(validation_loss=a,l2=b) for a,b,_ in candidates],source_records=rows,
        pedro_summary=dict(counts),pedro_rows=result,rehab26_seen_test_summary=dict(heldout))
    (OUT/'modelo-fondo-20261026.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('train',len(train),'validation',len(validation),'L2',l2,'Pedro',dict(counts),flush=True)


if __name__=='__main__':main()
