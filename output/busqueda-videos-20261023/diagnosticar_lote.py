"""Diagnóstico progresivo: no mide precisión IPF ni entrena con etiquetas de técnica general."""
import collections,csv,hashlib,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
import numpy as np
from normalized_side import prepare_normalized_side
from depth_motion_quality import repetition_motion_quality
from depth_network import load_network
import importlib.util
spec=importlib.util.spec_from_file_location('standing_proposals',ROOT/'output/ampliacion-datos-20261023/contrastar_lote_videos.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
def main():
 plan=json.loads((OUT/'plan-previo-diagnostico.json').read_text());models={};thresholds={};hashes={}
 for name,folder,artifact in [('v4','depth-mediapipe-v4-normalized-20261023','classifier.npz'),('mixed','depth-mixed-research-20261023','research-classifier.npz')]:
  path=ROOT/'data/models'/folder/artifact
  report=json.loads((path.with_suffix('.contract.json') if name=='v4' else path.parent/'research-report.json').read_text(encoding='utf-8'))
  digest=hashlib.sha256(path.read_bytes()).hexdigest();expected=report['model_sha256'] if name=='v4' else report['candidate_sha256']
  if digest!=expected:raise ValueError('Model hash differs')
  models[name]=load_network(path,report['architecture']['units'] if name=='v4' else report['selected_units'],6);thresholds[name]=report['threshold'];hashes[name]=digest
 catalog={r['file'].replace('\\','/'):r for r in json.loads((OUT/'catalogo-videos.json').read_text(encoding='utf-8'))};results={};total=len(json.loads((OUT/'extraction-jobs.json').read_text()))
 while len(results)<total:
  source=OUT/'extraction-results.json'
  try:rows=json.loads(source.read_text())
  except (OSError,json.JSONDecodeError):time.sleep(3);continue
  for row in rows:
   key=row['file']
   if key in results:continue
   result=dict(file=key,source_family=row['source_family'],view=row['view'],subject_id=row.get('subject_id'),depth_label=None,intervals=[])
   reserved=(row['source_family']=='mendeley' and row.get('subject_id') in plan['reserved_before_predictions']['mendeley_subjects']) or (row['source_family']=='rehab24' and row.get('subject_id') in plan['reserved_before_predictions']['rehab24_subjects'])
   quarantine=row['source_family']=='mendeley' and row.get('subject_id') in plan.get('quarantined_subjects',{}).get('mendeley',[])
   duplicate=catalog.get(key,{}).get('duplicate_of')
   result['evaluation_group']='quarantined_seen' if quarantine else 'reserved_unscored' if reserved else 'development'
   result['duplicate_of']=duplicate
   if 'pose' not in row:result['error']=row.get('error');results[key]=result;continue
   with np.load(ROOT/row['pose'],allow_pickle=False) as d:raw=d['raw'].copy();times=d['timestamps'].copy();meta=json.loads(str(d['metadata']))
   if meta.get('detector')!='holistic' or meta.get('mediapipe_version')!='0.10.21':raise ValueError('Incompatible extraction')
   pts=raw.reshape(-1,33,4);result['raw_frames']=len(raw);result['frames_with_pose']=int((pts[:,:,3].max(axis=1)>0).sum());result['tracking_scope']='One detector per video interval; reused across repetition proposals, not fresh per-repetition application extraction.'
   if row['segmentation']=='publisher':
    intervals=[]
    for s in row['repetitions']:
     mask=np.flatnonzero((times>=int(s['first_frame'])/30)&(times<=int(s['last_frame'])/30))
     if len(mask):intervals.append((int(mask[0]),int(mask[-1]),s))
   else:
    fps=1/float(np.median(np.diff(times))) if len(times)>1 else 30
    intervals=[(a,b,{}) for a,b in module.standing_proposals(raw,times,fps)]
   for a,b,label in intervals:
    item=dict(start=float(times[a]),end=float(times[b]),raw_frames=b-a+1,depth_label=None,source_form_label=label.get('correctness',row.get('source_form_label')),boundary_source=row['segmentation'])
    if quarantine:item['inference_skipped']='Quarantined cross-ID duplicate; subject 015 was already observed during development.'
    elif duplicate:item['inference_skipped']='Exact duplicate file; no additional prediction counted.'
    elif reserved:item['inference_skipped']='Reserved participant: no predictions before independent labels.'
    elif row['view']!='side':item['inference_skipped']='View pending review; no depth inference.'
    else:
     try:
      sequence,quality=prepare_normalized_side(raw[a:b+1],times[a:b+1]);quality.update(repetition_motion_quality(sequence));item['quality']=quality;item['predictions']={}
      for name,model in models.items():
       probs=model(sequence[None],training=False).numpy()[0]
       if probs.shape!=(2,) or not np.isfinite(probs).all() or not np.isclose(probs.sum(),1):raise ValueError('Invalid model output')
       score=float(probs[1]);item['predictions'][name]=dict(score=score,result='standard_reference' if score>=thresholds[name] else 'shallow_reference' if score<=.4 else 'uncertain')
      labels=[x['result'] for x in item['predictions'].values()];item['agreement']='inconclusive' if 'uncertain' in labels else 'agree' if labels[0]==labels[1] else 'disagree'
     except ValueError as e:item['no_evaluable']=str(e)
    result['intervals'].append(item)
   results[key]=result
   allitems=[i for v in results.values() for i in v['intervals']]
   summary=dict(processed=len(results),expected=total,intervals=len(allitems),evaluable=sum('predictions' in i for i in allitems),reserved_videos=sum(v['evaluation_group']=='reserved_unscored' for v in results.values()),agreement=dict(collections.Counter(i['agreement'] for i in allitems if 'agreement' in i)))
   (OUT/'diagnostico-modelos.json').write_text(json.dumps(dict(plan=plan,model_sha256=hashes,thresholds=thresholds,scope='Unscored diagnostics only. No independent depth labels, no accuracy claim. Tracking/proposals are not fresh extraction per repetition.',summary=summary,videos=list(results.values())),indent=2,ensure_ascii=False),encoding='utf-8')
   with (OUT/'cola-etiquetado.csv').open('w',newline='',encoding='utf-8-sig') as stream:
    fields=['file','start','end','source_family','subject_id','evaluation_group','boundary_source','depth_label','reviewer','notes'];writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader()
    for v in results.values():
     for i in v['intervals']:writer.writerow(dict(file=v['file'],start=i['start'],end=i['end'],source_family=v['source_family'],subject_id=v['subject_id'],evaluation_group=v['evaluation_group'],boundary_source=i['boundary_source'],depth_label='',reviewer='',notes='Validate repetition boundaries and side view before assigning depth.'))
   print('PROCESSED',len(results),'of',total,Path(key).name,'evaluable',summary['evaluable'],flush=True)
  if len(results)<total:time.sleep(5)
 print('DONE',json.dumps(summary),flush=True)
if __name__=='__main__':main()
