"""Plot actual detector outputs on paired source frames for qualitative review."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
manifest = json.loads((OUT/'manifest.json').read_text())
modes = ['mp_pose_static','mp_pose_video','mp_holistic_static','yolo8n','yolo26n']
data = {mode:json.loads((OUT/f'{mode}.json').read_text()) for mode in modes}
labels = ['Original','MediaPipe actual','MediaPipe temporal','Holistic fondo','YOLOv8n Pose','YOLO26n Pose']
font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',15)
small = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',12)
groups = [['Caso 01','Caso 05','Caso 04'],['Caso 08','Caso 02','Caso 09']]
for number, cases in enumerate(groups,1):
    width, height = 260,350
    sheet = Image.new('RGB',(width*6,height*3+45),'#f2f5f1')
    draw = ImageDraw.Draw(sheet)
    draw.text((15,10),'Mismas imágenes · puntos reales · cadera naranja, rodilla verde · confianza/visibilidad ≥ 0,5',font=font,fill='#243b2d')
    for row,case_id in enumerate(cases):
        index = next(i for i,c in enumerate(manifest['cases']) if c['case_id']==case_id)
        case = manifest['cases'][index]
        seconds = case['reference_bottom'] if case['reference_bottom'] is not None else (case['start']+case['end'])/2
        frame_index = min(range(len(case['frames'])),key=lambda i:abs(case['frames'][i]['seconds']-seconds))
        frame = case['frames'][frame_index]
        for column,mode in enumerate([None,*modes]):
            image = Image.open(ROOT/frame['file']).convert('RGB')
            scale = min((width-16)/image.width,(height-65)/image.height)
            dimensions = (round(image.width*scale),round(image.height*scale))
            image = image.resize(dimensions)
            x = column*width+(width-image.width)//2
            y = 45+row*height+48
            sheet.paste(image,(x,y))
            draw.text((column*width+10,45+row*height+5),f'{case_id} · {labels[column]}',font=font,fill='#21382b')
            draw.text((column*width+10,45+row*height+27),f'{frame["seconds"]:.2f} s · lado {case["reference_side"]}',font=small,fill='#526358')
            if mode is None:
                continue
            points = data[mode]['cases'][index]['frames'][frame_index]['landmarks']
            ids = ([11,23,25,27] if case['reference_side']=='left' else [12,24,26,28]) if mode.startswith('mp_') else ([5,11,13,15] if case['reference_side']=='left' else [6,12,14,16])
            def good(i):
                return len(points)>i and points[i][3]>=.5 and 0<=points[i][0]<=1 and 0<=points[i][1]<=1
            def position(i):
                return (x+points[i][0]*image.width,y+points[i][1]*image.height)
            for a,b in zip(ids,ids[1:]):
                if good(a) and good(b):
                    draw.line([position(a),position(b)],fill='#14201f',width=6)
                    draw.line([position(a),position(b)],fill='#fafafa',width=3)
            for i,color in zip(ids,['#ffffff','#ff9f35','#38edb3','#68a9ff']):
                if good(i):
                    cx,cy=position(i);draw.ellipse([cx-5,cy-5,cx+5,cy+5],fill=color,outline='#17252a',width=1)
            if not points:
                draw.rectangle([x+3,y+image.height-24,x+90,y+image.height-3],fill='#792f26')
                draw.text((x+7,y+image.height-23),'Sin postura',font=small,fill='#ffffff')
    sheet.save(OUT/f'comparacion-{number}.jpg',quality=93)
print('Two paired contact sheets generated.')
