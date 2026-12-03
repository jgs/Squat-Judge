"""Señales de postura para press banca y peso muerto frente a la referencia del reglamento IPF.

Son estimaciones experimentales con centros articulares de MediaPipe en un plano lateral. No certifican un
levantamiento, no oyen las órdenes del juez y se abstienen cuando la postura no se sigue con calidad suficiente.
Los cortes son reglas propias del prototipo, no cifras del reglamento.
"""
import argparse
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

SHOULDER, HIP, KNEE, ANKLE = (11, 12), (23, 24), (25, 26), (27, 28)
LOCKED, UNLOCKED = 165., 155.          # grados en rodilla y cadera para el bloqueo del peso muerto
HIP_STAYS, HIP_LIFTS = .08, .18        # elevación de la cadera en longitudes de tronco, press banca
MIN_TORSO = 60                         # píxeles de tronco por debajo de los cuales el ruido tapa la señal
SCOPE = ('Estimación experimental con centros articulares en un plano lateral. No certifica el levantamiento ni '
         'sustituye a un juez; las órdenes del juez no se oyen.')


def _abstain(reason, code):
    return dict(status='No evaluable', reason=reason, reason_code=code, competition_valid=None, experimental=True)


def _side(raw, size):
    """Coordenadas en píxeles del lado mejor visto y máscara de fotogramas fiables."""
    points = raw.reshape(len(raw), 33, 4)
    visibility = [float(np.mean(points[:, [SHOULDER[s], HIP[s], KNEE[s], ANKLE[s]], 3])) for s in (0, 1)]
    side = int(visibility[1] > visibility[0])
    joints = [SHOULDER[side], HIP[side], KNEE[side], ANKLE[side]]
    xy = points[:, joints, :2] * np.asarray(size, float)
    return xy, points[:, joints, 3]


def _angle(a, b, c):
    u, v = a-b, c-b
    cosine = (u*v).sum(-1) / np.maximum(np.hypot(*u.T)*np.hypot(*v.T), 1e-9)
    return np.degrees(np.arccos(np.clip(cosine, -1, 1)))


def _smooth(values, width=5):
    pad = width//2
    padded = np.pad(values, pad, mode='edge')
    out = np.full(len(values), np.nan)
    for i in range(len(values)):
        window = padded[i:i+width]
        if np.isfinite(window).sum() > width//2:
            out[i] = np.nanmedian(window)
    return out


def deadlift_lockout(raw, times, size):
    """Bloqueo del peso muerto: rodillas y cadera extendidas y mantenidas en el punto más alto."""
    xy, seen = _side(raw, size)
    good = (seen >= .5).all(1)
    if len(raw) < 10 or good.mean() < .7:
        return _abstain('No se siguen con claridad hombro, cadera, rodilla y tobillo del mismo perfil. Graba de lado, con el cuerpo entero.', 'unstable_tracking')
    shoulder, hip, knee, ankle = (xy[:, i] for i in range(4))
    torso = float(np.median(np.hypot(*(shoulder-hip)[good].T)))
    hip_y = _smooth(np.where(good, hip[:, 1], np.nan))
    if not np.isfinite(hip_y).any() or torso < 1:
        return _abstain('No se sigue la cadera durante el levantamiento.', 'unstable_tracking')
    # Solo cuenta lo que ocurre después de agacharse a por la barra: estar de pie antes no es un bloqueo.
    bent = np.flatnonzero(hip_y >= np.nanmin(hip_y) + .15*torso)
    after = np.arange(len(raw)) > (bent[0] if len(bent) else len(raw))
    if not len(bent) or not np.isfinite(hip_y[after]).any() or (hip_y[bent[0]]-np.nanmin(hip_y[after])) / torso < .15:
        return _abstain('No se aprecia una subida completa desde el suelo. Delimita la repetición desde antes del despegue hasta después del bloqueo.', 'incomplete_motion')
    knee_angle, hip_angle = (_smooth(np.where(good, a, np.nan)) for a in (_angle(hip, knee, ankle), _angle(shoulder, hip, knee)))
    top = np.nanmin(hip_y[after])
    high = good & after & np.isfinite(knee_angle) & np.isfinite(hip_angle) & (hip_y <= top + .04*torso)
    if not high.any():
        return _abstain('No se sigue la postura en el punto más alto del levantamiento.', 'unstable_tracking')
    index = np.flatnonzero(high)
    # Mejor postura mantenida en lo alto: se toma el percentil 80 para no depender de un solo fotograma.
    knee_top, hip_top = (float(np.percentile(a[high], 80)) for a in (knee_angle, hip_angle))
    locked = high & (knee_angle >= LOCKED) & (hip_angle >= LOCKED)
    held = 0.
    run_start = None
    for i in range(len(raw)+1):
        if i < len(raw) and locked[i]:
            run_start = i if run_start is None else run_start
        elif run_start is not None:
            held, run_start = max(held, float(times[i-1]-times[run_start])), None
    lowest = min(knee_top, hip_top)
    reading = 'locked' if lowest >= LOCKED else 'not_locked' if lowest < UNLOCKED else 'uncertain'
    label = {'locked': 'Bloqueo observado', 'not_locked': 'Bloqueo incompleto', 'uncertain': 'No concluyente'}[reading]
    part = 'las rodillas' if knee_top < hip_top else 'la cadera'
    detail = {'locked': f'En lo alto, rodilla y cadera quedan extendidas ({knee_top:.0f}° y {hip_top:.0f}°).',
              'not_locked': f'En lo alto, {part} no llegan a extenderse ({knee_top:.0f}° en rodilla y {hip_top:.0f}° en cadera).',
              'uncertain': f'La extensión de {part} queda cerca del corte ({knee_top:.0f}° en rodilla y {hip_top:.0f}° en cadera). Revisa el vídeo en el punto más alto.'}[reading]
    return dict(status='Evaluado', exercise='Peso muerto', reading=reading, label=label, detail=detail,
                knee_angle=round(knee_top, 1), hip_angle=round(hip_top, 1), held_seconds=round(held, 2),
                top_time=float(times[index[len(index)//2]]), thresholds=dict(locked=LOCKED, not_locked=UNLOCKED),
                rule='Reglamento IPF: al terminar, rodillas bloqueadas, cuerpo erguido y hombros atrás, sin bajar la barra antes de la orden.',
                competition_valid=None, experimental=True, scope=SCOPE)


def bench_hips(raw, times, size):
    """Press banca: cuánto se eleva la cadera respecto al hombro durante la repetición."""
    xy, seen = _side(raw, size)
    good = (seen[:, :3] >= .5).all(1)
    if len(raw) < 10 or good.mean() < .8:
        return _abstain('No se siguen con claridad el hombro, la cadera y la rodilla del mismo perfil. Graba de lado, a la altura del banco, sin nadie delante.', 'unstable_tracking')
    shoulder, hip = xy[:, 0], xy[:, 1]
    lengths = np.hypot(*(shoulder-hip)[good].T)
    torso = float(np.median(lengths))
    if torso < MIN_TORSO:
        return _abstain('La persona se ve demasiado pequeña para apreciar si la cadera se despega. Acerca la cámara o usa más resolución.', 'too_small')
    if float(np.std(lengths))/torso > .15:
        return _abstain('El seguimiento del tronco cambia demasiado entre fotogramas para valorar la cadera.', 'unstable_tracking')
    # Altura de la cadera sobre el hombro: cancela el movimiento de cámara. Positivo = la cadera sube.
    height = _smooth(np.where(good, shoulder[:, 1]-hip[:, 1], np.nan)) / torso
    valid = np.flatnonzero(np.isfinite(height))
    if len(valid) < 10:
        return _abstain('La postura se pierde demasiadas veces para valorar la cadera.', 'unstable_tracking')
    # Referencia: la postura apoyada que domina el clip. Elevación: nivel sostenido, no un fotograma suelto.
    rise = height - float(np.percentile(height[valid], 20))
    lift = float(np.percentile(rise[valid], 95))
    peak = int(valid[np.argmin(np.abs(rise[valid]-lift))])
    reading = 'hips_lift' if lift >= HIP_LIFTS else 'hips_stay' if lift <= HIP_STAYS else 'uncertain'
    label = {'hips_lift': 'La cadera se eleva', 'hips_stay': 'Sin elevación apreciable de la cadera', 'uncertain': 'No concluyente'}[reading]
    percent = round(lift*100)
    detail = {'hips_lift': f'La cadera sube alrededor de un {percent} % de la longitud del tronco respecto a su postura apoyada en el clip. Revisa si los glúteos se separan del banco.',
              'hips_stay': f'La cadera no cambia de altura durante el clip (variación de un {max(percent, 0)} % de la longitud del tronco). Si ya estaba despegada desde el principio, esta medida no lo detecta.',
              'uncertain': f'La cadera sube alrededor de un {percent} % de la longitud del tronco, cerca del corte. Revisa el vídeo en ese instante.'}[reading]
    return dict(status='Evaluado', exercise='Press banca', reading=reading, label=label, detail=detail,
                hip_rise=round(lift, 3), peak_time=float(times[peak]), thresholds=dict(stays=HIP_STAYS, lifts=HIP_LIFTS),
                rule='Reglamento IPF: cabeza, hombros y glúteos en contacto con el banco y pies apoyados durante todo el levantamiento.',
                competition_valid=None, experimental=True, scope=SCOPE)


def evaluate(raw, times, size, exercise, upright, frontal):
    if not isinstance(size, (list, tuple)) or len(size) != 2 or raw.ndim != 2 or raw.shape[1] != 132 or len(raw) != len(times):
        return _abstain('No hay postura suficiente para valorar este clip.', 'unstable_tracking')
    if int((raw.reshape(len(raw), 33, 4)[:, :, 3].max(1) > 0).sum()) < 5:
        return _abstain('No se detecta a la persona en el vídeo. Revisa el encuadre y la iluminación.', 'unstable_tracking')
    if exercise == 'Peso muerto':
        if not upright:
            return _abstain('La persona no llega a estar de pie en este tramo, así que no parece un peso muerto.', 'not_upright')
        if frontal:
            return _abstain('El vídeo parece grabado de frente o en oblicuo. El bloqueo se valora de lado, con cadera, rodilla y tobillo del mismo perfil visibles.', 'frontal_view')
        return deadlift_lockout(raw, times, size)
    if exercise == 'Press banca':
        if upright:
            return _abstain('La persona aparece de pie, así que no parece un press banca. Delimita solo la repetición tumbada en el banco.', 'not_lying')
        return bench_hips(raw, times, size)
    return _abstain('Ejercicio no reconocido.', 'unknown_exercise')


def main():
    from evaluate_depth_video import frontal_view, not_upright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video')
    parser.add_argument('--exercise', choices=['Press banca', 'Peso muerto'], required=True)
    parser.add_argument('--start', type=float, required=True)
    parser.add_argument('--end', type=float, required=True)
    parser.add_argument('--pose-python')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    if not math.isfinite(args.start) or not math.isfinite(args.end) or not 0 <= args.start < args.end:
        result = _abstain('Seleccione una repetición completa con tiempos de inicio y final en segundos.', 'bad_interval')
    else:
        with tempfile.TemporaryDirectory(prefix='lift-pose-') as temporary:
            extracted = Path(temporary) / 'pose.npz'
            completed = subprocess.run([args.pose_python or sys.executable, str(Path(__file__).with_name('extract_depth_pose.py')),
                                        args.video, str(extracted), '--start', str(args.start), '--end', str(args.end)],
                                       capture_output=True, timeout=300)
            if completed.returncode:
                result = _abstain('No se pudo extraer la postura. Compruebe el entorno aislado de MediaPipe.', 'pose_failed')
            else:
                with np.load(extracted, allow_pickle=False) as archive:
                    raw, times = archive['raw'].copy(), archive['timestamps'].copy()
                    size = json.loads(str(archive['metadata'])).get('upright_size')
                result = evaluate(raw, times, size, args.exercise, not not_upright(raw, size), frontal_view(raw, size))
    Path(args.output).write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
