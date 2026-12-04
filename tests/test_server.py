import copy
import hashlib
import json
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from server import VIDEO_TTL, create_app
from twin import Store


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    with TestClient(create_app()) as test_client:
        yield test_client


def state(client, mode='real', sid=None):
    response = client.get(f'/api/{mode}/state', params={'session_id': sid} if sid else {})
    assert response.status_code == 200, response.text
    return response.json()


def post(client, route, payload, mode='real', method='POST', revision=None):
    return client.request(method, f'/api/{mode}/{route}', json=payload,
                          headers={'If-Match': revision or state(client, mode)['revision']})


def session(client, mode='real', day=None):
    # Por defecto la sesión es de hoy: una decisión apuntada otro día se trata como reconstrucción retrospectiva.
    response = post(client, 'sessions', dict(date=day or date.today().isoformat(), variant='Barra alta', context='Habitual', notes=''), mode)
    assert response.status_code == 200, response.text
    return response.json()['id']


def series(sid, load=60):
    return dict(session_id=sid, load=load, reps=3, rest=180, rpe=7, source='device',
                device='Transductor calibrado de prueba', velocities=[1-load*.006, .98-load*.006, .96-load*.006])


def upload(client, sid, content, mode='real'):
    response = client.post(f'/api/{mode}/videos', data={'session_id': sid}, files={'file': ('serie.mp4', content, 'video/mp4')})
    assert response.status_code == 200, response.text
    return response.json()


def annotation():
    return dict(points=[dict(frame=f, x=20, y=y, valid=True) for f, y in [(0, 10), (2, 50), (4, 10)]],
                intervals=[dict(start=0, bottom=2, end=4)], calibration=dict(y1=0, y2=50, meters=.5), spatial_confirmed=True)


def test_real_prospective_loop_and_legacy_json_compatibility(client, tmp_path):
    sid = session(client)
    for load in (60, 70, 80, 60, 70, 80):
        response = post(client, 'sets', series(sid, load))
        assert response.status_code == 200, response.text
    view = state(client, sid=sid)
    assert view['model']['calibrated']
    assert view['wizard']['ready'] is True
    assert view['wizard']['checks'][0][1] is False  # perfil aún pendiente
    latest = view['data']['sets'][-1]
    response = post(client, 'decisions', dict(after_set=latest['id'], model_version=view['model']['version'],
                    action='Modificar', load=70, rest=180, note='Decisión humana'))
    assert response.status_code == 200, response.text
    prediction = response.json()['predicted']
    assert response.json()['recommendation']['model']['count'] == 6
    observed = series(sid, 70)
    observed['velocities'] = [.60, .56, .52]
    outcome = post(client, 'sets', observed)
    assert outcome.status_code == 200
    view = state(client, sid=sid)
    decision = view['data']['decisions'][0]
    assert decision['outcome_id'] == outcome.json()['id']
    assert decision['observed'] == .56
    assert decision['predicted'] == prediction
    assert outcome.json()['id'] not in decision['recommendation']['model']['training_ids']
    assert view['validation']['n'] == 1
    assert view['validation']['mae'] == pytest.approx(abs(prediction-.56))
    assert Store(tmp_path / 'real.json', 'real').read() == view['data']


def test_conflicting_tab_cannot_overwrite_profile(client):
    rev = state(client)['revision']
    assert post(client, 'profile', dict(name='Atleta', weight=75, notes=''), method='PUT', revision=rev).status_code == 200
    response = post(client, 'profile', dict(name='Edición antigua', weight=80, notes=''), method='PUT', revision=rev)
    assert response.status_code == 409
    assert state(client)['data']['athlete']['name'] == 'Atleta'


def test_pain_invalid_data_and_accept_are_enforced_by_api(client):
    sid = session(client)
    payload = series(sid)
    payload['pain'] = True
    assert post(client, 'sets', payload).status_code == 200
    view = state(client, sid=sid)
    assert view['recommendation']['load'] is None
    assert view['model']['count'] == 0
    response = post(client, 'decisions', dict(after_set=view['data']['sets'][-1]['id'], model_version=view['model']['version'],
                    action='Aceptar', load=60, rest=180, note=''))
    assert response.status_code == 422
    assert not state(client)['data']['decisions']
    payload['source'] = 'manual'
    assert post(client, 'sets', payload).status_code == 422
    payload.update(source='device', velocities=[.5])
    assert post(client, 'sets', payload).status_code == 422


def test_video_measurement_from_actual_timestamps_and_private_cache(client, video_bytes, tmp_path):
    sid = session(client)
    video = upload(client, sid, video_bytes)
    assert video['times'] == pytest.approx([i/10 for i in range(10)])
    reader = client.app.state.videos[video['token']]['reader']
    url = f"/api/real/videos/{video['token']}"
    assert reader.decoded_frames == 11
    assert client.get(url+'/frame/0').status_code == 200
    assert client.get(url+'/frame/0').status_code == 200
    assert reader.decoded_frames == 11
    response = client.post(url+'/analysis', json=annotation())
    assert response.status_code == 200, response.text
    result = response.json()
    assert result['result']['velocities'] == pytest.approx([2])
    # La API usa los tiempos del decodificador, sin aceptar tiempos aportados por el cliente.
    assert result['evidence']['points'][1]['time'] == .2
    payload = dict(session_id=sid, load=60, reps=1, rest=180, source='video', video_token=video['token'], analysis_id=result['analysis_id'], retain_video=True)
    saved = post(client, 'sets', payload)
    assert saved.status_code == 200, saved.text
    assert saved.json()['velocities'] == [2]
    assert saved.json()['video_hash'] == hashlib.sha256(video_bytes).hexdigest()
    assert (tmp_path / 'videos' / 'real' / f"{video['hash']}.mp4").exists()
    assert post(client, 'sets', payload).status_code == 422
    assert len(state(client)['data']['sets']) == 1
    assert client.get(f"/api/real/sets/{saved.json()['id']}/video").content == video_bytes
    reference = post(client, 'comparisons', dict(set_id=saved.json()['id'], velocities=[1.95], device='Referencia',
                     protocol='Misma fase y reloj', reference_date='2026-10-02', paired=True, independent=True))
    assert reference.status_code == 200, reference.text
    assert state(client)['measurement_groups'][0]['report']['mae'] == pytest.approx(.05)
    assert client.delete(url).status_code == 200
    assert not reader.path.exists()
    assert client.get(url+'/frame/0').status_code == 404


@pytest.mark.parametrize('method', ['measured', 'manufacturer'])
def test_reference_provenance_survives_save_export_and_import(client, video_bytes, method):
    sid = session(client)
    video = upload(client, sid, video_bytes)
    payload = annotation()
    payload['reference'] = dict(method=method, description='Referencia de prueba identificada', original_timing=True)
    response = client.post(f"/api/real/videos/{video['token']}/analysis", json=payload)
    assert response.status_code == 200, response.text
    result = response.json()
    saved = post(client, 'sets', dict(session_id=sid, load=60, reps=1, rest=180, source='video',
                 video_token=video['token'], analysis_id=result['analysis_id']))
    assert saved.status_code == 200, saved.text
    exported = client.get('/api/real/export').json()
    assert exported['sets'][0]['evidence']['reference'] == payload['reference']
    assert post(client, 'import', dict(data=exported, confirmed=True)).status_code == 200
    corrupted = copy.deepcopy(exported)
    corrupted['sets'][0]['evidence']['reference']['method'] = 'assumed'
    assert post(client, 'import', dict(data=corrupted, confirmed=True)).status_code == 422


@pytest.mark.parametrize('reference', [
    dict(method='assumed', description='Diámetro supuesto', original_timing=True),
    dict(method='manufacturer', description=' ', original_timing=True),
    dict(method='measured', description='Regla medida', original_timing=False),
])
def test_unverified_reference_invalidates_previous_measurement(client, video_bytes, reference):
    sid = session(client)
    video = upload(client, sid, video_bytes)
    url = f"/api/real/videos/{video['token']}/analysis"
    previous = client.post(url, json=annotation()).json()
    payload = annotation()
    payload['reference'] = reference
    assert client.post(url, json=payload).status_code == 422
    assert post(client, 'sets', dict(session_id=sid, load=60, reps=1, rest=180, source='video',
                video_token=video['token'], analysis_id=previous['analysis_id'])).status_code == 422
    assert not state(client)['data']['sets']


@pytest.mark.parametrize('invalid', ['uncalibrated', 'occlusion', 'bounds', 'duplicate', 'client_time'])
def test_invalid_video_cannot_stage_or_save_velocity(client, video_bytes, invalid):
    sid = session(client)
    video = upload(client, sid, video_bytes)
    url = f"/api/real/videos/{video['token']}/analysis"
    valid = client.post(url, json=annotation()).json()
    payload = copy.deepcopy(annotation())
    if invalid == 'uncalibrated':
        payload['spatial_confirmed'] = False
    elif invalid == 'occlusion':
        payload['points'][1]['valid'] = False
    elif invalid == 'bounds':
        payload['points'][1]['y'] = video['height']
    elif invalid == 'duplicate':
        payload['points'].append(copy.deepcopy(payload['points'][0]))
    else:
        payload['points'][0]['time'] = 5
    response = client.post(url, json=payload)
    assert response.status_code == 422
    # La entrada rechazada por Pydantic no cambió anotaciones; las restantes
    # invalidan la revisión previa para que no se reutilice una medición obsoleta.
    if invalid != 'client_time':
        save = post(client, 'sets', dict(session_id=sid, load=60, reps=1, rest=180, source='video', video_token=video['token'], analysis_id=valid['analysis_id']))
        assert save.status_code == 422
        assert not state(client)['data']['sets']


def test_other_browser_and_mode_cannot_read_work_video(client, video_bytes):
    sid = session(client)
    video = upload(client, sid, video_bytes)
    route = f"/api/real/videos/{video['token']}/frame/0"
    client.cookies.clear()
    assert client.get(route).status_code == 404
    assert client.get(route.replace('/real/', '/demo/')).status_code == 404
    assert client.get('/api/real/state', headers={'Origin': 'https://tercero.example'}).status_code == 403


def test_demo_import_isolation_and_backup(client, tmp_path):
    assert state(client, 'demo')['data']['sets']
    assert not (tmp_path / 'real.json').exists()
    old = state(client)['data']
    candidate = copy.deepcopy(old)
    candidate['athlete']['name'] = 'Importado'
    response = post(client, 'import', dict(data=candidate, confirmed=True))
    assert response.status_code == 200, response.text
    assert json.loads((tmp_path / response.json()['backup']).read_text(encoding='utf-8')) == old
    assert state(client)['data']['athlete']['name'] == 'Importado'
    assert post(client, 'import', dict(data=state(client, 'demo')['data'], confirmed=True)).status_code == 422
    assert state(client)['data']['athlete']['name'] == 'Importado'
    export = client.get('/api/real/export')
    assert export.json() == state(client)['data']
    assert 'attachment' in export.headers['content-disposition']


def test_plans_and_actual_changes_survive_without_false_accuracy(client):
    sid = session(client)
    plan = series(sid)
    plan.update(status='planned', source='manual', velocities=[])
    plan_id = post(client, 'sets', plan).json()['id']
    done = series(sid)
    done['plan_id'] = plan_id
    assert post(client, 'sets', done).status_code == 200
    assert post(client, 'sets', done).status_code == 422
    view = state(client, sid=sid)
    assert view['data']['sets'][0]['completed_by'] == view['data']['sets'][1]['id']
    assert view['model']['count'] == 1


def test_negative_load_rejected_with_spanish_error(client):
    sid = session(client)
    response = post(client, 'sets', series(sid, -5))
    assert response.status_code == 422
    assert 'Entradas' in response.json()['detail']
    assert not state(client)['data']['sets']


def test_video_expiration_closes_reader_and_removes_private_file(client, video_bytes):
    import time
    sid = session(client)
    video = upload(client, sid, video_bytes)
    work = client.app.state.videos[video['token']]
    reader = work['reader']
    work['touched'] = time.monotonic()-VIDEO_TTL-1
    assert client.get(f"/api/real/videos/{video['token']}/frame/0").status_code == 404
    assert reader.capture is None
    assert not reader.path.exists()
    assert not client.app.state.videos


def test_long_history_export_can_be_imported_again(client):
    """Una copia exportada de más de 20 MiB (el límite antiguo de la interfaz) se restaura intacta."""
    sid = session(client)
    assert post(client, 'sets', series(sid)).status_code == 200
    data = state(client)['data']
    data['sessions'][0]['notes'] = 'n' * (21 * 1024 * 1024)
    assert len(json.dumps(data)) > 20 * 1024 * 1024
    response = post(client, 'import', dict(data=data, confirmed=True))
    assert response.status_code == 200, response.text
    exported = client.get('/api/real/export')
    assert len(exported.content) > 20 * 1024 * 1024
    assert exported.json() == data
    assert post(client, 'import', dict(data=exported.json(), confirmed=True)).status_code == 200


def test_old_session_recommendation_ignores_later_training_and_is_not_prospective(client):
    """Pasar a limpio una libreta: la sesión antigua no usa series posteriores ni cuenta como predicción previa."""
    today = date.today()
    old, new = session(client, day=(today - timedelta(days=2)).isoformat()), session(client)
    assert post(client, 'sets', dict(series(old, 60), rpe=6)).status_code == 200
    for load in (60, 70, 80, 60, 70, 80):
        assert post(client, 'sets', dict(series(new, load), rpe=6)).status_code == 200
    recent, past = state(client, sid=new), state(client, sid=old)
    assert recent['model']['calibrated'] and recent['model']['count'] == 7
    assert not past['model']['calibrated'] and past['model']['count'] == 1
    assert past['recommendation']['action'] == 'Mantener'
    latest = past['data']['sets'][0]
    decision = post(client, 'decisions', dict(after_set=latest['id'], model_version=past['recommendation']['model']['version'],
                                              action='Aceptar', load=60, rest=180, note='')).json()
    assert decision['retrospective'] is True
    assert post(client, 'sets', dict(series(old, 60), rpe=6)).status_code == 200
    assert state(client, sid=old)['validation']['n'] == 0


def test_damaged_history_can_be_recovered_from_a_copy_and_is_kept_aside(client, tmp_path):
    sid = session(client)
    assert post(client, 'sets', series(sid)).status_code == 200
    good = client.get('/api/real/export').json()
    assert client.get('/api/real/recover').json() == {'damaged': False}
    assert client.post('/api/real/recover', json=dict(data=good, confirmed=True)).status_code == 409
    (tmp_path / 'real.json').write_text('{"esto": no es json', encoding='utf-8')
    broken = client.get('/api/real/state')
    assert broken.status_code == 422 and 'recuperarlo aquí mismo' in broken.json()['detail']
    assert client.get('/api/real/recover').json() == {'damaged': True}
    assert client.post('/api/real/recover', json=dict(data=good, confirmed=False)).status_code == 422
    assert client.post('/api/real/recover', json=dict(data=dict(good, mode='demo'), confirmed=True)).status_code == 422
    assert (tmp_path / 'real.json').read_text(encoding='utf-8') == '{"esto": no es json'
    response = client.post('/api/real/recover', json=dict(data=good, confirmed=True))
    assert response.status_code == 200, response.text
    assert (tmp_path / response.json()['damaged_copy']).read_text(encoding='utf-8') == '{"esto": no es json'
    assert state(client)['data'] == good


def test_avi_is_kept_and_served_as_avi_and_old_mp4_names_still_open(client, tmp_path):
    import cv2
    import numpy as np
    path = tmp_path / 'serie.avi'
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'MJPG'), 10, (64, 64))
    for i in range(10):
        writer.write(np.full((64, 64, 3), i*20, dtype=np.uint8))
    writer.release()
    content = path.read_bytes()
    assert content[:4] == b'RIFF'
    sid = session(client)
    video = client.post('/api/real/videos', data={'session_id': sid}, files={'file': ('serie.avi', content, 'video/x-msvideo')}).json()
    assert client.get(f"/api/real/videos/{video['token']}/media").headers['content-type'] == 'video/x-msvideo'
    saved = post(client, 'sets', dict(session_id=sid, load=60, reps=1, rest=180, video_token=video['token'], retain_video=True))
    assert saved.status_code == 200, saved.text
    stored = tmp_path / 'videos' / 'real' / f"{video['hash']}.avi"
    assert stored.read_bytes() == content
    response = client.get(f"/api/real/sets/{saved.json()['id']}/video")
    assert response.headers['content-type'] == 'video/x-msvideo' and response.content == content
    # Un vídeo guardado por una versión anterior, siempre con .mp4, sigue abriéndose y anuncia su tipo real.
    stored.rename(stored.with_suffix('.mp4'))
    legacy = client.get(f"/api/real/sets/{saved.json()['id']}/video")
    assert legacy.status_code == 200 and legacy.headers['content-type'] == 'video/x-msvideo'


def test_device_series_needs_velocities_and_missing_candidate_is_reported(client):
    sid = session(client)
    rejected = post(client, 'sets', dict(series(sid), velocities=[]))
    assert rejected.status_code == 422 and 'Sin medición' in rejected.json()['detail']
    assert post(client, 'sets', dict(session_id=sid, load=60, reps=3, rest=180)).status_code == 200
    from pathlib import Path
    weights = Path(__file__).resolve().parents[1] / 'data/models/depth-mixed-research-20261023/research-classifier.npz'
    assert client.get('/api/depth/options').json() == {'candidate_available': weights.is_file()}


def test_planned_series_cannot_carry_velocities(client):
    sid = session(client)
    response = post(client, 'sets', dict(series(sid), status='planned'))
    assert response.status_code == 422 and 'planificada' in response.json()['detail']
    assert post(client, 'sets', dict(session_id=sid, load=60, reps=3, rest=180, status='planned')).status_code == 200


@pytest.mark.parametrize('change, message', [
    (lambda data: data['sets'][0].update(load=1e6), 'fuera de los límites'),
    (lambda data: data['sets'][0].update(reps=10**6), 'fuera de los límites'),
    (lambda data: data['sets'][0].update(notes=5), 'Notas o dispositivo'),
    (lambda data: data['sets'][0].update(created='ayer'), 'AAAA-MM-DD'),
    (lambda data: data['sessions'][0].update(date='ayer'), 'AAAA-MM-DD'),
    (lambda data: data['athlete'].update(name='x' * 121), 'Perfil no válido'),
    (lambda data: data['athlete'].update(weight=5000), 'Perfil no válido'),
])
def test_import_applies_the_same_limits_as_the_forms(client, change, message):
    sid = session(client)
    assert post(client, 'sets', series(sid)).status_code == 200
    data = state(client)['data']
    change(data)
    response = post(client, 'import', {'confirmed': True, 'data': data})
    assert response.status_code == 422 and message in response.json()['detail'], response.text


def test_history_saved_with_bom_or_without_velocities_stays_readable(client, tmp_path):
    sid = session(client)
    assert post(client, 'sets', dict(session_id=sid, load=60, reps=3, rest=180)).status_code == 200
    stored = json.loads((tmp_path / 'real.json').read_text(encoding='utf-8'))
    del stored['sets'][0]['velocities']
    (tmp_path / 'real.json').write_text(json.dumps(stored), encoding='utf-8-sig')
    assert state(client)['data']['sets'][0]['velocities'] == []


def test_unreadable_history_of_any_kind_offers_recovery(client, tmp_path):
    (tmp_path / 'real.json').write_text('{"schema": 1, "mode": "real", "sessions": ["x"], "sets": [], "decisions": [], "models": []}', encoding='utf-8')
    response = client.get('/api/real/state')
    assert response.status_code == 422 and 'detail' in response.json()
    assert client.get('/api/real/recover').json() == {'damaged': True}


def test_damaged_also_covers_history_that_cannot_be_sent(client, tmp_path):
    (tmp_path / 'real.json').write_text('{"schema": 1, "mode": "real", "athlete": {"name": "", "weight": 75, "notes": NaN}, "sessions": [], "sets": [], '
                                        '"decisions": [], "models": [], "rules": {"loss": 20, "step": 2.5, "max_change": 5}}', encoding='utf-8')
    assert client.get('/api/real/state').status_code == 422
    assert client.get('/api/real/recover').json() == {'damaged': True}


@pytest.mark.parametrize('extra', ['"zz": "\\ud800"', '"zz": ' + '[' * 2000 + ']' * 2000, '"zz": ' + '[' * 980 + ']' * 980, '"zz": ' + '[' * 150 + ']' * 150])
def test_damaged_covers_unpaired_surrogates_and_deep_nesting(client, tmp_path, extra):
    good = state(client)['data']
    (tmp_path / 'real.json').write_text('{"schema": 1, "mode": "real", "athlete": {"name": "", "weight": 75, ' + extra + '}, "sessions": [], "sets": [], '
                                        '"decisions": [], "models": [], "rules": {"loss": 20, "step": 2.5, "max_change": 5}}', encoding='utf-8')
    assert client.get('/api/real/state').status_code == 422
    assert client.get('/api/real/recover').json() == {'damaged': True}
    assert client.post('/api/real/recover', json={'confirmed': True, 'data': good}).status_code == 200
    assert client.get('/api/real/state').status_code == 200


def test_import_with_badly_encoded_text_blames_the_file_and_leaves_no_copy(client, tmp_path):
    current = state(client)
    data = current['data']
    data['athlete']['name'] = '\udc00'
    response = client.post('/api/real/import', content=json.dumps({'confirmed': True, 'data': data}),
                           headers={'If-Match': current['revision'], 'Content-Type': 'application/json'})
    assert response.status_code == 422 and 'Historial incompleto' in response.json()['detail']
    assert not list(tmp_path.glob('real-copia-*.json'))
    assert client.get('/api/real/state').status_code == 200


def test_import_rejects_a_body_mass_below_one_kilogram(client):
    data = state(client)['data']
    data['athlete']['weight'] = 1e-300
    response = post(client, 'import', {'confirmed': True, 'data': data})
    assert response.status_code == 422
