"""Reproducir fotogramas reales para comparar contadores; no es precisión arbitral."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from live_pose import LivePose

detector = LivePose()
rows = []
try:
    for name in ('squat3.mp4', 'squat4.mp4'):
        source = ROOT / 'data/datasets/athlete-tests-20261023/03y/input_data' / name
        capture = cv2.VideoCapture(str(source))
        frames = []
        try:
            duration = capture.get(cv2.CAP_PROP_FRAME_COUNT)/capture.get(cv2.CAP_PROP_FPS)
            for seconds in np.arange(0, duration-.02, .125):
                capture.set(cv2.CAP_PROP_POS_MSEC, seconds*1000)
                ok, frame = capture.read()
                if not ok:
                    break
                height, width = frame.shape[:2]
                scale = min(1, 640/max(width, height))
                frame = cv2.resize(frame, (round(width*scale), round(height*scale)))
                ok, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
                assert ok
                result = detector.infer(jpeg.tobytes())
                frames.append(dict(seconds=float(seconds), **result))
        finally:
            capture.release()
        rows.append(dict(source=str(source.relative_to(ROOT)), frames=frames))
finally:
    detector.close()

output = Path(__file__).with_name('contador-regresion-20261026.json')
output.write_text(json.dumps(dict(physical_webcam_tested=False, accuracy_claim=False, rows=rows)), encoding='utf-8')
print(json.dumps([dict(source=row['source'], frames=len(row['frames']), detected=sum(bool(frame['landmarks']) for frame in row['frames'])) for row in rows]))
