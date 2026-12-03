"""Complete annotated three-rep bouts with two seconds standing context at each end."""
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
    records=json.loads((ROOT/'output/isotropico-20261023/extracciones.json').read_text())
    destination=OUT/'series-pose.json'
    data=json.loads(destination.read_text());assert data['complete']
    data['rows']=[r for r in data['rows'] if r['source'].get('dataset')!='REHAB26']
    detector=LivePose('yolo')
    try:
        for person in ('Vasil','Petra'):
            available=sorted([r for r in records if r['person']==person and r['camera']==3],key=lambda r:r['provenance']['first_decoder_time'])
            chosen=available[:3];assert len(chosen)==3 and all(r['label']==1 for r in chosen)
            start=max(0,chosen[0]['provenance']['first_decoder_time']-2)
            end=chosen[-1]['provenance']['last_decoder_time']+2
            assert all(r in chosen or r['provenance']['first_decoder_time']>end for r in available)
            path=ROOT/chosen[0]['provenance']['source_file']
            capture=cv2.VideoCapture(str(path));frames=[]
            try:
                orientation=configure_orientation(capture);capture.set(cv2.CAP_PROP_POS_MSEC,start*1000);next_time=start
                while True:
                    ok,image=capture.read()
                    if not ok:break
                    seconds=capture.get(cv2.CAP_PROP_POS_MSEC)/1000
                    if seconds>end+.001:break
                    if seconds+1e-5<next_time:continue
                    image=upright_frame(image,orientation);h,w=image.shape[:2];scale=min(1,640/max(h,w))
                    image=cv2.resize(image,(round(w*scale),round(h*scale)))
                    ok,jpeg=cv2.imencode('.jpg',image,[cv2.IMWRITE_JPEG_QUALITY,75]);assert ok
                    result=detector.infer(jpeg.tobytes());assert result['model_sha256']==YOLO_SHA256
                    frames.append(dict(seconds=seconds,**result));next_time+=.1
            finally:capture.release()
            source=dict(file=str(path.relative_to(ROOT)),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),dataset='REHAB26',person=person,start=start,end=end,
                        note='First chronological three standard reps, camera3, with real standing context; selected after frontal stress probe, before lateral counting results. Seen development material.')
            reference=dict(reps=[dict(index=i+1,start_sec=r['provenance']['first_decoder_time'],end_sec=r['provenance']['last_decoder_time']) for i,r in enumerate(chosen)])
            data['rows'].append(dict(source=source,reference=reference,frames=frames))
            data['complete']=len(data['rows'])==5
            destination.write_text(json.dumps(data),encoding='utf-8')
            print(person,len(frames),start,end,flush=True)
    finally:detector.close()

if __name__=='__main__':main()
