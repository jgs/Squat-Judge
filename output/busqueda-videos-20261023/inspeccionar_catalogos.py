import json,urllib.request,zipfile,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()));from rehab26_fetch import HTTPRangeFile
root=Path('data/datasets/discovery-expanded-20261023')
url='https://huggingface.co/datasets/RickyRiccio/Real_Time_Exercise_Recognition_Dataset/resolve/main/Real-Time%20Exercise%20Recognition%20Dataset.zip'
try:
 with zipfile.ZipFile(HTTPRangeFile(url,3092287218)) as z:
  rows=[dict(name=i.filename,bytes=i.file_size,compressed_bytes=i.compress_size,offset=i.header_offset,compression=i.compress_type,crc32=f'{i.CRC:08x}') for i in z.infolist() if not i.is_dir()]
 (root/'hf-zip-inventory.json').write_text(json.dumps(rows,indent=2));sq=[r for r in rows if 'squat' in r['name'].lower()];print('HF',len(rows),len(sq),str(sq[:5]),flush=True)
except Exception as e:print('HF',str(e),flush=True)
for name,url in [('kaggle-all','https://www.kaggle.com/api/v1/datasets/list/hasyimabdillah/workoutfitness-video?pageSize=1000'),('kaggle-meta','https://www.kaggle.com/api/v1/datasets/view/hasyimabdillah/workoutfitness-video')]:
 try:
  with urllib.request.urlopen(url,timeout=45) as f:data=f.read()
  (root/(name+'.json')).write_bytes(data);r=json.loads(data);print(name,len(data),str(r)[:300],flush=True)
 except Exception as e:print(name,str(e),flush=True)
