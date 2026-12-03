"""Evaluate actual selected camera windows through the deployed depth endpoint."""
import hashlib
import json
import time
from pathlib import Path

import requests

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
windows=json.loads((OUT/'windows.json').read_text())
session=requests.Session();rows=[];cache={}
for row in windows['requests']:
    images=row['window']
    if not images:
        result=dict(verdict='not_evaluable',title='No evaluable',reason='No window selected by live bottom selector.',experimental=True,competition_valid=None)
    else:
        key=json.dumps([row['side'],[(f['file'],f['sha256']) for f in images]])
        if key not in cache:
            files=[]
            for image in images:
                content=(ROOT/image['file']).read_bytes();assert hashlib.sha256(content).hexdigest()==image['sha256']
                files.append(('files',('frame.jpg',content,'image/jpeg')))
            start=time.monotonic()
            response=session.post('http://127.0.0.1:8000/api/live/depth',files=files,
                                  data=dict(timestamps=json.dumps([f['seconds'] for f in images]),side=row['side']),timeout=40)
            assert response.status_code==200,response.text
            result=response.json();result['http_ms']=round((time.monotonic()-start)*1000)
            assert result['competition_valid'] is None and result['retained_frames'] is False
            if 'model_sha256' in result:assert result['model_sha256']=='4c4cc52822a65faf6ef6ad074b57b468fa22991fb2c5fbb556b5f74a0d26134a'
            cache[key]=result
        result=cache[key]
    rows.append(dict(request_id=row['request_id'],case_id=row['case_id'],kind=row['kind'],**result))
    (OUT/'depth-api.json').write_text(json.dumps(dict(complete=len(rows)==len(windows['requests']),requests=rows),indent=2),encoding='utf-8')
    print(row['request_id'],result['verdict'],flush=True)
