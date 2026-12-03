import numpy as np
import pytest
from fastapi.testclient import TestClient

import live_depth
import server


def test_invalid_bottom_window_does_not_run_detector(monkeypatch):
    monkeypatch.setattr(live_depth.bottom_detector, 'infer', lambda _: pytest.fail('Invalid window'))
    for times in ([0, .1, .2], [0, .1, .2, .5, 1], [0, .1, .1, .2, .3], [0, .1, True, .3, .4]):
        with pytest.raises(ValueError):
            live_depth.evaluate_live_bottom([b'\xff\xd8x']*5, times, 'left')


@pytest.mark.parametrize('score,verdict', [(.9, 'sufficient'), (.1, 'insufficient'), (.5, 'uncertain')])
def test_separate_holistic_bottom_classifier_and_abstentions(monkeypatch, tmp_path, score, verdict):
    # Los pesos viven en data/, fuera del repositorio: la prueba no debe depender de ellos.
    model = tmp_path / 'classifier.npz'
    model.write_bytes(b'prueba')
    monkeypatch.setattr(live_depth, 'MODEL', model)
    points = np.zeros((33, 4))
    points[11] = [.4, .2, 0, 1]
    points[23] = [.4, .5, 0, 1]
    points[25] = [.7, .5, 0, 1]
    row = dict(landmarks=points.tolist(), width=640, height=480)
    calls = []
    monkeypatch.setattr(live_depth.bottom_detector, 'infer', lambda image: calls.append(image) or row)

    def predict(raw, size, bottom, path):
        assert raw.shape == (5, 132) and size == [640, 480]
        assert bottom == dict(visible_side='left', extracted_pose_index=2)
        return score, dict(model_sha256='test-only')

    monkeypatch.setattr(live_depth, 'predict_bottom', predict)
    result = live_depth.evaluate_live_bottom([b'\xff\xd8'+bytes([i]) for i in range(5)], [0,.125,.25,.375,.5], 'left')
    assert len(set(calls)) == 5 and result['verdict'] == verdict
    assert result['competition_valid'] is None and result['retained_frames'] is False
    assert result['score_valid_reference'] == score
    assert result['joint_center_depth_ratio'] == pytest.approx(0)
    points[11, 3] = .1
    row['landmarks'] = points.tolist()
    assert live_depth.evaluate_live_bottom([b'\xff\xd8x']*5, [0,.125,.25,.375,.5], 'left')['verdict'] == 'not_evaluable'


def test_missing_local_models_abstain_without_running_detectors(monkeypatch, tmp_path):
    monkeypatch.setattr(live_depth, 'MODEL', tmp_path / 'ausente.npz')
    monkeypatch.setattr(live_depth, 'YOLO_MODEL', tmp_path / 'ausente.npz')
    monkeypatch.setattr(live_depth.bottom_detector, 'infer', lambda _: pytest.fail('Sin modelo no se infiere'))
    monkeypatch.setattr(live_depth.yolo_bottom_detector, 'infer', lambda _: pytest.fail('Sin modelo no se infiere'))
    for mode in ('holistic', 'yolo'):
        monkeypatch.setenv('SQUAT_LIVE_DEPTH_MODEL', mode)
        result = live_depth.evaluate_live_bottom([b'\xff\xd8x']*5, [0, .125, .25, .375, .5], 'left')
        assert result['verdict'] == 'not_evaluable' and 'Falta' in result['reason']
        assert result['competition_valid'] is None


def test_depth_route_requires_five_frames_and_dispatches(monkeypatch):
    client = TestClient(server.create_app())
    files = [('files', ('frame.jpg', b'\xff\xd8x', 'image/jpeg'))]*5
    monkeypatch.setattr(server, 'evaluate_live_bottom', lambda images, times, side: dict(verdict='uncertain', title='No concluyente'))
    assert client.post('/api/live/depth', files=files[:4], data=dict(timestamps='[]',side='left')).status_code == 422
    assert client.post('/api/live/depth', files=files, data=dict(timestamps='bad',side='left')).status_code == 422
    result = client.post('/api/live/depth', files=files, data=dict(timestamps='[0,.1,.2,.3,.4]',side='left'))
    assert result.status_code == 422  # Strict JSON requires leading zeroes.
    result = client.post('/api/live/depth', files=files, data=dict(timestamps='[0,0.1,0.2,0.3,0.4]',side='left'))
    assert result.status_code == 200 and result.json()['verdict'] == 'uncertain'
