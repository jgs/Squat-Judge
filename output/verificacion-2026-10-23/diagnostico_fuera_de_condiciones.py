"""Prueba de estrés de la red, fuera del flujo de usuario; no emite juicios válidos."""
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from depth_network import load_network
from visible_side import prepare_visible_side

DATA = ROOT / 'data/video-review/external-2026-10-23'
OUT = Path(__file__).resolve().parent / 'externa'
MODEL = ROOT / 'data/models/depth-mediapipe-v3-visible-final/classifier.npz'
protocol_path = OUT / 'protocolo-estres.json'
protocol = json.loads(protocol_path.read_text(encoding='utf-8'))
fingerprint = hashlib.sha256(MODEL.read_bytes()).hexdigest()
if fingerprint != protocol['model_sha256']:
    raise ValueError('Modelo distinto al fijado')
network = load_network(MODEL, 16, 6)
for case in protocol['cases']:
    name = case['id']
    output = OUT / (name + '-estres.json')
    if output.exists():
        raise ValueError('No sobrescribir resultados: ' + name)
    video = DATA / case['file']
    extracted = OUT / (name + '-pose.npz')
    started = time.perf_counter()
    command = [sys.executable, str(ROOT / 'extract_depth_pose.py'), str(video), str(extracted),
               '--start', str(case['start']), '--end', str(case['end'])]
    worker = subprocess.run(command, capture_output=True, timeout=300, cwd=ROOT)
    (OUT / (name + '-extraccion.log')).write_bytes(worker.stdout + b'\n' + worker.stderr)
    result = dict(case=case, model_sha256=fingerprint, protocol_sha256=hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
                  video_sha256=hashlib.sha256(video.read_bytes()).hexdigest(), competition_valid=None,
                  scope='Diagnóstico fuera de condiciones; no resultado autorizado del flujo de usuario',
                  user_flow='No evaluable: plano lateral no confirmado; red no ejecutada en el flujo protegido')
    if worker.returncode:
        result['diagnostic_status'] = 'Error de extracción'
    else:
        with np.load(extracted, allow_pickle=False) as data:
            raw, times = data['raw'].copy(), data['timestamps'].copy()
            result['extraction'] = json.loads(str(data['metadata']))
        try:
            sequence, quality = prepare_visible_side(raw, times)
            scores = network(sequence[None, ...], training=False).numpy()[0]
            if scores.shape != (2,) or not np.isfinite(scores).all() or not np.isclose(scores.sum(), 1):
                raise ValueError('Salida de red inválida')
            score = float(scores[1])
            result.update(diagnostic_status='Inferencia diagnóstica', score_valid=score, quality=quality,
                          diagnostic_label='Clase local válida' if score >= protocol['threshold'] else (
                              'Clase local inválida' if score <= .4 else 'No concluyente'))
        except ValueError as error:
            result.update(diagnostic_status='Abstención por calidad', reason=str(error))
    result['elapsed_seconds'] = time.perf_counter()-started
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(name, result.get('diagnostic_label', result.get('reason', result['diagnostic_status'])), flush=True)
if hashlib.sha256(MODEL.read_bytes()).hexdigest() != fingerprint:
    raise ValueError('El modelo cambió durante la evaluación')
