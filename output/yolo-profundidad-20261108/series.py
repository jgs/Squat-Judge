"""Full-series counting stress probe, excluded from training; source author annotations."""
import hashlib
import json
import sys
from pathlib import Path
import cv2

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from live_pose import LivePose,YOLO_SHA256
from video_orientation import configure_orientation,upright_frame

def main():
    base=ROOT/'data/datasets/github-squat-stress-20261023'
    annotations=json.loads((base/'ground_truth-original.json').read_text())
    provenance=json.loads((base/'manifest.json').read_text())
    detector=LivePose('yolo');rows=[]
    try:
        # Fixed before this probe: typical motion, deliberately shallow, occlusion.
        for name in ('hero_clip.mov','shallow.mov','occluded.mov'):
            path=base/name
            record=next(p for p in provenance if Path(p['file']).name==name)
            assert hashlib.sha256(path.read_bytes()).hexdigest()==record['sha256']
            capture=cv2.VideoCapture(str(path));frames=[]
            try:
                orientation=configure_orientation(capture);next_time=0.
                while True:
                    ok,image=capture.read()
                    if not ok:break
                    seconds=capture.get(cv2.CAP_PROP_POS_MSEC)/1000
                    if seconds+1e-5<next_time:continue
                    image=upright_frame(image,orientation);h,w=image.shape[:2];scale=min(1,640/max(h,w))
                    image=cv2.resize(image,(round(w*scale),round(h*scale)))
                    ok,jpeg=cv2.imencode('.jpg',image,[cv2.IMWRITE_JPEG_QUALITY,75]);assert ok
                    result=detector.infer(jpeg.tobytes());assert result['model_sha256']==YOLO_SHA256
                    frames.append(dict(seconds=seconds,**result));next_time+=.1
            finally:capture.release()
            rows.append(dict(source=record,reference=annotations[name],frames=frames))
            (OUT/'series-pose.json').write_text(json.dumps(dict(complete=len(rows)==3,rows=rows)),encoding='utf-8')
            print(name,len(frames),len(annotations[name]['reps']),flush=True)
    finally:detector.close()

if __name__=='__main__':main()
