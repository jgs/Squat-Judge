"""Estimación experimental sobre cinco imágenes reales del fondo observado."""
import math
import os
import atexit

import numpy as np

from depth_bottom import predict_bottom
from live_pose import ROOT, bottom_detector, MAX_FRAME, LivePose

MODEL = ROOT / 'data/models/depth-bottom-v1-20261026/classifier.npz'
YOLO_MODEL = ROOT / 'data/models/depth-yolo-bottom-v1-20261108/classifier.npz'
# A separate lazy worker keeps five-image judgement from competing with webcam tracking.
yolo_bottom_detector = LivePose('yolo')
atexit.register(yolo_bottom_detector.close)


def evaluate_yolo_bottom(images, timestamps, side):
    from depth_yolo import predict
    base = dict(experimental=True, competition_valid=None, retained_frames=False,
                method='yolo_bottom_five_observations', task='bottom_standard_vs_shallow',
                reason='Versión YOLO experimental. No certifica profundidad IPF ni la validez completa del intento.')
    if not YOLO_MODEL.is_file():
        return dict(base, verdict='not_evaluable', title='No evaluable', reason='Falta el clasificador YOLO experimental.')
    rows = [yolo_bottom_detector.infer(image) for image in images]
    try:
        result = predict(rows, side, YOLO_MODEL)
    except (OSError, ValueError, KeyError) as error:
        return dict(base, verdict='not_evaluable', title='No evaluable', reason=str(error))
    title = {'sufficient':'Profundidad suficiente según el modelo', 'insufficient':'Profundidad insuficiente según el modelo',
             'uncertain':'No concluyente'}[result['verdict']]
    return dict(base, **{k:v for k,v in result.items() if k not in base}, title=title,
                bottom_seconds=timestamps[2], support_frames=5)


def evaluate_live_bottom(images, timestamps, side):
    if (side not in ('left', 'right') or len(images) != 5 or len(timestamps) != 5
            or any(isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t) for t in timestamps)
            or any(not 0 < b-a <= .3 for a, b in zip(timestamps, timestamps[1:]))
            or timestamps[-1]-timestamps[0] > .8
            or any(not image or len(image) > MAX_FRAME or not image.startswith(b'\xff\xd8') for image in images)):
        raise ValueError('Se necesitan cinco fotogramas JPEG reales y consecutivos del fondo, con tiempos y lado válidos.')
    mode = os.environ.get('SQUAT_LIVE_DEPTH_MODEL', 'holistic')
    if mode == 'yolo':
        return evaluate_yolo_bottom(images, timestamps, side)
    if mode != 'holistic':
        raise ValueError('SQUAT_LIVE_DEPTH_MODEL debe ser holistic o yolo.')
    base = dict(experimental=True, competition_valid=None, retained_frames=False,
                method='live_bottom_five_observations', task='bottom_standard_vs_shallow',
                reason='Estimación de profundidad del fondo observado. Revisa el resultado; no certifica la validez completa del intento.')
    if not MODEL.is_file():
        return dict(base, verdict='not_evaluable', title='No evaluable', reason='Falta el modelo local del punto más bajo.')
    rows = [bottom_detector.infer(image) for image in images]
    if any(len(row['landmarks']) != 33 for row in rows) or len({(row['width'], row['height']) for row in rows}) != 1:
        return dict(base, verdict='not_evaluable', title='No evaluable', reason='No se han seguido las articulaciones en todo el fondo observado.')
    raw = np.asarray([row['landmarks'] for row in rows], dtype=float)
    ids = [11, 23, 25] if side == 'left' else [12, 24, 26]
    selected = raw[:, ids]
    if (not np.isfinite(raw).all() or (selected[:, :, 3] < .5).any()
            or (selected[:, :, :2] < 0).any() or (selected[:, :, :2] > 1).any()):
        return dict(base, verdict='not_evaluable', title='No evaluable', reason='Muestra hombro, cadera y rodilla de perfil durante el fondo.')
    size = [rows[0]['width'], rows[0]['height']]
    xy = selected[:, :, :2] * size
    thigh = np.linalg.norm(xy[:, 1]-xy[:, 2], axis=1)
    depth_ratio = float(np.median((xy[:, 1, 1]-xy[:, 2, 1])/np.maximum(thigh, 1e-6)))
    for a, b in ((0, 1), (1, 2)):
        lengths = np.linalg.norm(xy[:, a]-xy[:, b], axis=1)
        if lengths.min() < 10 or lengths.min()/np.quantile(lengths, .9) < .35:
            return dict(base, verdict='not_evaluable', title='No evaluable', reason='Las articulaciones no son estables en el fondo.')
    try:
        score, contract = predict_bottom(raw.reshape(5, 132), size, dict(visible_side=side, extracted_pose_index=2), MODEL)
    except (OSError, ValueError, KeyError):
        return dict(base, verdict='not_evaluable', title='No evaluable', reason='El modelo local del punto más bajo no está disponible o no es compatible.')
    verdict = 'sufficient' if score >= .6 else 'insufficient' if score <= .4 else 'uncertain'
    title = {'sufficient':'Profundidad suficiente según el modelo', 'insufficient':'Profundidad insuficiente según el modelo',
             'uncertain':'No concluyente'}[verdict]
    return dict(base, verdict=verdict, title=title, model_sha256=contract['model_sha256'], score_valid_reference=score,
                joint_center_depth_ratio=depth_ratio,
                bottom_seconds=timestamps[2], support_frames=5, detector='Holistic 0.10.21 · imágenes independientes')
