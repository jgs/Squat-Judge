import json,urllib.request,hashlib,concurrent.futures,time
from pathlib import Path
src=Path('data/datasets/discovery-expanded-20261023'); root=Path('data/datasets/mmfit-20261023');root.mkdir(parents=True,exist_ok=True)
r=json.loads((src/'mmfit.json').read_text());(root/'record.json').write_text(json.dumps(r,indent=2))
files=[x for x in r['files'] if x['key'] in ['w16_rgb.mp4','w17_rgb.mp4','w19_rgb.mp4','w20_rgb.mp4']]
def download(item):
 dest=root/item['key'];tmp=dest.with_suffix('.part');url=item['links']['self'];start=time.time()
 try:
  if not dest.exists():
   with urllib.request.urlopen(url,timeout=90) as f,tmp.open('wb') as o:
    while block:=f.read(2**20):o.write(block)
   if tmp.stat().st_size!=item['size']:raise ValueError('size')
   if hashlib.file_digest(tmp.open('rb'),'md5').hexdigest()!=item['checksum'].split(':')[-1]:raise ValueError('md5')
   tmp.replace(dest)
  sha=hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()
  print(dest.name,item['size'],round(time.time()-start),flush=True)
  return dict(file=str(dest),source=url,bytes=dest.stat().st_size,sha256=sha,md5=item['checksum'],license='CC-BY-4.0',depth_label=None,use='tracking and repetition diagnostics only; no depth ground truth')
 except Exception as e:return dict(file=str(dest),error=str(e))
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 results=list(pool.map(download,files))
(root/'manifest.json').write_text(json.dumps(results,indent=2));print(results,flush=True)
