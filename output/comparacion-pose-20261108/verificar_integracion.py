"""Exercise deployed local API with YOLO tracking and compatible Holistic depth."""
import json
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
manifest = json.loads((OUT/'manifest.json').read_text())
case = next(c for c in manifest['cases'] if c['case_id']=='Caso 05')
image = case['frames'][len(case['frames'])//2]
session = requests.Session()
started = time.monotonic()
response = session.post('http://127.0.0.1:8000/api/live/pose',files={'file':('frame.jpg',(ROOT/image['file']).read_bytes(),'image/jpeg')},timeout=40)
assert response.status_code==200,response.text
pose = response.json()
assert pose['detector']=='YOLOv8n Pose' and pose['source_landmark_count']==17
assert pose['model_sha256']=='c6fa93dd1ee4a2c18c900a45c1d864a1c6f7aba75d84f91648a30b7fb641d212'
assert len(pose['landmarks'])==33 and pose['landmarks'][29][3]==0
assert pose['landmarks'][23][3]>.5 and pose['landmarks'][25][3]>.5
assert pose['retained_frame'] is False
assert pose['people_detected'] == 1, pose
cold_seconds = time.monotonic()-started

case = next(c for c in manifest['cases'] if c['case_id']=='Caso 09')
index = min(range(len(case['frames'])),key=lambda i:abs(case['frames'][i]['seconds']-case['reference_bottom']))
frames = case['frames'][index-2:index+3]
assert len(frames)==5 and len({f['sha256'] for f in frames})==5
started = time.monotonic()
response = session.post('http://127.0.0.1:8000/api/live/depth',files=[('files',('frame.jpg',(ROOT/f['file']).read_bytes(),'image/jpeg')) for f in frames],
                        data=dict(timestamps=json.dumps([f['seconds'] for f in frames]),side=case['reference_side']),timeout=40)
assert response.status_code==200,response.text
depth=response.json()
assert depth['model_sha256']=='4c4cc52822a65faf6ef6ad074b57b468fa22991fb2c5fbb556b5f74a0d26134a',depth
assert 'Holistic' in depth['detector'] and depth['retained_frames'] is False and depth['competition_valid'] is None
assert 'joint_center_depth_ratio' in depth
result=dict(date='2026-11-08',scope='Real local API integration only, not accuracy or physical-webcam validation.',
            pose_case='Caso 05',pose=pose,pose_cold_seconds=round(cold_seconds,3),depth_case='Caso 09',depth=depth,
            depth_cold_seconds=round(time.monotonic()-started,3))
(OUT/'api-integrada-yolo-holistic-20261108.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(dict(pose=pose['detector'],mapped_points=len(pose['landmarks']),people=pose['people_detected'],
                      depth_detector=depth['detector'],depth_verdict=depth['verdict'],pose_cold_seconds=result['pose_cold_seconds'])))
