"""Real video padding with fresh application extraction; preserve frames and body pixels."""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
DATA = ROOT/'data/datasets/rehab26/isotropic-local/video-checks'


def write_clip(source, destination, first=0, last=None, padded=False):
    import cv2
    import numpy as np
    cap = cv2.VideoCapture(str(source))
    fps = cap.get(cv2.CAP_PROP_FPS)
    last = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))-1 if last is None else last
    cap.set(cv2.CAP_PROP_POS_FRAMES, first)
    frames, writer = 0, None
    try:
        for index in range(first, last+1):
            ok, image = cap.read()
            if not ok or round(cap.get(cv2.CAP_PROP_POS_FRAMES)) != index+1:
                raise ValueError('Frame retrieval mismatch')
            height, width = image.shape[:2]
            if padded:
                canvas = np.zeros((height, width*2, 3), dtype=image.dtype)
                canvas[:, width//2:width//2+width] = image
                image = canvas
            if writer is None:
                writer = cv2.VideoWriter(str(destination), cv2.VideoWriter_fourcc(*'mp4v'), fps,
                                         (image.shape[1], image.shape[0]))
                if not writer.isOpened():
                    raise ValueError('Video writer unavailable')
            writer.write(image)
            frames += 1
    finally:
        cap.release()
        if writer:
            writer.release()
    return dict(frames=frames, fps=fps, source=str(source.relative_to(ROOT)), first_frame=first, last_frame=last,
                file=destination.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                padded=padded, scope='Re-encoded without frame insertion; padding retains body pixels before encoding')


def main():
    import numpy as np
    import tensorflow as tf
    from evaluate_depth_video import evaluate
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    DATA.mkdir(parents=True, exist_ok=True)
    with np.load(ROOT/'data/datasets/rehab26/isotropic-local/prepared.npz', allow_pickle=False) as data:
        rows = json.loads(str(data['metadata']))['records']
    selected = []
    for label in (1, 0):
        row = next(r for r in rows if r['split'] == 'test' and r['label'] == label)
        source = ROOT/row['pose_file']
        source = source.with_name(source.name.replace('pose-', 'clip-')).with_suffix('.mp4')
        selected.append(dict(name='rehab-'+str(label), source=source, first=0, last=None, reference=label))
    cfrep = ROOT/'data/datasets/athlete-tests-20261023/lc-leonardo/CFRep/squat_side_m32_9_3.mp4'
    selected.append(dict(name='cfrep-valid', source=cfrep, first=4, last=48, reference='publisher_combined_valid'))
    models = {'v4': ROOT/'data/models/depth-mediapipe-v4-normalized-20261023/classifier.npz',
              'v6': ROOT/'data/models/depth-holistic-isotropic-v6-20261023/classifier.npz'}
    results = []
    for row in selected:
        for padded in (False, True):
            dest = DATA/(row['name']+('-padded' if padded else '-control')+'.mp4')
            provenance = write_clip(row['source'], dest, row['first'], row['last'], padded)
            record = dict(name=row['name'], reference=row['reference'], provenance=provenance, results={})
            for name, model in models.items():
                args = argparse.Namespace(video=str(dest), model=str(model), start=0,
                                          end=(provenance['frames']-1)/provenance['fps'],
                                          roi=None, target_confirmed=True, side_view=True, bottom_visible=True,
                                          compare_candidate=False,
                                          pose_python='C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe')
                record['results'][name] = evaluate(args)
                print(row['name'], padded, name, record['results'][name].get('score_valid', record['results'][name].get('reason')), flush=True)
            results.append(record)
            (OUT/'integracion-video.json').write_text(json.dumps(dict(
                scope='Fresh per-interval detector; re-encoded matched original/padded clips. Already observed source references, not independent IPF accuracy.',
                videos=results), indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
