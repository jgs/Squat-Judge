"""Prepara, ejecuta y verifica una demostración SII con datos sintéticos aislados."""
import argparse
import json
import os
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np

from twin import Store, demo

ROOT = Path(__file__).resolve().parent


def prepare_demo(destination):
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=False)
    history = destination / 'historial'
    Store(history / 'demo.json', 'demo').write(demo())
    clip = destination / 'movimiento-sintetico.mp4'
    writer = cv2.VideoWriter(str(clip), cv2.VideoWriter_fourcc(*'mp4v'), 20, (240, 200))
    if not writer.isOpened():
        raise RuntimeError('OpenCV no puede crear el vídeo MP4 de demostración en este equipo.')
    texture = np.random.default_rng(17).integers(0, 256, (21, 21, 3), dtype=np.uint8)
    try:
        for index in range(61):
            image = np.full((200, 240, 3), 30, np.uint8)
            y = 60+round(80*(index/30 if index <= 30 else (60-index)/30))
            image[y-10:y+11, 110:131] = texture
            writer.write(image)
    finally:
        writer.release()
    manifest = dict(synthetic=True, created=datetime.now().astimezone().isoformat(),
                    history=str(history), video=str(clip), seed=dict(frame=0, x=120, y=60),
                    interval=dict(start=0, bottom=30, end=60),
                    expected=dict(descent_seconds=1.5, ascent_seconds=1.5, total_seconds=3),
                    warning='Textura animada de prueba. No es un atleta ni una validación deportiva.')
    (destination / 'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    return manifest


@contextmanager
def isolated_history(path):
    previous = os.environ.get('GEMELO_DATA_DIR')
    os.environ['GEMELO_DATA_DIR'] = str(path)
    try:
        yield
    finally:
        if previous is None:
            os.environ.pop('GEMELO_DATA_DIR', None)
        else:
            os.environ['GEMELO_DATA_DIR'] = previous


def verify_demo(manifest):
    # httpx solo es necesario en --check; el arranque habitual usa requirements.txt.
    import warnings
    with warnings.catch_warnings():
        # Aviso de una biblioteca ajena sobre su propio cliente de pruebas; no afecta al recorrido.
        warnings.simplefilter('ignore')
        from fastapi.testclient import TestClient
    from server import create_app

    checks = []

    def require(condition, description):
        if not condition:
            raise RuntimeError(f'Comprobación fallida: {description}')
        checks.append(description)

    with isolated_history(manifest['history']), TestClient(create_app()) as client:
        base = '/api/demo'

        def state():
            response = client.get(base+'/state')
            require(response.status_code == 200, 'Estado de demostración disponible')
            return response.json()

        def write(route, body):
            revision = state()['revision']
            response = client.post(base+'/'+route, json=body, headers={'If-Match': revision})
            require(response.status_code == 200, f'Operación {route} completada')
            return response.json()

        initial = state()
        require(not client.get('/api/real/state').json()['data']['sets'], 'Historial real aislado y vacío')
        sid = initial['data']['sessions'][-1]['id']
        revision = initial['revision']
        uploaded = client.post(base+'/videos', data={'session_id': sid},
                               files={'file': ('sintetico.mp4', Path(manifest['video']).read_bytes(), 'video/mp4')})
        require(uploaded.status_code == 200, 'Vídeo sintético indexado')
        video = uploaded.json()
        require(len(video['times']) == 61, '61 marcas temporales reales del decodificador')
        url = f"{base}/videos/{video['token']}"
        tracked = client.post(url+'/tracking', json=dict(start=0, end=60, x=120, y=60))
        require(tracked.status_code == 200, 'Seguimiento visual ejecutado')
        proposal = tracked.json()
        require(len(proposal['points']) == 61 and proposal['stopped_frame'] is None, 'Trayectoria sintética completa')
        require(all(not p['valid'] for p in proposal['points']), 'Las propuestas no se validan automáticamente')
        require(state()['revision'] == revision, 'Pedir propuestas no modifica el historial')
        seed_failure = client.post(url+'/tracking', json=dict(start=0, end=60, x=10, y=10))
        require(seed_failure.status_code == 422, 'Una zona sin textura produce error recuperable')

        annotation = dict(points=[{k: p[k] for k in ('frame', 'x', 'y', 'valid')} for p in proposal['points']],
                          intervals=[manifest['interval']], calibration=dict(y1=0, y2=100, meters=.5),
                          spatial_confirmed=True,
                          reference=dict(method='measured', original_timing=True,
                                         description='SIMULACIÓN: 100 píxeles representan 0,5 m; no es una medida física.'))
        require(client.post(url+'/analysis', json=annotation).status_code == 422,
                'Puntos sin revisión no producen una medición válida')
        # Revisión simulada para comprobar la API, nunca presentada como revisión de un atleta.
        for point in annotation['points']:
            point['valid'] = True
        analysis_response = client.post(url+'/analysis', json=annotation)
        require(analysis_response.status_code == 200, 'Anotaciones de prueba revisadas y calculadas')
        analysis = analysis_response.json()
        require(abs(analysis['result']['velocities'][0] - (80*.5/100/1.5)) < 1e-6,
                'Velocidad sintética consistente con desplazamiento, escala y tiempos')
        view = client.get(base+'/state', params={'session_id': sid}).json()
        require(view['model']['calibrated'], 'Modelo de demostración disponible')
        record = write('sets', dict(session_id=sid, load=60, reps=1, rest=180, source='video',
                                    video_token=video['token'], analysis_id=analysis['analysis_id'], retain_video=False))
        view = client.get(base+'/state', params={'session_id': sid}).json()
        decision = write('decisions', dict(after_set=record['id'], model_version=view['model']['version'],
                                           action='Modificar', load=60, rest=180, note='Decisión sintética de prueba'))
        next_set = write('sets', dict(session_id=sid, load=60, reps=1, rest=180, source='device',
                                      device='Simulador de prueba; no procede de un transductor real', velocities=[.27]))
        exported = client.get(base+'/export').json()
        saved_decision = next(d for d in exported['decisions'] if d['id'] == decision['id'])
        require(saved_decision['outcome_id'] == next_set['id'], 'La siguiente serie cierra la decisión previa')
        require(saved_decision['predicted'] == decision['predicted'], 'La predicción previa permanece inalterada')
        require(next_set['id'] not in saved_decision['recommendation']['model']['training_ids'],
                'El resultado futuro no forma parte del entrenamiento de su propia predicción')
        require(all(r['source'] == 'synthetic' for r in exported['sets']), 'Todos los registros de la demo son sintéticos')
        (Path(manifest['video']).parent / 'exportacion-demo.json').write_text(
            json.dumps(exported, ensure_ascii=False, indent=2), encoding='utf-8')
        require(client.delete(url).status_code == 200, 'Vídeo temporal liberado')
        require(client.get(url+'/frame/0').status_code == 404, 'El lector liberado ya no está disponible')
        require(not client.get('/api/real/state').json()['data']['sets'], 'La demo no ha creado series reales')
    report = dict(status='passed', synthetic=True, scope='Integración API/motor; revisión humana simulada. No prueba de usuarios.',
                  checks=checks, tracking_ms=proposal['elapsed_ms'])
    (Path(manifest['video']).parent / 'verificacion.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare-only', action='store_true', help='Crea un paquete sintético nuevo y termina.')
    parser.add_argument('--check', action='store_true', help='Verifica el recorrido API en un historial de prueba nuevo y termina.')
    parser.add_argument('--port', type=int, default=8001, help='Puerto local de la demo; por defecto 8001.')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('El puerto debe estar entre 1 y 65535.')
    destination = ROOT / 'data' / 'sii' / 'runs' / (datetime.now().strftime('%Y%m%d-%H%M%S')+'-'+uuid.uuid4().hex[:8])
    manifest = prepare_demo(destination)
    print(f'Paquete de prueba: {destination}\nVídeo: {manifest["video"]}', flush=True)
    if args.check:
        try:
            report = verify_demo(manifest)
        except (ImportError, RuntimeError) as error:
            if 'httpx' not in str(error):
                raise
            raise SystemExit('La comprobación automática necesita las dependencias de desarrollo: '
                             'python -m pip install -r requirements-dev.txt') from error
        print(f'Comprobaciones aprobadas: {len(report["checks"])}. Informe: {destination / "verificacion.json"}')
        return
    if args.prepare_only:
        return
    if not (ROOT / 'dist' / 'index.html').exists():
        raise SystemExit('Primero compile la interfaz: npm ci y npm run build. Los datos preparados se conservan.')
    import uvicorn
    from server import create_app
    print(f'Abra http://127.0.0.1:{args.port}/?modo=demo (ya en modo demostración).\nNo recargue durante la revisión del vídeo.', flush=True)
    with isolated_history(manifest['history']):
        uvicorn.run(create_app(), host='127.0.0.1', port=args.port)


if __name__ == '__main__':
    main()
