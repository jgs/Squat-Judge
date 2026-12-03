"""Reject sustained collapse of projected limbs; never judge anatomical depth."""
import numpy as np


TRACKING_GEOMETRY_POLICY = {
    'version': 1,
    'reference_quantile': .9,
    'minimum_projected_length_ratio': .35,
    'minimum_contiguous_seconds': .08,
    'maximum_adjacent_gap_seconds': .1,
}


def tracking_geometry_quality(raw, timestamps, image_size, visible_side, *, bottom_index=None):
    points = np.asarray(raw, dtype=float)
    times = np.asarray(timestamps, dtype=float)
    if (points.ndim != 2 or points.shape[1] != 132 or len(points) < 30
            or not np.isfinite(points).all()):
        raise ValueError('Falta una trayectoria de postura coherente para comprobar el seguimiento.')
    if (times.shape != (len(points),) or not np.isfinite(times).all()
            or (np.diff(times) <= 0).any()):
        raise ValueError('Faltan tiempos coherentes para comprobar el seguimiento.')
    if (not isinstance(image_size, (list, tuple)) or len(image_size) != 2
            or any(isinstance(v, bool) or not isinstance(v, (int, float))
                   or not np.isfinite(v) or v <= 0 for v in image_size)):
        raise ValueError('Faltan dimensiones reales de imagen para comprobar el seguimiento.')
    if visible_side not in ('left', 'right'):
        raise ValueError('No hay un lado visible confirmado para comprobar el seguimiento.')
    if bottom_index is not None and not 2 <= bottom_index < len(points)-2:
        raise ValueError('Faltan cinco fotogramas para comprobar el seguimiento del fondo.')
    ids = [11, 23, 25] if visible_side == 'left' else [12, 24, 26]
    selected = points.reshape(-1, 33, 4)[:, ids]
    in_frame = ((selected[:, :, :2] >= 0) & (selected[:, :, :2] <= 1)).all(axis=(1, 2))
    good = (selected[:, :, 3] >= .5).all(axis=1) & in_frame
    if good.sum() < 30:
        raise ValueError('No hay suficientes puntos fiables para comprobar el seguimiento.')
    xy = selected[:, :, :2] * np.asarray(image_size)
    limbs = {}
    for name, (first, second) in {'torso': (0, 1), 'thigh': (1, 2)}.items():
        length = np.linalg.norm(xy[:, first] - xy[:, second], axis=1)
        reference = float(np.quantile(length[good], TRACKING_GEOMETRY_POLICY['reference_quantile']))
        if reference < 1e-6:
            raise ValueError('Las posiciones de las articulaciones son degeneradas; revisa el seguimiento.')
        ratios = length / reference
        suspicious = good & (ratios < TRACKING_GEOMETRY_POLICY['minimum_projected_length_ratio'])
        if bottom_index is not None:
            support = suspicious[bottom_index-2:bottom_index+3]
            if (support[:-1] & support[1:]).any():
                raise ValueError('El seguimiento de las articulaciones es poco fiable en el fondo. '
                                 'Revisa el encuadre y la visibilidad de hombro, cadera y rodilla.')
        start, previous, longest = None, None, 0.
        for index, flagged in enumerate(suspicious):
            if flagged:
                if (start is None or times[index] - times[previous]
                        > TRACKING_GEOMETRY_POLICY['maximum_adjacent_gap_seconds'] + 1e-9):
                    start = index
                previous = index
                longest = max(longest, float(times[index] - times[start]))
            else:
                start, previous = None, None
        limbs[name] = dict(minimum_ratio=float(ratios[good].min()),
                           suspicious_frames=int(suspicious.sum()), longest_contiguous_seconds=longest)
    if any(limb['longest_contiguous_seconds'] + 1e-9 >= TRACKING_GEOMETRY_POLICY['minimum_contiguous_seconds']
           for limb in limbs.values()):
        raise ValueError('Las posiciones de las articulaciones cambian de forma poco fiable durante la repetición. '
                         'Revisa el encuadre y el seguimiento de hombro, cadera y rodilla.')
    return dict(tracking_geometry_checked=True, tracking_geometry_policy_version=1,
                tracking_limb_diagnostics=limbs,
                tracking_geometry_scope='Control de seguimiento proyectado; no mide profundidad anatómica')
