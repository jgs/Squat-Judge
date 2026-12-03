"""Render unlabelled source frames and detector overlays for error investigation."""
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def main():
    sample = json.loads((OUT/'comprobacion-aplicacion.json').read_text())['rows']
    full = json.loads((OUT/'resultados.json').read_text())['videos']
    extractions = {r['file']:r for r in json.loads((OUT/'extracciones.json').read_text())}
    for person in ('nihar-15','nihar-16','nihar-10','nihar-17'):
        row = next(r for r in sample if r['participant_group']==person)
        interval = next(i for v in full if v['participant_group']==person for i in v['intervals'] if i['rep']==3)
        with np.load(ROOT/row['pose'],allow_pickle=False) as archive:
            raw,times = archive['raw'].reshape(-1,33,4),archive['timestamps']
        cap = cv2.VideoCapture(str(ROOT/row['source']))
        sheet = Image.new('RGB',(1700,1650),'white')
        draw = ImageDraw.Draw(sheet)
        for j,sec in enumerate(np.linspace(row['start'],row['end'],20)):
            cap.set(cv2.CAP_PROP_POS_MSEC,sec*1000)
            ok,frame = cap.read()
            if not ok:
                raise ValueError('Unreadable review frame')
            idx = int(np.argmin(abs(times-sec)))
            points=raw[idx]
            image=frame.copy()
            if j%2:
                for ids,color in [([11,23,25],(0,220,255)),([12,24,26],(255,120,0))]:
                    for a,b in zip(ids,ids[1:]):
                        if (points[[a,b],3]>=.5).all():
                            xy=[tuple(np.round(points[i,:2]*[frame.shape[1],frame.shape[0]]).astype(int)) for i in (a,b)]
                            cv2.line(image,*xy,color,3)
                    for i in ids:
                        xy=tuple(np.round(points[i,:2]*[frame.shape[1],frame.shape[0]]).astype(int))
                        cv2.circle(image,xy,5,color if points[i,3]>=.5 else (0,0,255),-1)
            im=Image.fromarray(cv2.cvtColor(image,cv2.COLOR_BGR2RGB))
            im.thumbnail((425,300))
            x=j%4*425;y=j//4*330
            sheet.paste(im,(x,y+27))
            draw.text((x+3,y+4),f'{person} {sec:.3f}s '+('points' if j%2 else 'RGB'),fill='black')
        cap.release()
        sheet.save(OUT/(person+'-revision-20261026.jpg'))
    print('Four temporal review sheets created')


if __name__=='__main__':
    main()
