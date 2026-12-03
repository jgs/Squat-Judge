"""Orientación explícita para que visor y detector usen los mismos ejes."""
import math

import numpy as np


def rotation_degrees(value):
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError('Metadatos de orientación no válidos.')
    angle = value % 360
    nearest = (round(angle / 90) * 90) % 360
    if min(abs(angle - nearest), 360 - abs(angle - nearest)) > .01:
        raise ValueError('Rotación del vídeo no compatible; revise su orientación.')
    return nearest


def configure_orientation(capture):
    import cv2
    angle = rotation_degrees(float(capture.get(cv2.CAP_PROP_ORIENTATION_META)))
    # No depender del valor por defecto: cambia entre versiones de OpenCV.
    capture.set(cv2.CAP_PROP_ORIENTATION_AUTO, 0)
    if capture.get(cv2.CAP_PROP_ORIENTATION_AUTO) != 0:
        raise ValueError('El decodificador no permite controlar la orientación; no se extraen puntos.')
    return angle


def upright_frame(frame, angle):
    angle = rotation_degrees(angle)
    if frame.ndim != 3 or not frame.shape[0] or not frame.shape[1]:
        raise ValueError('Fotograma no válido.')
    # Metadatos FFmpeg/OpenCV: ángulo de presentación en sentido horario.
    return np.ascontiguousarray(np.rot90(frame, k=-(angle // 90)))
