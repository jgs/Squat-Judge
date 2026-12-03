"""Exercise the deployed YOLO endpoint on every actual prerecorded input."""
import hashlib
import json
import time
from pathlib import Path

import requests

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
manifest=json.loads((OUT/'manifest.json').read_text())
session=requests.Session()
results=[]
for case in manifest['cases']:
    frames=[]
    for frame in case['frames']:
        content=(ROOT/frame['file']).read_bytes()
        assert hashlib.sha256(content).hexdigest()==frame['sha256']
        start=time.monotonic()
        for attempt in range(20):
            response=session.post('http://127.0.0.1:8000/api/live/pose',files={'file':('frame.jpg',content,'image/jpeg')},timeout=40)
            if response.status_code!=409:break
            time.sleep(.1)
        assert response.status_code==200,response.text
        result=response.json()
        assert result['detector']=='YOLOv8n Pose' and result['model_sha256']=='c6fa93dd1ee4a2c18c900a45c1d864a1c6f7aba75d84f91648a30b7fb641d212'
        assert result['retained_frame'] is False
        assert (result['width'],result['height'])==(frame['width'],frame['height'])
        frames.append(dict(seconds=frame['seconds'],http_ms=round((time.monotonic()-start)*1000),**result))
    results.append(dict(case_id=case['case_id'],frames=frames))
    (OUT/'pose-api.json').write_text(json.dumps(dict(cases=results,complete=len(results)==len(manifest['cases']))),encoding='utf-8')
    print('YOLO',case['case_id'],len(frames),flush=True)
