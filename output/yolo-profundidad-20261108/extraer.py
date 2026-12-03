"""Fresh YOLO extraction, same JPEG size/quality and source-time sampling as webcam replay."""
import hashlib
import json
import sys
from pathlib import Path
import cv2

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from live_pose import LivePose,YOLO_SHA256
from video_orientation import configure_orientation,upright_frame

def main():
    rows=json.loads((ROOT/'output/isotropico-20261023/extracciones.json').read_text())
    replay=json.loads((ROOT/'output/prueba-profundidad-20261108/pose-api.json').read_text())
    manifest=json.loads((ROOT/'output/prueba-profundidad-20261108/manifest.json').read_text())
    assert replay['complete']
    cached={c['clip']:(c,p) for c,p in zip(manifest['cases'],replay['cases']) if c.get('clip')}
    destination=OUT/'extracciones.json'
    complete=json.loads(destination.read_text()) if destination.exists() else []
    done={r['clip'] for r in complete}
    detector=LivePose('yolo')
    hashes={}
    try:
        for row in rows:
            if row['clip'] in done:continue
            path=ROOT/row['provenance']['source_file']
            if str(path) not in hashes:hashes[str(path)]=hashlib.sha256(path.read_bytes()).hexdigest()
            start,end=row['provenance']['first_decoder_time'],row['provenance']['last_decoder_time']
            if row['clip'] in cached:
                reference,old=cached[row['clip']]
                assert reference['source_sha256']==hashes[str(path)]
                frames=old['frames']
            else:
                capture=cv2.VideoCapture(str(path));frames=[]
                try:
                    angle=configure_orientation(capture)
                    capture.set(cv2.CAP_PROP_POS_MSEC,start*1000);next_time=start
                    while True:
                        ok,image=capture.read()
                        if not ok:break
                        seconds=capture.get(cv2.CAP_PROP_POS_MSEC)/1000
                        if seconds>end+.001:break
                        if seconds+1e-5<next_time:continue
                        image=upright_frame(image,angle)
                        h,w=image.shape[:2];scale=min(1,640/max(h,w))
                        image=cv2.resize(image,(round(w*scale),round(h*scale)))
                        ok,jpeg=cv2.imencode('.jpg',image,[cv2.IMWRITE_JPEG_QUALITY,75]);assert ok
                        result=detector.infer(jpeg.tobytes())
                        assert result['model_sha256']==YOLO_SHA256
                        frames.append(dict(seconds=seconds,**result));next_time+=.1
                finally:capture.release()
            complete.append(dict(clip=row['clip'],person=row['person'],split=row['split'],label=row['label'],camera=row['camera'],
                                 source=str(path.relative_to(ROOT)),source_sha256=hashes[str(path)],start=start,end=end,frames=frames))
            destination.write_text(json.dumps(complete),encoding='utf-8')
            print(len(complete),len(rows),row['split'],row['clip'],len(frames),flush=True)
    finally:detector.close()

if __name__=='__main__':main()
