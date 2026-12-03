"""Integrity checks, not statistical validation of accuracy."""
import hashlib
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
manifest = json.loads((OUT/'manifest.json').read_text())
checks=0
for case in manifest['cases']:
    assert hashlib.sha256((ROOT/case['source']).read_bytes()).hexdigest()==case['source_sha256'];checks+=1
    times=[f['seconds'] for f in case['frames']]
    assert all(b>a for a,b in zip(times,times[1:]));checks+=1
    for frame in case['frames']:
        assert hashlib.sha256((ROOT/frame['file']).read_bytes()).hexdigest()==frame['sha256'];checks+=1
for mode in ('mp_pose_static','mp_pose_video','mp_holistic_static','yolo8n','yolo26n'):
    data=json.loads((OUT/f'{mode}.json').read_text())
    for case,result in zip(manifest['cases'],data['cases']):
        assert case['case_id']==result['case_id'] and len(case['frames'])==len(result['frames']);checks+=1
        for frame,output in zip(case['frames'],result['frames']):
            assert frame['seconds']==output['seconds'] and output['ms']>0;checks+=1
            assert len(output['landmarks']) in (0,33 if mode.startswith('mp_') else 17);checks+=1
            if output['landmarks']:
                assert np.isfinite(output['landmarks']).all();checks+=1
    if data['model_sha256']:
        model=ROOT/('yolov8n-pose.pt' if mode=='yolo8n' else 'data/models/pose-comparison-20261108/yolo26n-pose.pt')
        assert hashlib.sha256(model.read_bytes()).hexdigest()==data['model_sha256'];checks+=1
counter=json.loads((OUT/'counter-comparison.json').read_text())
assert len(counter['rows'])==55;checks+=1
report=dict(integrity_checks=checks,passed=True,scope='File pairing, hashes, timings and finite outputs; not pose/depth accuracy.')
(OUT/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
