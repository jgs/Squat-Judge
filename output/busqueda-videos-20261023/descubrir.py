import json, urllib.request, concurrent.futures
from pathlib import Path
root=Path('data/datasets/discovery-expanded-20261023');root.mkdir(parents=True,exist_ok=True)
urls={
'mendeley-v1':'https://data.mendeley.com/public-api/datasets/kgbb3yn47p/versions/1',
'mendeley-files':'https://data.mendeley.com/public-api/datasets/kgbb3yn47p/versions/1/files',
'mmfit':'https://zenodo.org/api/records/7672767',
'hf':'https://huggingface.co/api/datasets/RickyRiccio/Real_Time_Exercise_Recognition_Dataset/tree/main',
'kaggle':'https://www.kaggle.com/api/v1/datasets/list/hasyimabdillah/workoutfitness-video'}
def fetch(item):
 name,url=item
 try:
  with urllib.request.urlopen(url,timeout=45) as f: data=f.read()
  (root/(name+'.json')).write_bytes(data)
  result=json.loads(data)
  print(name,len(data),str(result)[:160],flush=True)
 except Exception as e: print(name,type(e).__name__,str(e)[:150],flush=True)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:list(pool.map(fetch,urls.items()))
