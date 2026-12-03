"""Locate the observed bottom; joint-centre geometry is not IPF surface geometry."""
import numpy as np


def locate_bottom(raw, timestamps, image_size, visible_side):
    points = np.asarray(raw, dtype=float)
    times = np.asarray(timestamps, dtype=float)
    if (points.ndim != 2 or points.shape[1] != 132 or len(points) < 5
            or not np.isfinite(points).all()):
        raise ValueError('Faltan fotogramas coherentes para localizar el punto más bajo.')
    if (times.shape != (len(points),) or not np.isfinite(times).all() or (np.diff(times) <= 0).any()):
        raise ValueError('Faltan tiempos coherentes para localizar el punto más bajo.')
    if (not isinstance(image_size, (list, tuple)) or len(image_size) != 2
            or any(isinstance(v, bool) or not isinstance(v, (int, float)) or not np.isfinite(v) or v <= 0 for v in image_size)):
        raise ValueError('Faltan dimensiones reales para localizar el punto más bajo.')
    if visible_side not in ('left', 'right'):
        raise ValueError('Seleccione un lado visible para localizar el punto más bajo.')
    ids = [11, 23, 25] if visible_side == 'left' else [12, 24, 26]
    selected = points.reshape(-1, 33, 4)[:, ids]
    valid = (selected[:, :, 3] >= .5).all(axis=1) & ((selected[:, :, :2] >= 0) & (selected[:, :, :2] <= 1)).all(axis=(1, 2))
    xy = selected[:, :, :2] * np.asarray(image_size)
    # Use robust neighbouring observations to locate the event, never duplicated frames.
    candidates = []
    for index in range(2, len(points)-2):
        window = slice(index-2, index+3)
        if valid[window].all() and (np.diff(times[window]) <= .1+1e-9).all():
            candidates.append((float(np.median(xy[window, 1, 1])), index))
    if not candidates:
        raise ValueError('No hay cinco fotogramas consecutivos fiables para localizar el fondo.')
    maximum = max(value for value, _ in candidates)
    peak_candidates = [index for value, index in candidates if maximum-value <= 1e-6]
    index = peak_candidates[len(peak_candidates)//2]
    # A missing run might conceal a deeper bottom: retain that uncertainty.
    missing = np.flatnonzero(~valid)
    interior_missing = missing[(times[missing] > times[0]+.15) & (times[missing] < times[-1]-.15)]
    window = slice(index-2, index+3)
    hip, knee = np.median(xy[window, 1], axis=0), np.median(xy[window, 2], axis=0)
    length = float(np.median(np.linalg.norm(xy[window, 1]-xy[window, 2], axis=1)))
    if length < 1e-6:
        raise ValueError('La cadera y la rodilla estimadas no permiten medir el fondo.')
    gap = float((hip[1]-knee[1])/length)
    return dict(timestamp_seconds=float(times[index]), extracted_pose_index=index,
                support_frames=5, support_start_seconds=float(times[index-2]), support_end_seconds=float(times[index+2]),
                visible_side=visible_side, selection='maximum_median_observed_hip_y_in_upright_pixels',
                joint_center_gap_thigh_ratio=gap,
                observed_joint_relation='hip_below_knee' if gap > .1 else 'hip_above_knee' if gap < -.1 else 'near_level',
                interior_tracking_missing_frames=int(len(interior_missing)),
                fully_observed_interior=not len(interior_missing),
                competition_valid=None,
                scope='Observed bottom and estimated joint centres only; does not measure IPF anatomical surfaces or classify depth.')


def bottom_features(raw, image_size, bottom):
    ids = [11, 23, 25] if bottom['visible_side'] == 'left' else [12, 24, 26]
    index = bottom['extracted_pose_index']
    points = np.asarray(raw, dtype=float).reshape(-1, 33, 4)
    # A short robust observation around the event, not a repeated synthetic sequence.
    xy = np.median(points[index-2:index+3, ids, :2] * np.asarray(image_size), axis=0)
    xy -= xy[[1]]
    scale = float(np.linalg.norm(xy[0]))
    if scale < 1e-6:
        raise ValueError('El torso estimado en el fondo es degenerado.')
    return (xy/scale).reshape(6)


def predict_bottom(raw, image_size, bottom, model_path):
    import hashlib
    import json
    from pathlib import Path
    path = Path(model_path)
    contract = json.loads(path.with_suffix('.contract.json').read_text(encoding='utf-8'))
    if (contract.get('architecture') != 'logistic_bottom_v1'
            or contract.get('features') != 'median_5_frames_at_observed_hip_bottom_pixel_torso_normalized_6'
            or contract.get('model_sha256') != hashlib.sha256(path.read_bytes()).hexdigest()
            or contract.get('threshold') != .6 or contract.get('lower_threshold') != .4):
        raise ValueError('El modelo del punto más bajo no tiene un contrato compatible.')
    with np.load(path, allow_pickle=False) as archive:
        mean, scale, coefficients, intercept = archive['mean'], archive['scale'], archive['coefficients'], archive['intercept']
    if (any(x.shape != (6,) or not np.isfinite(x).all() for x in (mean, scale, coefficients))
            or intercept.shape != () or not np.isfinite(intercept) or (scale <= 0).any()):
        raise ValueError('Los pesos del modelo del fondo no son válidos.')
    features = bottom_features(raw, image_size, bottom)
    logit = float(((features-mean)/scale) @ coefficients + intercept)
    score = float(1/(1+np.exp(-np.clip(logit, -40, 40))))
    return score, contract
