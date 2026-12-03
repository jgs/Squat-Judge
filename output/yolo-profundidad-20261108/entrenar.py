"""Fit on three people; select exclusively on Terka; only then evaluate Vasil/Pedro."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from depth_yolo import FEATURES,features,predict
from live_pose import YOLO_SHA256

def sigmoid(x):return 1/(1+np.exp(-np.clip(x,-40,40)))

def fit(x,y,c):
    mean=x.mean(axis=0);scale=x.std(axis=0);scale[scale<1e-6]=1
    a=np.column_stack(((x-mean)/scale,np.ones(len(x))))
    weights=np.where(y==1,len(y)/(2*sum(y==1)),len(y)/(2*sum(y==0)))
    penalty=np.diag([1/c]*6+[0.]);coef=np.zeros(7)
    def loss(v):return float((weights*(np.logaddexp(0,a@v)-y*(a@v))).sum()+.5*v@penalty@v)
    for _ in range(100):
        p=sigmoid(a@coef);gradient=a.T@(weights*(p-y))+penalty@coef
        hessian=a.T@((weights*p*(1-p))[:,None]*a)+penalty+np.eye(7)*1e-9
        step=np.linalg.solve(hessian,gradient);rate=1.
        while rate>1e-8 and loss(coef-rate*step)>loss(coef):rate*=.5
        coef-=rate*step
        if np.linalg.norm(rate*step)<1e-8:break
    return dict(mean=mean,scale=scale,coefficients=coef[:6],intercept=np.asarray(coef[6]))

def score(model,x):return float(sigmoid(((x-model['mean'])/model['scale'])@model['coefficients']+model['intercept']))

def metrics(rows):
    result=dict(n=len(rows),correct=0,false_acceptance=0,false_rejection=0,uncertain=0,not_evaluable=0)
    for row in rows:
        actual='sufficient' if row['label']==1 else 'insufficient';v=row['result']['verdict']
        key='correct' if actual==v else v if v in ('uncertain','not_evaluable') else 'false_acceptance' if v=='sufficient' else 'false_rejection'
        result[key]+=1
    result['coverage']=(result['correct']+result['false_acceptance']+result['false_rejection'])/len(rows)
    return result

def main():
    protocol=json.loads((OUT/'protocolo.json').read_text())
    rows=json.loads((OUT/'ventanas.json').read_text());assert len(rows)==181
    for split,key in [('train','train_people'),('validation','validation_people'),('test','test_people')]:
        assert {r['person'] for r in rows if r['split']==split}==set(protocol[key])
    for row in rows:
        try:row['x']=features(row['window'] or [],row['side'])[0]
        except ValueError as error:row['error']=str(error)
    train=[r for r in rows if r['split']=='train' and 'x' in r]
    validation=[r for r in rows if r['split']=='validation']
    x=np.asarray([r['x'] for r in train]);y=np.asarray([r['label'] for r in train])
    grid=[];models={}
    for c in protocol['C_grid']:
        model=fit(x,y,c);models[c]=model
        for lower in protocol['lower_grid']:
            for upper in protocol['upper_grid']:
                predictions=[dict(label=r['label'],result=dict(verdict='not_evaluable' if 'x' not in r else
                             'sufficient' if score(model,r['x'])>=upper else 'insufficient' if score(model,r['x'])<=lower else 'uncertain')) for r in validation]
                m=metrics(predictions);class_metrics={str(label):metrics([r for r in predictions if r['label']==label]) for label in (0,1)}
                eligible=m['coverage']>=protocol['validation_min_binary_coverage'] and all(v['coverage']>=protocol['validation_min_binary_coverage_each_class'] for v in class_metrics.values())
                utility=np.mean([(v['correct']-.5*v['false_rejection']-.2*(v['uncertain']+v['not_evaluable']))/v['n'] for v in class_metrics.values()])
                grid.append(dict(C=c,lower=lower,upper=upper,eligible=eligible,metrics=m,class_metrics=class_metrics,
                                 false_acceptance_rate=class_metrics['0']['false_acceptance']/class_metrics['0']['n'],utility=utility))
    eligible=[r for r in grid if r['eligible']]
    if not eligible:
        (OUT/'seleccion.json').write_text(json.dumps(dict(grid=grid,selected=None,reason='No validation candidate meets frozen coverage requirements'),indent=2))
        raise RuntimeError('No eligible candidate: do not activate')
    selected=min(eligible,key=lambda r:(r['false_acceptance_rate'],-r['utility'],-r['metrics']['coverage'],r['C'],r['lower'],r['upper']))
    path=ROOT/'data/models/depth-yolo-bottom-v1-20261108/classifier.npz';path.parent.mkdir(parents=True,exist_ok=True)
    np.savez_compressed(path,**models[selected['C']])
    contract=dict(architecture='logistic_yolo_bottom_v1',features=FEATURES,pose_sha256=YOLO_SHA256,
                  model_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),threshold=selected['upper'],lower_threshold=selected['lower'],
                  task=protocol['task'],train_people=protocol['train_people'],validation_people=protocol['validation_people'],test_people=protocol['test_people'],
                  experimental=True,competition_valid=None,training_rows=len(train),selection='validation only; see output/yolo-profundidad-20261108/seleccion.json')
    path.with_suffix('.contract.json').write_text(json.dumps(contract,indent=2),encoding='utf-8')
    (OUT/'seleccion.json').write_text(json.dumps(dict(selected=selected,grid=grid,training_eligible=len(train),training_total=108),indent=2))
    # Holdout labels are first consulted for evaluation only after model/threshold freeze.
    evaluated=[]
    for row in rows:
        try:result=predict(row['window'] or [],row['side'],path)
        except ValueError as error:result=dict(verdict='not_evaluable',reason=str(error))
        evaluated.append(dict(clip=row['clip'],person=row['person'],camera=row['camera'],split=row['split'],label=row['label'],result=result))
    prior=ROOT/'output/prueba-profundidad-20261108'
    manifest=json.loads((prior/'manifest.json').read_text());poses=json.loads((prior/'pose-api.json').read_text())
    windows=json.loads((prior/'windows.json').read_text());diagnostics={r['case_id']:r for r in windows['requests'] if r['kind']=='interval'}
    pedro=[]
    for source,pose in zip(manifest['cases'],poses['cases']):
        if source['dataset']!='pedro':continue
        choice=diagnostics[source['case_id']];by_time={f['seconds']:f for f in pose['frames']}
        window=[by_time[f['seconds']] for f in choice['window']] if choice['window'] else []
        try:result=predict(window,choice['side'],path)
        except ValueError as error:result=dict(verdict='not_evaluable',reason=str(error))
        pedro.append(dict(case_id=source['case_id'],label=int(source['label']=='sufficient'),result=result))
    report=dict(protocol=protocol,model=contract,validation=selected['metrics'],test=metrics([r for r in evaluated if r['split']=='test']),
                test_by_label={str(label):metrics([r for r in evaluated if r['split']=='test' and r['label']==label]) for label in (0,1)},
                pedro=metrics(pedro),pedro_rows=pedro,rows=evaluated,physical_webcam_tested=False,
                caveat='Person-disjoint fitting, but sources were seen in prior development. Academic labels do not establish IPF validity.')
    (OUT/'resultados.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({key:report[key] for key in ('model','validation','test','test_by_label','pedro')},indent=2))

if __name__=='__main__':main()
