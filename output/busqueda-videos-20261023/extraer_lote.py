"""Extraer postura de fuentes nuevas; las etiquetas generales no se usan para entrenar."""
import hashlib,json,subprocess,sys
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
PYTHON='C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe'
POSE=ROOT/'data/datasets/expanded-poses-20261023';POSE.mkdir(parents=True,exist_ok=True)
def extract(row):
 key=hashlib.sha256(json.dumps([row['file'],row['start'],row['end']]).encode()).hexdigest()[:20]
 dest=POSE/(key+'.npz');log=dest.with_suffix('.log')
 if not dest.exists():
  with log.open('w',encoding='utf-8') as stream:
   try:r=subprocess.run([PYTHON,str(ROOT/'extract_depth_pose.py'),str(ROOT/row['file']),str(dest),'--start',str(row['start']),'--end',str(row['end'])],cwd=ROOT,stdout=stream,stderr=stream,timeout=1200)
   except subprocess.TimeoutExpired:return dict(row,error='Extraction timeout; see local log')
  if r.returncode:return dict(row,error='Extraction failed; see local log')
 return dict(row,pose=dest.relative_to(ROOT).as_posix())
def main():
 rows=json.loads((OUT/'extraction-jobs.json').read_text())
 # Publisher-segmented side views first, followed by explicit side views, then unreviewed views.
 rows.sort(key=lambda r:({'rehab24':0,'mendeley':1,'hf_real':2,'mmfit':3}[r['source_family']],r['file']))
 results=[]
 with ThreadPoolExecutor(max_workers=3) as pool:
  futures={pool.submit(extract,row):row for row in rows}
  for future in as_completed(futures):
   result=future.result();results.append(result);(OUT/'extraction-results.json').write_text(json.dumps(results,indent=2),encoding='utf-8');print(len(results),len(rows),Path(result['file']).name,'OK' if 'pose' in result else result['error'],flush=True)
if __name__=='__main__':main()
