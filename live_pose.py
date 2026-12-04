"""Fotogramas de webcam en memoria; detector aislado y sin estado entre imágenes."""
import atexit
import base64
import contextlib
import hashlib
import json
import math
import os
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TIMEOUT, FIRST_TIMEOUT = 25, 90  # segundos de espera por fotograma: normal y tras arrancar el proceso
MAX_FRAME = 300_000
YOLO_MODEL = ROOT / 'yolov8n-pose.pt'
YOLO_SHA256 = 'c6fa93dd1ee4a2c18c900a45c1d864a1c6f7aba75d84f91648a30b7fb641d212'


def map_yolo_landmarks(points):
    """Map COCO's actual 17 points to shared body slots; absent joints stay invisible."""
    if len(points) != 17 or any(len(point) != 3 for point in points):
        raise ValueError('Se requieren 17 puntos COCO con confianza.')
    mapped = [[0., 0., 0., 0.] for _ in range(33)]
    slots = [0, 2, 5, 7, 8, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]
    for slot, point in zip(slots, points):
        x, y, confidence = map(float, point)
        if all(math.isfinite(v) for v in (x, y, confidence)) and 0 <= x <= 1 and 0 <= y <= 1 and 0 <= confidence <= 1:
            mapped[slot] = [x, y, 0., confidence]
    return mapped


def count_distinct_people(boxes, poses, confidences):
    """Merge nested boxes only when their actual hip/knee estimates also coincide."""
    kept = []
    for index in sorted(range(len(boxes)), key=lambda i:confidences[i], reverse=True):
        box, points = boxes[index], poses[index]
        reliable = [points[i] for i in (11,12,13,14) if len(points)>i and points[i][2]>=.5]
        center = [sum(p[axis] for p in reliable)/len(reliable) for axis in (0,1)] if len(reliable)>=2 else None
        duplicate = False
        for other, other_center in kept:
            intersection = max(0,min(box[2],other[2])-max(box[0],other[0]))*max(0,min(box[3],other[3])-max(box[1],other[1]))
            area = min(max(0,box[2]-box[0])*max(0,box[3]-box[1]), max(0,other[2]-other[0])*max(0,other[3]-other[1]))
            scale = max(math.hypot(box[2]-box[0],box[3]-box[1]),math.hypot(other[2]-other[0],other[3]-other[1]))
            if area>0 and intersection/area>=.8 and center and other_center and math.dist(center,other_center)<=.1*scale:
                duplicate = True
                break
        if not duplicate:
            kept.append((box,center))
    return len(kept)


class LivePose:
    def __init__(self, kind='yolo'):
        self.lock = threading.Lock()
        self.process = None
        self.responses = None
        self.touched = 0
        self.kind = kind

    def _close(self):
        process, self.process = self.process, None
        if process:
            if process.poll() is None:
                process.kill()
            process.wait(timeout=5)
            for pipe in (process.stdin, process.stdout):
                if pipe:
                    pipe.close()

    def close(self):
        with self.lock:
            self._close()

    def expire(self):
        if self.lock.acquire(blocking=False):
            try:
                if time.monotonic() - self.touched > 60:
                    self._close()
            finally:
                self.lock.release()

    def _start(self):
        from depth_service import depth_python
        if self.kind == 'yolo':
            executable = os.environ.get('SQUAT_YOLO_PYTHON') or sys.executable
            if not Path(executable).is_file():
                raise RuntimeError('No se encuentra el entorno local de YOLO.')
            python = [executable]
        else:
            python = depth_python()
        process = subprocess.Popen([*python, str(ROOT / 'live_pose.py'), '--worker', self.kind], cwd=ROOT,
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        responses = queue.Queue(maxsize=2)

        def read():
            try:
                for line in process.stdout:
                    responses.put(line)
            except (OSError, ValueError):
                pass
            finally:
                responses.put(None)

        threading.Thread(target=read, daemon=True).start()
        self.process, self.responses = process, responses

    def infer(self, content):
        if not content or len(content) > MAX_FRAME or not content.startswith(b'\xff\xd8'):
            raise ValueError('Envíe un fotograma JPEG de hasta 300 kB y 640 × 640 píxeles.')
        if not self.lock.acquire(blocking=False):
            raise BlockingIOError('El detector está ocupado. Pruebe de nuevo en unos instantes.')
        try:
            self.touched = time.monotonic()
            fresh = not self.process or self.process.poll() is not None
            if fresh:
                self._close()
                self._start()
            self.process.stdin.write(base64.b64encode(content) + b'\n')
            self.process.stdin.flush()
            # El primer fotograma incluye la carga del detector (PyTorch o MediaPipe), que en frío puede
            # superar con holgura el tiempo normal de respuesta; se le concede más margen solo esa vez.
            response = self.responses.get(timeout=FIRST_TIMEOUT if fresh else TIMEOUT)
            if response is None:
                raise RuntimeError('worker closed')
            result = json.loads(response)
            if result.get('error'):
                raise ValueError('Fotograma ilegible o superior a 640 × 640 píxeles.')
            return result
        except ValueError:
            raise
        except (OSError, RuntimeError, queue.Empty) as error:
            self._close()
            environment = 'YOLO/PyTorch y los pesos locales' if self.kind == 'yolo' else 'MediaPipe'
            raise RuntimeError(f'No se pudo iniciar el detector de la webcam, que es opcional. Para instalarlo: «python iniciar.py --profundidad». (Detalle: {environment}).') from error
        finally:
            self.lock.release()


def serve(infer):
    import cv2
    import numpy as np
    for line in sys.stdin.buffer:
        try:
            content = base64.b64decode(line.rstrip(b'\n'), validate=True)
            if len(content) > MAX_FRAME:
                raise ValueError('size')
            image = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_COLOR)
            if image is None or max(image.shape[:2]) > 640:
                raise ValueError('dimensions')
            start = time.monotonic()
            response = infer(image)
            response.update(width=image.shape[1], height=image.shape[0], inference_ms=round((time.monotonic()-start)*1000),
                            retained_frame=False, competition_valid=None)
        except (ValueError, cv2.error):
            response = dict(error=True)
        print(json.dumps(response, allow_nan=False), flush=True)


def worker():
    os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = '409600'
    sys.modules['tensorflow'] = None
    if sys.argv[-1] == 'yolo':
        yolo_worker()
        return
    # MediaPipe's dependencies stay isolated from the YOLO runtime.
    sys.path.insert(0, str(ROOT / 'data/runtime/mediapipe'))
    import cv2
    import mediapipe as mp
    if mp.__version__ != '0.10.21':
        raise RuntimeError('MediaPipe 0.10.21 required')
    # Static image mode avoids sharing temporal tracking between browsers.
    holistic = sys.argv[-1] == 'holistic'
    factory = mp.solutions.holistic.Holistic if holistic else mp.solutions.pose.Pose
    with factory(static_image_mode=True, model_complexity=1,
                                min_detection_confidence=.6) as detector:
        def infer(image):
            result = detector.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))
            landmarks = [[p.x, p.y, p.z, p.visibility] for p in result.pose_landmarks.landmark] if result.pose_landmarks else []
            return dict(landmarks=landmarks, detector='MediaPipe Holistic 0.10.21' if holistic else 'MediaPipe Pose 0.10.21')
        serve(infer)


def yolo_worker():
    config = ROOT / 'data/runtime/yolo-webcam'
    config.mkdir(parents=True, exist_ok=True)
    os.environ['YOLO_CONFIG_DIR'] = str(config)
    os.environ['YOLO_AUTOINSTALL'] = 'false'
    os.environ['OMP_NUM_THREADS'] = '8'
    if not YOLO_MODEL.is_file() or hashlib.sha256(YOLO_MODEL.read_bytes()).hexdigest() != YOLO_SHA256:
        raise RuntimeError('Faltan los pesos YOLOv8n Pose locales verificados. No se descargan automáticamente.')
    # Keep library diagnostics away from the JSON-lines protocol.
    with contextlib.redirect_stdout(sys.stderr):
        import cv2
        import torch
        import ultralytics
        from ultralytics import YOLO
        cv2.setNumThreads(1)
        torch.set_num_threads(8)
        torch.set_num_interop_threads(1)
        model = YOLO(str(YOLO_MODEL), task='pose')

    def infer(image):
        with contextlib.redirect_stdout(sys.stderr):
            result = model.predict(image, imgsz=640, device='cpu', conf=.25, verbose=False, save=False)[0]
        count = len(result.boxes)
        points = []
        distinct = 0
        if count:
            index = int(result.boxes.conf.argmax())
            xy = result.keypoints.xyn.cpu().tolist()
            confidence = result.keypoints.conf.cpu().tolist()
            poses = [[[x,y,c] for (x,y),c in zip(person,conf)] for person,conf in zip(xy,confidence)]
            points = map_yolo_landmarks(poses[index])
            distinct = count_distinct_people(result.boxes.xyxyn.cpu().tolist(),poses,result.boxes.conf.cpu().tolist())
        return dict(landmarks=points, detector='YOLOv8n Pose', package_version=ultralytics.__version__,
                    model_sha256=YOLO_SHA256, source_landmark_count=17, coordinate_dimensions=2,
                    landmark_schema='common_body_33_slots_v1', people_detected=distinct, person_boxes=count)
    serve(infer)


detector = LivePose()
bottom_detector = LivePose('holistic')
atexit.register(detector.close)
atexit.register(bottom_detector.close)

if __name__ == '__main__' and '--worker' in sys.argv:
    worker()
