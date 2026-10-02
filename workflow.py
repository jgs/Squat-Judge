"""Transiciones entre análisis, registro y decisión sin duplicar mediciones."""
import copy
import math

from twin import analyse, now


def draft_key(mode, session_id):
    return f'series_draft_{mode}_{session_id}'


def prepare_analysis(state, mode, session_id, video_key, work, video_hash):
    if work.get('used_for_set'):
        raise ValueError('Este vídeo ya se ha registrado. Cargue el vídeo de la siguiente serie.')
    times = work['times']
    for point in work['points']:
        frame = point['frame']
        if not isinstance(frame, int) or not 0 <= frame < len(times) or not math.isclose(point['time'], times[frame], rel_tol=0, abs_tol=1e-6):
            raise ValueError('Las anotaciones no coinciden con las marcas temporales del vídeo.')
    result = analyse(work['points'], work['intervals'], work['calibration'], True)
    if any(not row['valid'] for row in result['rows']):
        raise ValueError('Corrija las repeticiones inválidas antes de registrar la medición completa.')
    evidence = dict(video_hash=video_hash, created=now(), timing='OpenCV POS_MSEC: marcas del decodificador',
                    calibration=copy.deepcopy(work['calibration']), points=copy.deepcopy(work['points']),
                    intervals=copy.deepcopy(work['intervals']), result=result, work_key=video_key)
    state[f'analysis_{mode}_{session_id}'] = evidence
    pending = state.setdefault(draft_key(mode, session_id), {})
    pending.update(reps=str(len(result['velocities'])), source='Análisis de vídeo revisado')
    state['navigation'] = 'Sesión actual'
    return evidence


def prepare_decision(state, mode, session_id, load, rest):
    pending = state.setdefault(draft_key(mode, session_id), {})
    pending.update(load=str(load).replace('.', ','), rest=str(rest))


def apply_draft(state, mode, session_id):
    pending = state.pop(draft_key(mode, session_id), {})
    for field, value in pending.items():
        state[f'set_{field}_{mode}_{session_id}'] = value
    return pending
