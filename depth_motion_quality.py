"""Control de intervalo observable; no determina profundidad ni validez arbitral."""
import numpy as np


def repetition_motion_quality(sequence):
    values = np.asarray(sequence, dtype=float)
    if values.shape != (30, 6) or not np.isfinite(values).all():
        raise ValueError('No hay una secuencia temporal coherente para revisar la repetición.')
    knee = values.reshape(30, 3, 2)[:, 2]
    length = np.linalg.norm(knee, axis=1)
    if np.any(length < 1e-6):
        raise ValueError('La trayectoria de cadera y rodilla es degenerada; revisa el seguimiento.')
    projection = knee[:, 1]/length
    smooth = np.median(np.lib.stride_tricks.sliding_window_view(projection, 3), axis=1)
    bottom = int(np.argmin(smooth)) + 1
    low = float(smooth[bottom-1])
    descent = float(np.median(projection[:3]) - low)
    recovery = float(np.median(projection[-3:]) - low)
    # Reglas de calidad de segmento, no umbrales de profundidad. La proyección
    # carece de unidades y es invariante a tamaño uniforme y espejo horizontal.
    if not 3 <= bottom <= 26 or descent < .15 or recovery < .15:
        raise ValueError('No se observa una bajada y una recuperación completas. Delimita una sola repetición de pie a pie y revisa el seguimiento.')
    return dict(temporal_motion_checked=True, bottom_phase_index=bottom,
                descent_projection_change=descent, recovery_projection_change=recovery,
                scope='Heurística de intervalo y seguimiento; no medición de profundidad')
