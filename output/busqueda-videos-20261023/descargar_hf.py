import gzip,json,sys,urllib.request,concurrent.futures
from pathlib import Path
sys.path.insert(0,str(Path.cwd()));import rehab26_fetch as fetch
root=Path('data/datasets/hf-exercise-20261023');root.mkdir(parents=True,exist_ok=True)
url='https://huggingface.co/datasets/RickyRiccio/Real_Time_Exercise_Recognition_Dataset/resolve/main/Real-Time%20Exercise%20Recognition%20Dataset.zip'
metadata=dict(source='https://huggingface.co/datasets/RickyRiccio/Real_Time_Exercise_Recognition_Dataset',license='CC-BY-NC-SA-4.0',zip_sha256_reported_by_hub='3a118966f8eba928fbc1fd54c5978950adf44f5e881d42c1583f313eb5d20c46',files=[dict(key='dataset.zip',size=3092287218,links={'self':url})])
(root/'record.json').write_text(json.dumps(metadata,indent=2))
inventory=Path('data/datasets/discovery-expanded-20261023/hf-zip-inventory.json')
with (inventory.open('rt',encoding='utf-8') if inventory.is_file() else gzip.open(inventory.with_suffix('.json.gz'),'rt',encoding='utf-8')) as stream:
 a=json.load(stream)
rows=[x for x in a if 'squat/' in x['name'].lower() and Path(x['name']).suffix.lower() in ('.mp4','.mov','.avi','.mkv','.json')]
(root/'selected-inventory.json').write_text(json.dumps(rows,indent=2));fetch.DATA=root
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
 futures={pool.submit(fetch.download_member,'dataset.zip',row):row for row in rows};results=[]
 for future in concurrent.futures.as_completed(futures):
  row=futures[future]
  try:result=future.result();result.update(synthetic=row['name'].startswith('synthetic_dataset/'),depth_label=None,license='CC-BY-NC-SA-4.0');results.append(result)
  except Exception as e:results.append(dict(name=row['name'],error=str(e)))
  (root/'manifest.json').write_text(json.dumps(results,indent=2))
print('TOTAL',len(results),'errors',sum('error' in r for r in results),flush=True)
