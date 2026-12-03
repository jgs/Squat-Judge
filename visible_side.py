"""Contrato experimental de profundidad del lado visible, sin reconstruir el oculto."""
import numpy as np

SIDE_CONTRACT = {
    'version': 3, 'detector': 'mediapipe_holistic',
    'landmarks': ['visible_shoulder', 'visible_hip', 'visible_knee'],
    'channels': ['x', 'y'], 'coordinates': 'image_normalized', 'centering': 'visible_hip_xy',
    'window': 30, 'sampling': 'whole_clip_uniform_relative_phase_linear',
    'side_selection': 'maximum_joint_quality_over_complete_clip_no_switching',
    'quality': {'min_visibility': .5, 'max_missing_fraction': .2, 'min_frames': 30,
                'max_internal_gap_fraction': .1},
}


def prepare_visible_side(raw, timestamps=None):
    points = np.asarray(raw, dtype=float)
    if points.ndim != 2 or points.shape[1] != 132 or len(points) < 30 or not np.isfinite(points).all():
        raise ValueError('Secuencia MediaPipe incompleta o no finita.')
    points = points.reshape(-1, 33, 4)
    if ((points[:, :, 3] < 0) | (points[:, :, 3] > 1)).any():
        raise ValueError('Visibilidad fuera de rango.')
    time = np.arange(len(points), dtype=float) if timestamps is None else np.asarray(timestamps, dtype=float)
    if time.shape != (len(points),) or not np.isfinite(time).all() or (np.diff(time) <= 0).any():
        raise ValueError('Marcas temporales incompletas o no crecientes.')
    candidates = []
    for name, ids in [('left', [11, 23, 25]), ('right', [12, 24, 26])]:
        selected = points[:, ids, :]
        in_frame = ((selected[:, :, :2] >= 0) & (selected[:, :, :2] <= 1)).all(axis=(1, 2))
        good = (selected[:, :, 3] >= .5).all(axis=1) & in_frame
        indices = np.flatnonzero(good)
        if (len(indices) < 30 or 1 - good.mean() > .2
                or np.diff(indices).max() > max(3, int(len(points) * .1))):
            continue
        candidates.append((int(good.sum()), float(np.median(selected[good, :, 3])), name, ids, good))
    if not candidates:
        raise ValueError('Ningún lado mantiene hombro, cadera y rodilla visibles con seguimiento suficiente.')
    _, _, name, ids, good = max(candidates, key=lambda row: row[:2])
    xy = points[good][:, ids, :2].copy()
    xy -= xy[:, [1], :]
    # Sin cambios de lado durante el movimiento; no se interpolan puntos del lado oculto.
    phase = np.linspace(time[good][0], time[good][-1], 30)
    flat = xy.reshape(-1, 6)
    sequence = np.stack([np.interp(phase, time[good], flat[:, i]) for i in range(6)], axis=1).astype(np.float32)
    return sequence, {'frames': len(points), 'usable_frames': int(good.sum()),
                      'missing_fraction': float(1 - good.mean()), 'visible_side': name,
                      'time_source': 'frame_index' if timestamps is None else 'video_timestamps'}
