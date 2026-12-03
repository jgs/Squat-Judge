"""Show actual cached Holistic points, aligned with original decoded video frames."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from video_orientation import configure_orientation, upright_frame


def main():
    rows=json.loads((OUT/'comparacion-pedro-20261026.json').read_text(encoding='utf-8'))['rows']
    row=next(r for r in rows if r['case_id']=='Caso 09')
    assert hashlib.sha256((ROOT/row['file']).read_bytes()).hexdigest()==row['source_sha256']
    with np.load(ROOT/row['pose'],allow_pickle=False) as archive:
        points=archive['raw'].reshape(-1,33,4)
        times=archive['timestamps']
        metadata=json.loads(str(archive['metadata']))
    assert metadata['detector']=='holistic' and metadata['mediapipe_version']=='0.10.21'
    output=ROOT/'data/demos/articulaciones-20261026'
    output.mkdir(parents=True,exist_ok=True)
    cap=cv2.VideoCapture(str(ROOT/row['file']))
    angle=configure_orientation(cap)
    fps=cap.get(cv2.CAP_PROP_FPS)
    writer=cv2.VideoWriter(str(output/'demo-original-overlay.mp4'),cv2.VideoWriter_fourcc(*'mp4v'),fps/2,(1280,840))
    if not writer.isOpened():raise ValueError('Video writer unavailable')
    font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',22)
    small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',18)
    title=ImageFont.truetype('C:/Windows/Fonts/segoeuib.ttf',28)
    colors={11:(63,162,255),23:(255,159,67),25:(61,220,151)}
    edges=[(11,12),(11,13),(13,15),(15,17),(15,19),(15,21),(17,19),
           (12,14),(14,16),(16,18),(16,20),(16,22),(18,20),
           (11,23),(12,24),(23,24),(23,25),(24,26),(25,27),(26,28),
           (27,29),(28,30),(29,31),(30,32),(27,31),(28,32)]
    produced=0
    preview_index=int(len(points)*.6)
    try:
        while True:
            ok,frame=cap.read()
            if not ok:break
            sec=cap.get(cv2.CAP_PROP_POS_MSEC)/1000
            if sec<row['start']:continue
            if sec>row['end']:break
            assert produced<len(times) and abs(times[produced]-sec)<1e-5
            frame=upright_frame(frame,angle)
            height,width=frame.shape[:2]
            assert [width,height]==metadata['upright_size']
            im=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB))
            im.thumbnail((600,590))
            canvas=Image.new('RGB',(1280,840),'#101c28');draw=ImageDraw.Draw(canvas)
            draw.text((30,18),'Así detecta las articulaciones',font=title,fill='white')
            draw.text((30,65),'Vídeo original',font=font,fill='#dbe5ef')
            draw.text((665,65),'Puntos reales de MediaPipe Holistic',font=font,fill='#dbe5ef')
            left_x=30+(600-im.width)//2;right_x=650+(600-im.width)//2;top=110+(590-im.height)//2
            canvas.paste(im,(left_x,top));canvas.paste(im,(right_x,top))
            pts=points[produced]
            good=(pts[:,3]>=.5)&((pts[:,:2]>=0)&(pts[:,:2]<=1)).all(axis=1)
            xy=[(right_x+float(p[0])*im.width,top+float(p[1])*im.height) for p in pts]
            for a,b in edges:
                if good[a] and good[b]:draw.line([xy[a],xy[b]],fill='#91a8ba',width=3)
            for i in range(11,33):
                if good[i]:
                    x,y=xy[i];r=7 if i in colors else 4
                    draw.ellipse((x-r,y-r,x+r,y+r),fill=colors.get(i,'#e3eaf2'),outline='#101c28',width=1)
            for a,b in [(11,23),(23,25)]:
                if good[a] and good[b]:draw.line([xy[a],xy[b]],fill=colors[a],width=4)
            for index,(joint,label) in enumerate([(11,'Hombro'),(23,'Cadera'),(25,'Rodilla')]):
                x=665+index*185
                draw.ellipse((x,720,x+13,733),fill=colors[joint])
                draw.text((x+22,710),label,font=font,fill='white')
            draw.text((30,757),f't = {sec:.2f} s · Reproducción a mitad de velocidad · Mismo vídeo y mismos fotogramas',font=small,fill='#b8c7d5')
            draw.text((30,792),'El clasificador usa hombro, cadera y rodilla del lado seleccionado. Los puntos son estimaciones.',font=small,fill='#b8c7d5')
            if produced==preview_index:canvas.save(output/'articulaciones.png')
            writer.write(cv2.cvtColor(np.asarray(canvas),cv2.COLOR_RGB2BGR))
            produced+=1
    finally:
        cap.release();writer.release()
    assert produced==len(points)
    final=output/'articulaciones.mp4'
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-i',str(output/'demo-original-overlay.mp4'),
                    '-c:v','libx264','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart','-an',str(final)],check=True)
    manifest=dict(video=final.relative_to(ROOT).as_posix(),preview=(output/'articulaciones.png').relative_to(ROOT).as_posix(),
                  original=row['file'],pose=row['pose'],frames=produced,source_fps=fps,playback_fps=fps/2,
                  detector=metadata['detector'],detector_version=metadata['mediapipe_version'],
                  tracked_side='left',source_sha256=row['source_sha256'],
                  scope='Actual cached pose output, frame timestamps verified. No synthetic or corrected keypoints. Local demo only.')
    (OUT/'demo-articulaciones-20261026.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps(manifest),flush=True)


if __name__=='__main__':main()
