"""Comprobación con fotogramas reales; no sustituye una prueba con webcam física."""
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from live_pose import LivePose

complete = '--complete' in sys.argv
source = ROOT / ('data/datasets/atletas-nuevos-20261023/nihar787airobotics/squat_dataset_publication/data/raw/side/side_person13.mp4'
                 if complete else 'data/datasets/athlete-tests-20261023/03y/input_data/squat2_side.mp4')
reader = cv2.VideoCapture(str(source))
detector = LivePose('pose')  # Historical MediaPipe probe; independent of the app default.
records = []
try:
    for seconds in np.arange(5.2, 9.2, .125) if complete else np.arange(0, 4, .125):
        reader.set(cv2.CAP_PROP_POS_MSEC, seconds*1000)
        ok, frame = reader.read()
        assert ok
        height, width = frame.shape[:2]
        factor = min(640/width, 640/height)
        frame = cv2.resize(frame, (round(width*factor), round(height*factor)))
        ok, jpeg = cv2.imencode('.jpg', frame)
        assert ok
        started = time.monotonic()
        result = detector.infer(jpeg.tobytes())
        assert result['retained_frame'] is False and result['competition_valid'] is None
        assert len(result['landmarks']) in (0, 33)
        records.append(dict(seconds=seconds, response_ms=round((time.monotonic()-started)*1000), **result))
    # The second source is a stress probe: retain failures instead of promising coverage.
    if not complete:
        assert sum(bool(row['landmarks']) for row in records) >= 28
    ok, blank = cv2.imencode('.jpg', np.zeros((480,640,3), np.uint8))
    assert ok and detector.infer(blank.tobytes())['landmarks'] == []
    ok, too_wide = cv2.imencode('.jpg', np.zeros((100,700,3), np.uint8))
    assert ok
    try:
        detector.infer(too_wide.tobytes())
        raise AssertionError('Oversized dimensions accepted')
    except ValueError:
        pass
finally:
    reader.release()
    detector.close()

output = Path(__file__).with_name('webcam-repeticion-completa-20261026.json' if complete else 'webcam-fotogramas-reales-20261026.json')
output.write_text(json.dumps(dict(source=str(source.relative_to(ROOT)), physical_webcam_tested=False,
                                 regenerated_on='2026-11-08', regeneration_note='MediaPipe baseline re-executed after the YOLO integration probe reused this derived report filename. Original timings are not reproduced.',
                                 blank_rejected=True, oversized_dimensions_rejected=True,
                                 frames=records), indent=2), encoding='utf-8')
print(json.dumps(dict(frames=len(records), detected=sum(bool(row['landmarks']) for row in records),
                     response_ms=[row['response_ms'] for row in records], report=str(output))))
