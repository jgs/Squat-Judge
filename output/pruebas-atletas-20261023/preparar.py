"""Inspect local video integrity, annotation alignment and previous exact duplicates."""

import hashlib
import json
import sys
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from video_orientation import configure_orientation, upright_frame  # noqa: E402

manifest = json.loads((OUT/'manifest.json').read_text())
previous = json.loads((ROOT/'output/busqueda-videos-20261023/catalogo-videos.json').read_text(encoding='utf-8'))
known = {r['sha256']: r['file'] for r in previous}
for path in (ROOT/'data/video-review').rglob('*'):
    if path.suffix.lower() in {'.mp4', '.mov', '.avi'}:
        known[hashlib.sha256(path.read_bytes()).hexdigest()] = path.relative_to(ROOT).as_posix()
rows = []
for item in manifest:
    path = ROOT/item['file']
    if path.suffix.lower() not in {'.mp4', '.mov'}:
        continue
    cap = cv2.VideoCapture(str(path))
    angle = configure_orientation(cap)
    fps, frames = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if not cap.isOpened() or fps <= 0 or frames < 1:
        raise ValueError('Invalid video '+str(path))
    images = []
    decode_samples = []
    for fraction in (.1, .5, .9):
        cap.set(cv2.CAP_PROP_POS_FRAMES, min(frames-1, int(frames*fraction)))
        ok, frame = cap.read()
        decode_samples.append(dict(fraction=fraction, decoded=bool(ok)))
        if not ok:
            images.append(Image.new('RGB', (298, 210), '#ddddee'))
            continue
        frame = upright_frame(frame, angle)
        images.append(Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)))
    cap.release()
    view = 'side' if '_side_' in path.stem else 'front' if '_front_' in path.stem else 'diagonal' if '_diag_' in path.stem else 'pending'
    row = dict(item, fps=fps, frames=frames, duration=frames/fps, view=view,
               rotation_degrees=angle, previous_duplicate=known.get(item['sha256']), annotations=[], decode_samples=decode_samples)
    if item['repo'] == 'lc-leonardo/CFRep' and view == 'side':
        annotations = list((path.parent/'json_keypoints/squat'/path.stem).glob('*ViTPose*.json'))
        data = json.loads(annotations[0].read_text())
        blocks = [a for a in data['annotations'] if a['label'] in {'rep', 'no-rep'}]
        binary = ''.join('1' if a['label'] == 'rep' else '0' for a in blocks)
        valid = (binary == data['binary_label'] and data['metadata']['total_frames'] == frames
                 and len(data['frames']) == frames and all(0 <= a['start'] < a['end'] < frames for a in blocks)
                 and all(a['end'] < b['start'] for a, b in zip(blocks, blocks[1:])))
        row['publisher_annotation_verified'] = valid
        row['publisher_binary_label'] = data['binary_label']
        row['annotations'] = blocks if valid else []
    rows.append(row)
    strip = Image.new('RGB', (900, 240), '#eeeeee')
    draw = ImageDraw.Draw(strip)
    for i, image in enumerate(images):
        image.thumbnail((298, 210))
        strip.paste(image, (300*i+(298-image.width)//2, 0))
    draw.text((4, 215), f'{len(rows)-1:02d} {path.parent.name}/{path.name}', fill='black')
    strip.save(OUT/f'contact-{len(rows)-1:02d}.jpg')
(OUT/'catalogo.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
for offset in range(0, len(rows), 9):
    sheet = Image.new('RGB', (900, 240*min(9, len(rows)-offset)), '#eeeeee')
    for i in range(min(9, len(rows)-offset)):
        sheet.paste(Image.open(OUT/f'contact-{offset+i:02d}.jpg'), (0, 240*i))
    sheet.save(OUT/f'contactos-{offset//9+1}.jpg')
print(json.dumps({'videos': len(rows), 'bytes': sum(r['bytes'] for r in rows),
                  'previous_duplicates': sum(bool(r['previous_duplicate']) for r in rows),
                  'verified_annotation_videos': sum(r.get('publisher_annotation_verified', False) for r in rows)}))
