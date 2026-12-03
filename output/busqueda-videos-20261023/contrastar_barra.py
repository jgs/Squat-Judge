"""Contraste adicional con cuatro encuadres laterales con barra, revisados en fotogramas."""
import json,sys,os,importlib.util,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT));os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
import numpy as np
from depth_network import load_network
from normalized_side import prepare_normalized_side
from depth_motion_quality import repetition_motion_quality
spec=importlib.util.spec_from_file_location('proposals',ROOT/'output/ampliacion-datos-20261023/contrastar_lote_videos.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def main():
 rows=json.loads((OUT/'candidatos-laterales-con-barra.json').read_text());poses={r['file']:r for r in json.loads((OUT/'extraction-results.json').read_text())};models={};thresholds={};hashes={}
 for name,folder,artifact in [('v4','depth-mediapipe-v4-normalized-20261023','classifier.npz'),('mixed','depth-mixed-research-20261023','research-classifier.npz')]:
  p=ROOT/'data/models'/folder/artifact;meta=json.loads((p.with_suffix('.contract.json') if name=='v4' else p.parent/'research-report.json').read_text(encoding='utf-8'));digest=hashlib.sha256(p.read_bytes()).hexdigest()
  if digest!=(meta['model_sha256'] if name=='v4' else meta['candidate_sha256']):raise ValueError('Weights changed')
  models[name]=load_network(p,meta['architecture']['units'] if name=='v4' else meta['selected_units'],6);thresholds[name]=meta['threshold'];hashes[name]=digest
 results=[]
 for row in rows:
  with np.load(ROOT/poses[row['file']]['pose'],allow_pickle=False) as d:raw=d['raw'].copy();times=d['timestamps'].copy()
  result=dict(file=row['file'],sha256=row['sha256'],view_screening='Side-view candidate screened at 10%, 50%, 90% of frames; not full independent view/depth annotation.',depth_label=None,training_approved=False,intervals=[])
  for a,b in m.standing_proposals(raw,times,row['fps']):
   item=dict(start=float(times[a]),end=float(times[b]),raw_frames=b-a+1,depth_label=None)
   try:
    sequence,quality=prepare_normalized_side(raw[a:b+1],times[a:b+1]);quality.update(repetition_motion_quality(sequence));item['quality']=quality;item['predictions']={}
    for name,model in models.items():
     score=float(model(sequence[None],training=False).numpy()[0,1]);item['predictions'][name]=dict(score=score,result='standard_reference' if score>=thresholds[name] else 'shallow_reference' if score<=.4 else 'uncertain')
   except ValueError as error:item['no_evaluable']=str(error)
   result['intervals'].append(item)
  results.append(result);print(Path(row['file']).name,len(result['intervals']),flush=True)
 (OUT/'contraste-barra-sin-etiquetas.json').write_text(json.dumps(dict(scope='Additional unscored development contrast, not depth/IPF accuracy. Aggregate source rights/identity unverified. Same full-video tracking reused, proposals need review.',model_sha256=hashes,videos=results),indent=2,ensure_ascii=False),encoding='utf-8')
if __name__=='__main__':main()
