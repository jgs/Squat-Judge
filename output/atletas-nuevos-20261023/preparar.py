"""Record evaluation plan and inspect original frames before model inference."""
import csv
import hashlib
import json
from pathlib import Path

import cv2
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def main():
    models = {}
    for name, folder, file in [
        ('v4', 'depth-mediapipe-v4-normalized-20261023', 'classifier.npz'),
        ('mixed_previous', 'depth-mixed-research-20261023', 'research-classifier.npz'),
        ('v6', 'depth-holistic-isotropic-v6-20261023', 'classifier.npz'),
    ]:
        path = ROOT / 'data/models' / folder / file
        models[name] = dict(path=path.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    plan = dict(scope='External fixed-model development evaluation; no retraining or threshold changes.',
                models=models, primary='v4',
                source='20 publisher participant IDs, not competitive lifters; side view only.',
                boundaries='Publisher bottom times; standing windows end halfway between consecutive bottoms. '
                           'Include all five published cycles per person; retain exclusions in denominator.',
                primary_visual_audit='Third repetition of each participant, selected before model inference. '
                                     'Assistant visual assessment only, not independent expert/IPF labels. '
                                     'Borderline and obscured anatomy remain unscored.',
                detector='Local Holistic 0.10.21, real dimensions, unchanged quality and motion gates.',
                no_training=True, no_default_change=True,
                exclusions=['OpenSim renders', 'Walking documentation clip', 'Exact or related prior content'],
                rejected_source='Zenodo 18399031 markerless ZIP has CSV only, no original videos in inventory.')
    plan_path = OUT / 'plan-previo.json'
    if not plan_path.exists():
        plan_path.write_text(json.dumps(plan, indent=2), encoding='utf-8')
    rows = []
    manifest = json.loads((OUT / 'manifest.json').read_text())
    for row in manifest:
        path = ROOT / row['file']
        if path.suffix.lower() not in ('.mp4', '.mov'):
            continue
        cap = cv2.VideoCapture(str(path))
        fps, frames = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        record = dict(row, fps=fps, frames=frames, duration=frames/fps,
                      width=int(cap.get(3)), height=int(cap.get(4)), annotations=[], cohort=False)
        if row['repo'] == 'nihar787airobotics/squat_dataset_publication':
            person = int(path.stem.replace('side_person', ''))
            boundary = path.parents[2] / 'processed/segments/side' / (path.stem + '_repetitions.csv')
            published = list(csv.DictReader(boundary.open(encoding='utf-8-sig')))
            bottoms = [float(r['bottom_timestamp_ms'])/1000 for r in published]
            for j, r in enumerate(published):
                record['annotations'].append(dict(
                    rep=int(r['rep_id']), bottom=bottoms[j],
                    start=0 if j == 0 else (bottoms[j-1]+bottoms[j])/2,
                    end=(frames-1)/fps if j == len(published)-1 else (bottoms[j]+bottoms[j+1])/2,
                    publisher_start=float(r['start_timestamp_ms'])/1000,
                    publisher_end=float(r['end_timestamp_ms'])/1000,
                    depth_label=None))
            record.update(cohort=True, participant_group=f'nihar-{person:02d}')
            sheet = Image.new('RGB', (1260, 800), 'white')
            draw = ImageDraw.Draw(sheet)
            for j, (delta, tag) in enumerate([(-.25, 'before'), (0, 'bottom'), (.25, 'after')]):
                sec = bottoms[2]+delta
                cap.set(cv2.CAP_PROP_POS_MSEC, sec*1000)
                ok, img = cap.read()
                if ok:
                    image = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
                    image.thumbnail((1250, 235))
                    sheet.paste(image, (0, j*260+25))
                    draw.text((5, j*260+5), f'Person {person}, rep 3, {tag}, {sec:.3f}s', fill='black')
            sheet.save(OUT / f'cohort-{person:02d}.jpg')
        cap.release()
        rows.append(record)
    (OUT / 'catalogo.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    print('Videos', len(rows), 'cohort', sum(r['cohort'] for r in rows),
          'published intervals', sum(len(r['annotations']) for r in rows))


if __name__ == '__main__':
    main()
