import json,cv2
from pathlib import Path
from PIL import Image,ImageDraw
out=Path('output/busqueda-videos-20261023');rows=json.loads((out/'catalogo-videos.json').read_text(encoding='utf-8'));names={'squat_10.mp4','squat_14.mp4','squat_15.mp4','squat_25.mp4'};selected=[r for r in rows if r['source_family']=='hf_real' and Path(r['file']).name in names];sheet=Image.new('RGB',(1200,690),'white');d=ImageDraw.Draw(sheet)
for col,r in enumerate(selected):
 c=cv2.VideoCapture(r['file']);count=int(c.get(7))
 for row,fraction in enumerate((.1,.5,.9)):
  index=int(count*fraction);c.set(1,index);ok,f=c.read()
  if ok:
   im=Image.fromarray(cv2.cvtColor(f,cv2.COLOR_BGR2RGB));im.thumbnail((294,200));sheet.paste(im,(col*300+(294-im.width)//2,row*230))
  d.text((col*300+2,row*230+203),Path(r['file']).name+f' frame {index}',fill='black')
 c.release()
sheet.save(out/'contacto-laterales-con-barra.jpg');(out/'candidatos-laterales-con-barra.json').write_text(json.dumps(selected,indent=2))
