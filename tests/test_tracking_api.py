import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from server import create_app


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path / 'history'))
    app = create_app()
    with TestClient(app) as client:
        revision = client.get('/api/real/state').json()['revision']
        sid = client.post('/api/real/sessions', headers={'If-Match': revision},
                          json=dict(date='2026-10-22', variant='Barra alta', context='Prueba')).json()['id']
        path = tmp_path / 'texture.mp4'
        writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'mp4v'), 10, (120, 100))
        patch = np.random.default_rng(17).integers(0, 256, (21, 21, 3), dtype=np.uint8)
        for index in range(8):
            image = np.full((100, 120, 3), 30, np.uint8)
            image[30+index:51+index, 40:61] = patch
            writer.write(image)
        writer.release()
        uploaded = client.post('/api/real/videos', data={'session_id': sid}, files={'file': ('test.mp4', path.read_bytes(), 'video/mp4')})
        assert uploaded.status_code == 200, uploaded.text
        yield client, app, uploaded.json()['token']


def test_tracking_is_read_only_and_owned(workspace):
    client, app, token = workspace
    before = client.get('/api/real/state').json()
    payload = dict(start=0, end=7, x=50, y=40)
    response = client.post(f'/api/real/videos/{token}/tracking', json=payload)
    assert response.status_code == 200, response.text
    assert len(response.json()['points']) == 8
    assert all(not point['valid'] for point in response.json()['points'])
    assert client.get('/api/real/state').json() == before
    assert app.state.videos[token]['analysis_id'] is None
    assert client.post(f'/api/demo/videos/{token}/tracking', json=payload).status_code == 404
    with TestClient(app) as other:
        assert other.post(f'/api/real/videos/{token}/tracking', json=payload).status_code == 404


@pytest.mark.parametrize('changes', [dict(end=999), dict(end=0), dict(start=True), dict(x=121), dict(x=-1), dict(y=0)])
def test_tracking_rejects_bad_requests_without_modifying_history(workspace, changes):
    client, _, token = workspace
    payload = dict(start=0, end=7, x=50, y=40) | changes
    before = client.get('/api/real/state').json()
    assert client.post(f'/api/real/videos/{token}/tracking', json=payload).status_code == 422
    assert client.get('/api/real/state').json() == before
