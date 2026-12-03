import json,urllib.request,hashlib,concurrent.futures,shutil
from pathlib import Path
out=Path('output/busqueda-videos-20261023');root=Path('data/datasets/github-squat-stress-20261023');root.mkdir(parents=True,exist_ok=True)
record=json.loads((out/'github-stress-inventory.json').read_text());commit=record['sha'];shutil.copy2(out/'github-ground-truth.json',root/'ground_truth-original.json')
rows=[r for r in record['tree'] if r['path'].startswith('sample_squats/') and r['path'].endswith('.mov')]
def fetch(row):
 url='https://raw.githubusercontent.com/mabdullah1010/real-time-squat-correction-cv/'+commit+'/'+row['path'];dest=root/Path(row['path']).name
 if not dest.exists():
  h=hashlib.sha1(('blob '+str(row['size'])+'\0').encode());tmp=dest.with_suffix('.part')
  with urllib.request.urlopen(url,timeout=90) as response,tmp.open('wb') as stream:
   while block:=response.read(2**20):stream.write(block);h.update(block)
  if tmp.stat().st_size!=row['size'] or h.hexdigest()!=row['sha']:raise ValueError('Git blob hash mismatch')
  tmp.replace(dest)
 with dest.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
 print(dest.name,flush=True)
 return dict(file=dest.as_posix(),source=url,commit=commit,bytes=dest.stat().st_size,sha256=sha,git_blob_sha1=row['sha'],license='Not specified by repository; excluded from training/redistribution',depth_reference='author shallow boolean; anatomical/IPF validation pending',use='private robustness inspection only; view and timestamps require review')
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(fetch,rows))
(root/'manifest.json').write_text(json.dumps(results,indent=2));print('TOTAL',len(results),sum(r['bytes'] for r in results),flush=True)
