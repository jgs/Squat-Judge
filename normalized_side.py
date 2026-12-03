"""Representación v4: lado visible centrado y escala de torso robusta por clip."""
from copy import deepcopy

import numpy as np

from visible_side import SIDE_CONTRACT, prepare_visible_side

NORMALIZED_SIDE_CONTRACT = deepcopy(SIDE_CONTRACT)
NORMALIZED_SIDE_CONTRACT.update(
    version=4,
    scale_normalization='median_shoulder_hip_norm_of_resampled_sequence',
    minimum_torso_norm=.02,
)


def normalize_visible_sequence(sequence):
    """Invariante a escala uniforme; no corrige perspectiva ni relación de aspecto."""
    values = np.asarray(sequence, dtype=np.float32)
    if values.shape != (30, 6) or not np.isfinite(values).all():
        raise ValueError('Secuencia de lado visible incompatible con la normalización.')
    xy = values.reshape(30, 3, 2)
    if not np.allclose(xy[:, 1], 0, atol=1e-6):
        raise ValueError('La secuencia debe estar centrada en la cadera visible.')
    scale = float(np.median(np.linalg.norm(xy[:, 0], axis=1)))
    if not np.isfinite(scale) or scale < NORMALIZED_SIDE_CONTRACT['minimum_torso_norm']:
        raise ValueError('Torso demasiado pequeño o degenerado para normalizar con fiabilidad.')
    return values / scale, scale


def prepare_normalized_side(raw, timestamps=None):
    sequence, quality = prepare_visible_side(raw, timestamps)
    normalized, scale = normalize_visible_sequence(sequence)
    return normalized, dict(quality, torso_scale=scale, scale_normalized=True)
