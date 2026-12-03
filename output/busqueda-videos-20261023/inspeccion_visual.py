import json,math,hashlib
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw
ROOT=Path.cwd();OUT=ROOT/'output/busqueda-videos-20261023';rows=json.loads((OUT/'catalogo-videos.json').read_text(encoding='utf-8'));selected=[r for r in rows if r['source_family']=='hf_real']+json.loads((OUT/'mmfit-clips.json').read_text())
for batch in range(math.ceil(len(selected)/24)):
 group=selected[batch*24:(batch+1)*24];sheet=Image.new('RGB',(1280,math.ceil(len(group)/4)*205),'#edf0ed');draw=ImageDraw.Draw(sheet)
 for i,row in enumerate(group):
  c=cv2.VideoCapture(str(ROOT/row['file']));count=c.get(cv2.CAP_PROP_FRAME_COUNT);c.set(cv2.CAP_PROP_POS_FRAMES,int(count*.4));ok,frame=c.read();c.release()
  if ok:
   image=Image.fromarray(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB));image.thumbnail((310,172));x=(i%4)*320+(310-image.width)//2;y=(i//4)*205;sheet.paste(image,(x,y))
  draw.text(((i%4)*320+5,(i//4)*205+174),f'{batch*24+i:02d} '+Path(row['file']).name[:40],fill='black')
 sheet.save(OUT/f'contacto-videos-{batch+1}.jpg')
results=[]
for r in rows:
 if r['source_family']!='mendeley':continue
 prior=ROOT/'data/datasets/mendeley-multiview-20261023'/Path(r['file']).name
 if not prior.exists():continue
 c=cv2.VideoCapture(str(prior));d=cv2.VideoCapture(str(ROOT/r['file']));n=min(c.get(7),d.get(7));pairs=[]
 for fraction in (.1,.3,.5,.7,.9):
  index=int(n*fraction);c.set(1,index);d.set(1,index);ok,f=c.read();ok2,g=d.read()
  if ok and ok2:
   f=cv2.resize(cv2.cvtColor(f,cv2.COLOR_BGR2GRAY),(96,96)).astype(float);g=cv2.resize(cv2.cvtColor(g,cv2.COLOR_BGR2GRAY),(96,96)).astype(float);pairs.append(dict(frame=index,mae=float(np.abs(f-g).mean()),correlation=float(np.corrcoef(f.ravel(),g.ravel())[0,1])))
 c.release();d.release();results.append(dict(file=r['file'],prior=prior.relative_to(ROOT).as_posix(),checks=pairs,scope='Same published recording identity; byte encodings differ, not a new independent participant/example.'))
(OUT/'duplicados-entre-versiones.json').write_text(json.dumps(results,indent=2))
print('sheets',math.ceil(len(selected)/24),'version_pairs',len(results));print([(Path(r['file']).name,round(np.mean([x['mae'] for x in r['checks']]),2)) for r in results])
