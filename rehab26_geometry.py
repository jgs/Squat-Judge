"""Referencia interpretable: proyección vertical relativa del fémur visible."""
import numpy as np


def femur_projection(sequence):
    values = np.asarray(sequence, dtype=float)
    if values.shape != (30, 6) or not np.isfinite(values).all():
        raise ValueError('Secuencia incompatible con la referencia geométrica')
    knee = values.reshape(30, 3, 2)[:, 2]
    length = np.linalg.norm(knee, axis=1)
    if np.any(length < .05):
        raise ValueError('Fémur visible degenerado; revisar el seguimiento')
    return np.array([float(np.quantile(knee[:, 1]/length, .1))])
