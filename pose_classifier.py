"""Contrato y abstención del clasificador experimental de postura.

Una clase de una red no constituye validez arbitral ni evaluación de seguridad.
"""
import hashlib
import json
import math
from pathlib import Path


YOLO_CONTRACT = {
    'version': 1, 'detector': 'yolov8n-pose', 'landmarks': 17,
    'channels': ['x', 'y', 'confidence'], 'coordinates': 'image_normalized',
    'centering': 'hip_xy_only', 'window': 30,
}
CLASS_LABELS = {0: 'Inválida', 1: 'Válida'}


def model_status(model_path, input_contract=YOLO_CONTRACT):
    """Leer el contrato ligado por huella al artefacto, antes de cargar la red."""
    path = Path(model_path)
    result = {'ready': False, 'status': 'No evaluable', 'requires_retraining': True}
    try:
        contract = json.loads(path.with_suffix('.contract.json').read_text(encoding='utf-8'))
        if not isinstance(contract, dict):
            raise ValueError('Contrato del modelo no válido.')
        if contract.get('model_sha256') != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError('Contrato ausente o huella del modelo distinta.')
        if contract.get('features') != input_contract:
            raise ValueError('Las características de entrada no coinciden con el entrenamiento. Reentrene con el mismo detector y preprocesado.')
        if contract.get('classes') != {'0': 'Invalid', '1': 'Valid'}:
            raise ValueError('Orden de clases sin verificar: no se emite clasificación.')
        result['requires_retraining'] = False
        validation = contract.get('validation', {})
        if (validation.get('reviewed') is not True or validation.get('athlete_disjoint') is not True
                or not isinstance(validation.get('report'), str) or not validation['report'].strip()):
            raise ValueError('Falta validación independiente por atleta y revisión del informe: no se emite clasificación.')
    except (OSError, ValueError, TypeError, KeyError) as error:
        result['reason'] = str(error)
        return result
    return dict(result, ready=True, status='Clasificador experimental disponible', reason='No sustituye la revisión arbitral.')


def normalize_yolo(keypoints, width, height):
    """x/y normalizadas y centradas; confianza preservada, nunca usada como Z."""
    import numpy as np
    points = np.array(keypoints, dtype=float, copy=True)
    if (points.shape != (17, 3) or not np.isfinite(points).all()
            or not math.isfinite(width) or not math.isfinite(height) or width <= 0 or height <= 0):
        raise ValueError('Postura o dimensiones no válidas.')
    if ((points[:, 2] < 0) | (points[:, 2] > 1)).any():
        raise ValueError('Confianzas de postura fuera de rango.')
    if ((points[:, 0] < 0) | (points[:, 0] > width) | (points[:, 1] < 0) | (points[:, 1] > height)).any():
        raise ValueError('Puntos de postura fuera de la imagen.')
    if (points[[11, 12], 2] < .5).any():
        raise ValueError('Caderas no localizadas con suficiente calidad; no normalizar esta ventana.')
    points[:, :2] /= [width, height]
    points[:, :2] -= points[[11, 12], :2].mean(axis=0)
    return points.reshape(51)


def interpret_scores(scores):
    """Índice 0=Invalid, 1=Valid, según el entrenamiento documentado."""
    if (len(scores) != 2 or any(isinstance(v, bool) or not isinstance(v, (int, float))
                              or not math.isfinite(v) or not 0 <= v <= 1 for v in scores)
            or not math.isclose(sum(scores), 1, abs_tol=1e-5)):
        raise ValueError('Salida del clasificador no válida.')
    if abs(scores[1] - scores[0]) < .2:
        return {'class_index': None, 'label': 'No concluyente'}
    index = int(scores[1] > scores[0])
    return {'class_index': index, 'label': CLASS_LABELS[index]}


def classify_window(model_path, sequence, predictor, *, review=None):
    """Abstenerse antes de inferir si el contrato o la evidencia no permiten juzgar."""
    status = model_status(model_path)
    result = dict(status, classification=None, competition_valid=None)
    if not status['ready']:
        return result
    import numpy as np
    points = np.asarray(sequence, dtype=float)
    if points.shape != (30, 51) or not np.isfinite(points).all():
        return dict(result, status='No evaluable', reason='Ventana temporal incompleta o inválida.')
    posture = points.reshape(30, 17, 3)
    if (np.abs(posture[:, :, :2]) > 1).any() or ((posture[:, :, 2] < 0) | (posture[:, :, 2] > 1)).any():
        return dict(result, status='No evaluable', reason='Características fuera del contrato normalizado.')
    if (posture[:, [11, 12, 13, 14], 2] < .5).any():
        return dict(result, status='No evaluable', reason='Cadera o rodilla ocluida o con seguimiento insuficiente.')
    if (review is None or review.get('target_confirmed') is not True or review.get('bottom_visible') is not True
            or review.get('side_view') is not True):
        return dict(result, status='No evaluable', reason='Confirme atleta, plano lateral y visibilidad del fondo.')
    classification = interpret_scores([float(v) for v in predictor(points[None, ...])[0]])
    # Ni siquiera una red validada para profundidad evalúa todos los criterios IPF.
    return dict(result, status='Revisión humana necesaria', classification=classification,
                reason='Salida experimental de profundidad; no confirma la validez completa del levantamiento.')
