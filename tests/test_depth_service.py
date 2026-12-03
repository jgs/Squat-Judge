import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import depth_service
import server


@pytest.fixture
def local_model(monkeypatch, tmp_path):
    # Los pesos viven en data/, fuera del repositorio: estas pruebas no deben depender de ellos.
    model = tmp_path / 'classifier.npz'
    model.write_bytes(b'prueba')
    monkeypatch.setattr(depth_service, 'depth_model', lambda: model)
    return model


def test_candidate_model_selection_is_explicit_local_and_does_not_replace_default(monkeypatch):
    monkeypatch.delenv('SQUAT_DEPTH_MODEL', raising=False)
    assert depth_service.depth_model().parent.name == 'depth-mediapipe-v4-normalized-20261023'
    monkeypatch.setenv('SQUAT_DEPTH_MODEL', 'data/models/candidate/classifier.npz')
    assert depth_service.depth_model() == (depth_service.ROOT / 'data/models/candidate/classifier.npz').resolve()
    for value in ('../outside.npz', 'data/models/model.pkl'):
        monkeypatch.setenv('SQUAT_DEPTH_MODEL', value)
        with pytest.raises(ValueError, match='NPZ local'):
            depth_service.depth_model()


@pytest.mark.parametrize('start,end,confirmed', [(0, 1, False), (float('nan'), 2, True), (0, float('inf'), True), (3, 2, True)])
def test_invalid_selection_precedes_video_decoder(monkeypatch, start, end, confirmed):
    def fail(_content):
        pytest.fail('No debe decodificar entradas inválidas')
    monkeypatch.setattr(depth_service, 'VideoFrames', fail)
    with pytest.raises(ValueError):
        depth_service.evaluate_clip(b'video', start, end, confirmed)


@pytest.mark.parametrize('compare', [False, True])
def test_local_worker_preserves_abstention_and_removes_temporary_video(monkeypatch, local_model, compare):
    paths = []

    class Reader:
        times = [0, 1, 2]
        closed = False

        def __init__(self, _content):
            pass

        def close(self):
            Reader.closed = True

    monkeypatch.setattr(depth_service, 'VideoFrames', Reader)
    monkeypatch.setattr(depth_service, 'depth_python', lambda: ['python-test'])

    def worker(command, **kwargs):
        video = Path(command[2])
        paths.append(video)
        assert video.read_bytes() == b'video'
        assert '--side-view' in command and '--bottom-visible' in command
        assert ('--compare-candidate' in command) is compare
        assert kwargs['timeout'] == 360
        Path(command[command.index('--output') + 1]).write_text(json.dumps({
            'competition_valid': None, 'model_sha256': 'version-prueba', 'label': 'No concluyente',
            'reason': 'Sin validación independiente', 'status': 'Experimental'}), encoding='utf-8')
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(depth_service.subprocess, 'run', worker)
    result = depth_service.evaluate_clip(b'video', 0, None, True, compare_candidate=compare)
    assert Reader.closed and result['label'] == 'No concluyente'
    assert result['competition_valid'] is None and result['experimental']
    assert result['interval'] == {'start': 0, 'end': 2}
    assert result['retained_video'] is False
    assert not paths[0].exists()


def test_missing_model_abstains_before_decoding_or_starting_a_worker(monkeypatch, tmp_path):
    monkeypatch.setattr(depth_service, 'depth_model', lambda: tmp_path / 'ausente.npz')
    monkeypatch.setattr(depth_service, 'VideoFrames', lambda _: pytest.fail('Sin modelo no se decodifica'))
    monkeypatch.setattr(depth_service.subprocess, 'run', lambda *a, **k: pytest.fail('Sin modelo no se lanza el clasificador'))
    result = depth_service.evaluate_clip(b'video', 0, None, True)
    assert result['status'] == 'No evaluable' and 'Falta el modelo' in result['reason']
    assert result['competition_valid'] is None and result['experimental']


def test_web_evaluation_requires_confirmation_and_does_not_write_history(monkeypatch, tmp_path):
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    calls = []

    def evaluate(*args):
        calls.append(args)
        return {'status': 'No evaluable', 'competition_valid': None, 'experimental': True}

    monkeypatch.setattr(server, 'evaluate_clip', evaluate)
    with TestClient(server.create_app()) as client:
        rejected = client.post('/api/depth/evaluate', files={'file': ('clip.webm', b'video', 'video/webm')})
        assert rejected.status_code == 422 and not calls
        response = client.post('/api/depth/evaluate', data={'confirmed': 'true'}, files={'file': ('clip.webm', b'video', 'video/webm')})
        assert response.status_code == 200
        assert calls == [(b'video', 0, None, True)]
        assert response.json()['competition_valid'] is None
        assert not list(tmp_path.rglob('*'))


def test_simultaneous_analysis_is_rejected(monkeypatch):
    server.DEPTH_LOCK.acquire()
    try:
        with TestClient(server.create_app()) as client:
            response = client.post('/api/depth/evaluate', data={'confirmed': 'true'}, files={'file': ('clip.mp4', b'video', 'video/mp4')})
            assert response.status_code == 409
    finally:
        server.DEPTH_LOCK.release()


def test_comparison_request_is_opt_in_and_does_not_write_history(monkeypatch, tmp_path):
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    calls = []
    def evaluate(*args, **kwargs):
        calls.append((args, kwargs))
        return dict(status='Experimental', competition_valid=None, comparison=dict(status='No disponible'))
    monkeypatch.setattr(server, 'evaluate_clip', evaluate)
    with TestClient(server.create_app()) as client:
        response = client.post('/api/depth/evaluate', data={'confirmed': 'true', 'compare_candidate': 'true'},
                               files={'file': ('clip.mp4', b'video', 'video/mp4')})
        assert response.status_code == 200 and response.json()['comparison']['status'] == 'No disponible'
    assert calls == [((b'video', 0, None, True), {'compare_candidate': True})]
    assert not list(tmp_path.rglob('*'))


@pytest.mark.parametrize('reason_code,message', [('incomplete_motion', 'Delimita una repetición'),
                                               ('unstable_tracking', 'seguimiento de las articulaciones')])
def test_incomplete_motion_has_actionable_message_without_worker_details(monkeypatch, local_model, reason_code, message):
    monkeypatch.setattr(depth_service, 'VideoFrames', lambda content: SimpleNamespace(times=[0, 1, 2], close=lambda: None))
    monkeypatch.setattr(depth_service, 'depth_python', lambda: ['python-test'])

    def worker(command, **kwargs):
        Path(command[command.index('--output')+1]).write_text(json.dumps(dict(
            competition_valid=None, reason_code=reason_code, reason='private-worker-path')), encoding='utf-8')
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(depth_service.subprocess, 'run', worker)
    result = depth_service.evaluate_clip(b'video', 0, 2, True)
    assert result['status'] == 'No evaluable' and result['reason_code'] == reason_code
    assert message in result['reason'] and 'private-worker-path' not in result['reason']


def test_bottom_method_is_forwarded_without_enabling_temporal_comparison(monkeypatch, tmp_path):
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    calls = []
    def evaluate(*args, **kwargs):
        calls.append(kwargs)
        return dict(task='bottom_standard_vs_shallow', decision_basis='bottom_features', competition_valid=None)
    monkeypatch.setattr(server, 'evaluate_clip', evaluate)
    with TestClient(server.create_app()) as client:
        response = client.post('/api/depth/evaluate', data={'confirmed':'true','decision_mode':'bottom','compare_candidate':'true'},
                               files={'file':('rep.mp4',b'video','video/mp4')})
        assert response.status_code == 200 and response.json()['decision_basis'] == 'bottom_features'
        invalid = client.post('/api/depth/evaluate', data={'confirmed':'true','decision_mode':'unknown'},
                              files={'file':('rep.mp4',b'video','video/mp4')})
        assert invalid.status_code == 422
    assert calls == [{'decision_mode':'bottom'}]
