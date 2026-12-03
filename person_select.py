"""Elegir a la persona que levanta cuando hay más gente en el plano.

MediaPipe sigue a una sola persona y, con ayudantes o público, puede quedarse con otra. Un detector de varias
personas (YOLOv8n-pose local) localiza a quien está tumbado en el banco y devuelve un recorte para la extracción.
No identifica a nadie: solo usa la orientación del tronco y el tamaño.
"""
from pathlib import Path

import numpy as np

MODEL = Path(__file__).resolve().parent / 'yolov8n-pose.pt'
LYING = .6          # |componente vertical| del tronco por debajo de la cual se considera tumbado
MARGIN = .12


def torso_of(keypoints):
    """Hombro y cadera (COCO) del lado más fiable, o None si no se ven."""
    points = np.asarray(keypoints, float)
    if points.shape != (17, 3):
        return None
    shoulders, hips = points[[5, 6]], points[[11, 12]]
    if min(shoulders[:, 2].max(), hips[:, 2].max()) < .5:
        return None
    def pick(pair):
        return pair[pair[:, 2].argmax(), :2] if abs(pair[0, 2]-pair[1, 2]) > .3 else pair[:, :2].mean(0)
    return pick(shoulders), pick(hips)


def lying_region(frames, size):
    """Recorte [x, y, ancho, alto] que contiene a la persona tumbada en la mayoría de los fotogramas, o None.

    frames: por fotograma muestreado, lista de (caja xyxy, 17 puntos COCO con confianza) en píxeles.
    """
    boxes = []
    for people in frames:
        lying = []
        for box, keypoints in people:
            torso = torso_of(keypoints)
            if torso is None:
                continue
            shoulder, hip = torso
            length = float(np.hypot(*(shoulder-hip)))
            if length > 1 and abs(shoulder[1]-hip[1])/length < LYING:
                lying.append((length, box))
        if lying:
            boxes.append(max(lying, key=lambda item: item[0])[1])
    if len(boxes) < max(3, len(frames)//2):
        return None
    boxes = np.asarray(boxes, float)
    x0, y0 = np.percentile(boxes[:, 0], 5), np.percentile(boxes[:, 1], 5)
    x1, y1 = np.percentile(boxes[:, 2], 95), np.percentile(boxes[:, 3], 95)
    pad_x, pad_y = MARGIN*(x1-x0), MARGIN*(y1-y0)
    x0, y0 = max(0, int(x0-pad_x)), max(0, int(y0-pad_y))
    x1, y1 = min(int(size[0]), int(x1+pad_x)), min(int(size[1]), int(y1+pad_y))
    return [x0, y0, x1-x0, y1-y0] if x1-x0 >= 32 and y1-y0 >= 32 else None


def people_count(frames):
    """Número habitual de personas con tronco visible en los fotogramas muestreados."""
    counts = [sum(torso_of(keypoints) is not None for _, keypoints in people) for people in frames]
    return int(np.median(counts)) if counts else 0


def scan(video, start, end, every=3):
    """Detecciones de YOLOv8n-pose en uno de cada `every` fotogramas del tramo, ya orientados. Devuelve (frames, tamaño)."""
    import cv2
    from ultralytics import YOLO
    from video_orientation import configure_orientation, upright_frame
    if not MODEL.is_file():
        raise ValueError('Falta yolov8n-pose.pt. No se descargará automáticamente.')
    model, capture, frames, size, index = YOLO(str(MODEL)), cv2.VideoCapture(str(video)), [], None, 0
    try:
        angle = configure_orientation(capture)
        while True:
            ok, frame = capture.read()
            if not ok:
                break
            seconds = capture.get(cv2.CAP_PROP_POS_MSEC)/1000
            if seconds < start:
                continue
            if seconds > end:
                break
            index += 1
            if index % every != 1:
                continue
            frame = upright_frame(frame, angle)
            size = [int(frame.shape[1]), int(frame.shape[0])]
            found = model.predict(frame, verbose=False, imgsz=640)[0]
            people = []
            if found.keypoints is not None and len(found.boxes):
                people = list(zip(found.boxes.xyxy.cpu().numpy().tolist(), found.keypoints.data.cpu().numpy().tolist()))
            frames.append(people)
    finally:
        capture.release()
    return frames, size
