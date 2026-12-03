import json,urllib.request,zipfile,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()));from rehab26_fetch import HTTPRangeFile
root=Path('data/datasets/mmfit-20261023');url='https://s3.eu-west-2.amazonaws.com/vradu.uk/mm-fit.zip'
with urllib.request.urlopen(urllib.request.Request(url,method='HEAD'),timeout=45) as r:size=int(r.headers['Content-Length'])
with zipfile.ZipFile(HTTPRangeFile(url,size)) as z:
 names=[i.filename for i in z.infolist() if i.filename.endswith(('.csv','.json','.txt'))]
 print(size,names[:35],flush=True)
 for n in names:
  if '_labels.csv' in n:
   dest=(root/'annotations'/n).resolve()
   if not dest.is_relative_to((root/'annotations').resolve()):raise ValueError('unsafe')
   dest.parent.mkdir(parents=True,exist_ok=True)
   if dest.exists():continue
   for attempt in range(3):
    try:content=z.read(n);break
    except Exception:
     if attempt==2:raise
   dest.write_bytes(content);print(n,flush=True)
(root/'annotation-source.json').write_text(json.dumps(dict(url=url,zip_bytes=size,files=names),indent=2))
