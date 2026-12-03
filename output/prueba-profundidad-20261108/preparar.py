"""Prepare labelled prerecorded replay; no physical webcam or new labels."""
import hashlib
import json
import sys
from pathlib import Path

import cv2
import numpy as np

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from video_orientation import configure_orientation,upright_frame

CACHE=ROOT/'data/runtime/depth-replay-20261108'
CACHE.mkdir(parents=True,exist_ok=True)
prior=json.loads((ROOT/'output/comparacion-pose-20261108/manifest.json').read_text())
cases=[]
for row in prior['cases']:
    cases.append(dict(case_id='pedro-'+row['case_id'].replace(' ','-'),dataset='pedro',source=row['source'],
                      source_sha256=row['source_sha256'],label=row['reviewer_label'],start=row['start'],end=row['end'],
                      group=row['identity_group'],frames=row['frames']))
source_rows=json.loads((ROOT/'output/isotropico-20261023/extracciones.json').read_text())
hashes={}
for index,row in enumerate(r for r in source_rows if r['split']=='test'):
    source=ROOT/row['provenance']['source_file']
    key=str(source)
    if key not in hashes:
        hashes[key]=hashlib.sha256(source.read_bytes()).hexdigest()
    start,end=row['provenance']['first_decoder_time'],row['provenance']['last_decoder_time']
    capture=cv2.VideoCapture(str(source))
    frames=[]
    try:
        angle=configure_orientation(capture)
        # Seek once per annotated repetition and decode forwards.
        capture.set(cv2.CAP_PROP_POS_MSEC,start*1000)
        next_time=start
        while True:
            ok,frame=capture.read()
            if not ok:break
            seconds=capture.get(cv2.CAP_PROP_POS_MSEC)/1000
            if seconds>end+.001:break
            if seconds+1e-5<next_time:continue
            frame=upright_frame(frame,angle)
            height,width=frame.shape[:2];scale=min(1,640/max(width,height))
            frame=cv2.resize(frame,(round(width*scale),round(height*scale)))
            ok,jpeg=cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,75]);assert ok
            path=CACHE/f'rehab-{index:02d}-{len(frames):03d}.jpg';path.write_bytes(jpeg.tobytes())
            frames.append(dict(file=str(path.relative_to(ROOT)),seconds=seconds,width=frame.shape[1],height=frame.shape[0],sha256=hashlib.sha256(jpeg).hexdigest()))
            next_time+=.1
    finally:capture.release()
    assert len(frames)>=5,row['clip']
    cases.append(dict(case_id=f'rehab-{index:02d}',dataset='rehab26_seen_test',source=str(source.relative_to(ROOT)),source_sha256=hashes[key],
                      clip=row['clip'],person=row['person'],camera=row['camera'],label='sufficient' if row['label']==1 else 'insufficient',
                      group=f"{row['person']}-camera{row['camera']}",start=start,end=end,frames=frames))
    print('prepared',index,len(frames),flush=True)
# Calibration choices are fixed from labels/chronology BEFORE inference scores.
calibration={}
for group in sorted({c['group'] for c in cases if c['dataset']=='rehab26_seen_test'}):
    rows=sorted([c for c in cases if c['group']==group],key=lambda c:c['start'])
    calibration[group]={label:next(c['case_id'] for c in rows if c['label']==label) for label in ('sufficient','insufficient')}
manifest=dict(date='2026-11-08',scope='Seen labelled development media. Not a physical-webcam, blind or independent athlete evaluation.',
              sample_hz=10,camera_sampling='Prerecorded JPEG75 images, maximum side 640. Same 10 Hz images used for detector and frame buffer; physical webcam capture may differ.',
              calibration_plan=calibration,cases=cases)
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps(dict(cases=len(cases),frames=sum(len(c['frames']) for c in cases),new_cache_bytes=sum(p.stat().st_size for p in CACHE.glob('*.jpg')),calibration_plan=calibration)),flush=True)
