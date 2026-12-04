"""Adaptador local del clasificador experimental; nunca certifica un intento."""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from video_analysis import VideoFrames

ROOT = Path(__file__).resolve().parent


OPTIONAL_MISSING = ('Esta lectura es opcional y no parece instalada en este equipo. Para activarla, cierre la aplicación y ejecute '
                    '«python iniciar.py --profundidad» (descarga varios GB). El resto de la aplicación funciona sin ella.')


def optional_installed():
    """Indica si hay rastro del entorno opcional de profundidad y postura (carpetas del instalador o variables)."""
    return bool(os.environ.get('SQUAT_DEPTH_PYTHON') or os.environ.get('SQUAT_POSE_PYTHON')
                or (ROOT / '.venv-training').is_dir() or any((ROOT / 'data/runtime').glob('mediapipe*')))


def depth_python():
    configured = os.environ.get('SQUAT_DEPTH_PYTHON')
    if configured:
        if not Path(configured).is_file():
            raise ValueError('No se encuentra el entorno configurado del clasificador.')
        return [configured]
    local = ROOT / '.venv-training' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if local.is_file():
        return [str(local)]
    launcher = shutil.which('py') if os.name == 'nt' else None
    return [launcher, '-3.12'] if launcher else [sys.executable]


def depth_model():
    configured = os.environ.get('SQUAT_DEPTH_MODEL')
    if not configured:
        return ROOT / 'data/models/depth-mediapipe-v4-normalized-20261023/classifier.npz'
    candidate = Path(configured)
    candidate = (ROOT / candidate).resolve() if not candidate.is_absolute() else candidate.resolve()
    if not candidate.is_relative_to((ROOT / 'data/models').resolve()) or candidate.suffix != '.npz':
        raise ValueError('Seleccione un artefacto NPZ local dentro de data/models.')
    return candidate


def evaluate_clip(content, start, end, confirmed, compare_candidate=False, decision_mode='sequence'):
    if decision_mode not in ('sequence', 'bottom'):
        raise ValueError('Seleccione valoración por recorrido o por punto más bajo.')
    if not confirmed:
        raise ValueError('Revise que hay una sola repetición completa, un atleta y un plano lateral con cadera y rodilla visibles.')
    if not math.isfinite(start) or start < 0 or (end is not None and (not math.isfinite(end) or end <= start)):
        raise ValueError('Inicio y final deben delimitar una repetición completa en segundos.')
    model = depth_model()
    if not model.is_file():
        return dict(status='No evaluable', reason='Falta el modelo experimental local. No se descargará automáticamente.', competition_valid=None, experimental=True)
    reader = VideoFrames(content)
    try:
        duration = reader.times[-1]
    finally:
        reader.close()
    stop = duration if end is None else end
    if not start < stop or stop > duration + .1 or stop - start > 60 or duration > 120:
        raise ValueError('Seleccione una repetición de hasta 60 segundos, dentro de un clip de hasta dos minutos.')
    temporary_root = ROOT / 'data/runtime/depth-jobs'
    temporary_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='gemelo-depth-', dir=temporary_root) as directory:
        video = Path(directory) / 'repeticion.mp4'
        output = Path(directory) / 'resultado.json'
        video.write_bytes(content)
        command = [*depth_python(), str(ROOT / 'evaluate_depth_video.py'), str(video), '--model', str(model),
                   '--start', str(start), '--end', str(stop), '--target-confirmed', '--side-view', '--bottom-visible', '--output', str(output)]
        pose_python = os.environ.get('SQUAT_POSE_PYTHON')
        if pose_python:
            command += ['--pose-python', pose_python]
        if compare_candidate:
            command += ['--compare-candidate']
        if decision_mode == 'bottom':
            command += ['--decision-mode', 'bottom']
        try:
            environment = dict(os.environ, TMP=directory, TEMP=directory, TMPDIR=directory)
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=360, env=environment)
            if completed.returncode or not output.is_file():
                raise ValueError('El entorno de clasificación no pudo procesar el vídeo. Revise la instalación aislada de TensorFlow y MediaPipe.')
            result = json.loads(output.read_text(encoding='utf-8'))
        except subprocess.TimeoutExpired as error:
            raise ValueError('El análisis superó el tiempo disponible. Pruebe un clip más corto.') from error
        if not isinstance(result, dict) or result.get('competition_valid') is not None:
            raise ValueError('Respuesta incompatible del clasificador experimental.')
        # Errores internos del ejecutable pueden contener rutas; nunca se exponen.
        if 'model_sha256' not in result:
            if result.get('reason_code') == 'unstable_tracking':
                return dict(status='No evaluable', reason='El seguimiento de las articulaciones no es estable. Revisa el encuadre y la visibilidad de hombro, cadera y rodilla.',
                            reason_code='unstable_tracking', competition_valid=None, experimental=True)
            if result.get('reason_code') == 'not_upright':
                return dict(status='No evaluable', reason='La persona no llega a estar de pie en este tramo, así que no parece una sentadilla. Este evaluador solo valora la profundidad de sentadillas grabadas de lado.',
                            reason_code='not_upright', competition_valid=None, experimental=True)
            if result.get('reason_code') == 'frontal_view':
                return dict(status='No evaluable', reason='El vídeo parece grabado de frente, de espaldas o en oblicuo. La profundidad solo se valora de lado, con la cadera y la rodilla del mismo perfil visibles. Graba desde el lateral, a la altura de la cadera.',
                            reason_code='frontal_view', competition_valid=None, experimental=True)
            if result.get('reason_code') == 'incomplete_motion':
                return dict(status='No evaluable', reason='No se aprecia una bajada y una recuperación completas. Delimita una repetición de pie a pie y revisa el seguimiento.',
                            reason_code='incomplete_motion', competition_valid=None, experimental=True)
            if not optional_installed():
                return dict(status='No evaluable', reason=OPTIONAL_MISSING, reason_code='optional_missing', competition_valid=None, experimental=True)
            return dict(status='No evaluable', reason='No hay seguimiento o entorno suficientes para clasificar. Revise el plano lateral y la visibilidad de cadera y rodilla.', competition_valid=None, experimental=True)
        result.update(competition_valid=None, experimental=True, interval=dict(start=start, end=stop),
                      retained_video=False)
        return result


def voice_python():
    configured = os.environ.get('SQUAT_VOICE_PYTHON')
    if configured:
        return configured if Path(configured).is_file() else None
    local = ROOT / '.venv-voice' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    return str(local) if local.is_file() else None


def judge_commands(video, directory, start, stop, exercise, events):
    """Órdenes del juez oídas en el audio. Opcional: si falta el entorno de voz o falla, se informa sin afectar a la postura."""
    from judge_commands import timing_checks
    python = voice_python()
    if not python:
        return dict(available=False, heard=[], checks=[], reason='El modelo de voz local no está instalado. Consulte docs/USO.md para activarlo.')
    output = Path(directory) / 'ordenes.json'
    try:
        completed = subprocess.run([python, str(ROOT / 'judge_commands.py'), str(video), '--exercise', exercise, '--start', str(start),
                                    '--end', str(stop), '--output', str(output)], cwd=ROOT, capture_output=True, timeout=240)
        result = json.loads(output.read_text(encoding='utf-8')) if not completed.returncode and output.is_file() else None
    except (subprocess.TimeoutExpired, ValueError, OSError):
        result = None
    if not isinstance(result, dict) or not isinstance(result.get('heard'), list):
        return dict(available=False, heard=[], checks=[], reason='No se pudo analizar el audio de este vídeo.')
    heard = [item for item in result['heard'] if isinstance(item, dict) and isinstance(item.get('command'), str) and isinstance(item.get('time'), (int, float))]
    available = result.get('available') is True
    return dict(available=available, heard=heard, checks=timing_checks(heard, events, exercise) if available else [],
                reason=None if available else str(result.get('reason') or 'No se pudo analizar el audio de este vídeo.'),
                scope='Reconocimiento de voz local (Whisper small). Solo cuenta órdenes en inglés dichas de forma aislada; con ruido de sala puede no oírlas.')


def evaluate_lift(content, start, end, confirmed, exercise):
    """Señales de postura de press banca o peso muerto frente a la referencia IPF; nunca certifica."""
    if exercise not in ('Press banca', 'Peso muerto'):
        raise ValueError('Seleccione press banca o peso muerto.')
    if not confirmed:
        raise ValueError('Revise que hay una sola repetición completa, un atleta y un plano lateral.')
    if not math.isfinite(start) or start < 0 or (end is not None and (not math.isfinite(end) or end <= start)):
        raise ValueError('Inicio y final deben delimitar una repetición completa en segundos.')
    reader = VideoFrames(content)
    try:
        duration = reader.times[-1]
    finally:
        reader.close()
    stop = duration if end is None else end
    if not start < stop or stop > duration + .1 or stop - start > 60 or duration > 120:
        raise ValueError('Seleccione una repetición de hasta 60 segundos, dentro de un clip de hasta dos minutos.')
    temporary_root = ROOT / 'data/runtime/depth-jobs'
    temporary_root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='gemelo-lift-', dir=temporary_root) as directory:
        video = Path(directory) / 'repeticion.mp4'
        output = Path(directory) / 'resultado.json'
        video.write_bytes(content)
        command = [*depth_python(), str(ROOT / 'lift_rules.py'), str(video), '--exercise', exercise,
                   '--start', str(start), '--end', str(stop), '--output', str(output)]
        pose_python = os.environ.get('SQUAT_POSE_PYTHON')
        if pose_python:
            command += ['--pose-python', pose_python]
        try:
            environment = dict(os.environ, TMP=directory, TEMP=directory, TMPDIR=directory)
            completed = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=360, env=environment)
            if completed.returncode or not output.is_file():
                raise ValueError(OPTIONAL_MISSING if not optional_installed() else
                                 'El análisis de postura no pudo procesar el vídeo. Repita «python iniciar.py --profundidad» para revisar su instalación.')
            result = json.loads(output.read_text(encoding='utf-8'))
        except subprocess.TimeoutExpired as error:
            raise ValueError('El análisis superó el tiempo disponible. Pruebe un clip más corto.') from error
        if not isinstance(result, dict) or result.get('competition_valid') is not None or result.get('status') not in ('Evaluado', 'No evaluable'):
            raise ValueError('Respuesta incompatible del análisis de postura.')
        if result.get('reason_code') == 'pose_failed' and not optional_installed():
            result.update(reason=OPTIONAL_MISSING, reason_code='optional_missing')
        events = result.get('events') if isinstance(result.get('events'), dict) else {}
        commands = judge_commands(video, directory, start, stop, exercise, events)
    result.update(competition_valid=None, experimental=True, exercise=exercise, interval=dict(start=start, end=stop), retained_video=False,
                  commands=commands)
    return result
