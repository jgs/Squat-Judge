"""Fallos recuperables: mensajes claros en castellano y ningún dato implausible en el modelo."""
from fastapi.testclient import TestClient

from server import create_app


def client(tmp_path, monkeypatch):
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    return TestClient(create_app())


def test_implausible_velocity_is_rejected_without_changing_history(tmp_path, monkeypatch):
    with client(tmp_path, monkeypatch) as api:
        state = api.get('/api/demo/state').json()
        body = dict(session_id=state['data']['sessions'][-1]['id'], load=60, reps=1, rest=180,
                    source='device', device='Errata de coma decimal', velocities=[60])
        response = api.post('/api/demo/sets', json=body, headers={'If-Match': state['revision']})
        assert response.status_code == 422 and 'coma decimal' in response.json()['detail']
        assert api.get('/api/demo/state').json()['revision'] == state['revision']
        body['velocities'] = [.6]
        assert api.post('/api/demo/sets', json=body, headers={'If-Match': state['revision']}).status_code == 200


def test_damaged_history_file_is_explained_and_other_mode_keeps_working(tmp_path, monkeypatch):
    with client(tmp_path, monkeypatch) as api:
        (tmp_path / 'real.json').write_text('{esto no es json', encoding='utf-8')
        response = api.get('/api/real/state')
        assert response.status_code == 422
        assert 'dañado' in response.json()['detail'] and 'Expecting' not in response.json()['detail']
        assert (tmp_path / 'real.json').read_text(encoding='utf-8') == '{esto no es json'
        assert api.get('/api/demo/state').status_code == 200


def test_malformed_origin_is_rejected_as_foreign(tmp_path, monkeypatch):
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        response = client.get('/api/real/state', headers={'Origin': 'http://[::1'})
        assert response.status_code == 403
        assert 'acceso local' in response.json()['detail']


def test_session_dated_at_the_end_of_the_calendar_keeps_history_readable(tmp_path, monkeypatch):
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        def revision():
            return client.get('/api/real/state').json()['revision']
        created = client.post('/api/real/sessions', json=dict(date='9999-12-20', variant='Barra alta', context='Habitual'),
                              headers={'If-Match': revision()})
        assert created.status_code == 200, created.text
        sid = created.json()['id']
        for load in (60, 70, 80, 60, 70, 80):
            saved = client.post('/api/real/sets', headers={'If-Match': revision()}, json=dict(
                session_id=sid, load=load, reps=3, rest=180, rpe=7, source='device', device='Transductor de prueba',
                velocities=[1-load*.006, .98-load*.006, .96-load*.006]))
            assert saved.status_code == 200, saved.text
        view = client.get('/api/real/state', params={'session_id': sid})
        assert view.status_code == 200, view.text
        assert view.json()['model']['calibrated'] and view.json()['recalibrate'] is False
