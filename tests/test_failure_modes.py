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
