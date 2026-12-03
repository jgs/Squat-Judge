import json
from pathlib import Path

from fastapi.testclient import TestClient

from demo_sii import prepare_demo, verify_demo
from hitos.sii.esqueleto.app import app


def test_minimal_skeleton_completes_round_trip_without_claiming_ai():
    with TestClient(app) as client:
        assert client.get('/').status_code == 200
        assert client.get('/api/status').json()['modules']['vision'] == 'pendiente'
        reply = client.post('/api/interaction', json={'text': 'Abre el análisis'})
        assert reply.status_code == 200
        assert 'no interpreta comandos' in reply.json()['limitation']
        assert client.post('/api/interaction', json={'text': ''}).status_code == 422


def test_demo_reproduces_complete_isolated_prospective_loop(tmp_path, monkeypatch):
    previous = str(tmp_path / 'previous-data')
    monkeypatch.setenv('GEMELO_DATA_DIR', previous)
    manifest = prepare_demo(tmp_path / 'demo')
    report = verify_demo(manifest)
    assert report['status'] == 'passed'
    assert report['synthetic']
    assert len(report['checks']) >= 20
    exported = json.loads((tmp_path / 'demo' / 'exportacion-demo.json').read_text(encoding='utf-8'))
    assert len(exported['sets']) == 20
    assert len(exported['decisions']) == 1
    assert not Path(previous).exists()
    import os
    assert os.environ['GEMELO_DATA_DIR'] == previous
