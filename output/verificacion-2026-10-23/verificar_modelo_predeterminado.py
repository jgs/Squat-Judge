"""Pruebas reales del adaptador, incluyendo una postura estática contrafactual."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import cv2
from depth_service import depth_model, evaluate_clip

OUT = Path(__file__).resolve().parent/'rehab26'
DATA = ROOT/'data/datasets/rehab26/probe-clips'
source = cv2.VideoCapture(str(DATA/'holdout-0.mp4'))
source.set(cv2.CAP_PROP_POS_FRAMES, 30)
ok, frame = source.read()
source.release()
assert ok
static = DATA/'static-pose.mp4'
writer = cv2.VideoWriter(str(static), cv2.VideoWriter_fourcc(*'mp4v'), 30, (frame.shape[1], frame.shape[0]))
assert writer.isOpened()
for _ in range(60):
    writer.write(frame)
writer.release()
assert depth_model().parent.name == 'depth-mediapipe-v4-normalized-20261023'
cases = [('rohan-default-v4', ROOT/'data/video-review/external-2026-10-23/rohan-squat.mp4', 8.5, 12.1),
         ('referencia-correcta-default-v4', DATA/'holdout-0.mp4', 0, None),
         ('referencia-superficial-default-v4', DATA/'holdout-1.mp4', 0, None),
         ('postura-estatica-default-v4', static, 0, None)]
results = []
for name, video, start, end in cases:
    result = evaluate_clip(video.read_bytes(), start, end, True)
    assert result['competition_valid'] is None
    if name == 'postura-estatica-default-v4':
        assert result.get('reason_code') == 'incomplete_motion'
    record = dict(case=name, result=result, source=str(video.relative_to(ROOT)))
    (OUT/(name+'.json')).write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
    results.append(record)
    print(name, result.get('label', result.get('reason')), flush=True)
(OUT/'verificacion-predeterminado.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')
