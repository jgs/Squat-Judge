"""Ejecutar la API real con cinco JPEG locales; no es validación de webcam física."""
import json
import time
from pathlib import Path

import cv2
import requests

ROOT = Path(__file__).resolve().parents[2]
source = ROOT / 'data/datasets/athlete-tests-20261023/03y/input_data/squat3.mp4'
capture = cv2.VideoCapture(str(source))
files = []
times = [3.5, 3.625, 3.75, 3.875, 4]
try:
    for seconds in times:
        capture.set(cv2.CAP_PROP_POS_MSEC, seconds*1000)
        ok, frame = capture.read()
        assert ok
        height, width = frame.shape[:2]
        scale = min(1, 640/max(width, height))
        frame = cv2.resize(frame, (round(width*scale), round(height*scale)))
        ok, jpeg = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY,75])
        assert ok
        files.append(('files', ('frame.jpg', jpeg.tobytes(), 'image/jpeg')))
finally:
    capture.release()

started = time.monotonic()
response = requests.post('http://127.0.0.1:8000/api/live/depth', files=files,
                         data=dict(timestamps=json.dumps(times),side='left'), timeout=30)
assert response.status_code == 200, response.text
result = response.json()
assert result.get('model_sha256') == '4c4cc52822a65faf6ef6ad074b57b468fa22991fb2c5fbb556b5f74a0d26134a', result
assert result['support_frames'] == 5 and result['competition_valid'] is None and result['retained_frames'] is False
assert 0 <= result['score_valid_reference'] <= 1
report = dict(source=str(source.relative_to(ROOT)), timestamps=times, physical_webcam_tested=False,
              response_seconds=round(time.monotonic()-started,3), result=result)
Path(__file__).with_name('profundidad-directo-api-20261026.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
