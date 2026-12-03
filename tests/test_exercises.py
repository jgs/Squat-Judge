import copy

import pytest
from fastapi.testclient import TestClient

from server import create_app
from test_server import post, series, state, upload
from twin import EXERCISES, analyse, demo, fit, validate


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    with TestClient(create_app()) as test_client:
        yield test_client


def new_session(client, exercise, variant, mode='real'):
    return post(client, 'sessions', dict(date='2026-10-02', exercise=exercise, variant=variant, context='Habitual', notes=''), mode)


def lift(points):
    return dict(points=[dict(frame=f, x=20, y=y, valid=True) for f, y in points], intervals=[dict(start=0, bottom=2, end=4)],
                calibration=dict(y1=0, y2=50, meters=.5), spatial_confirmed=True)


def test_each_exercise_offers_its_own_variants(client):
    assert state(client)['exercises'] == EXERCISES
    for exercise, variants in EXERCISES.items():
        created = new_session(client, exercise, variants[0])
        assert created.status_code == 200, created.text
        assert created.json()['exercise'] == exercise
    mismatch = new_session(client, 'Peso muerto', 'Barra alta')
    assert mismatch.status_code == 422 and 'peso muerto' in mismatch.json()['detail']
    assert new_session(client, 'Curl de bíceps', 'Estricto').status_code == 422
    assert len(state(client)['data']['sessions']) == 3


def test_models_never_mix_exercises_that_share_variant_and_group(client):
    squat = new_session(client, 'Sentadilla', 'Con pausa').json()['id']
    bench = new_session(client, 'Press banca', 'Con pausa').json()['id']
    for load in (60, 70, 80, 60, 70, 80):
        assert post(client, 'sets', series(squat, load)).status_code == 200
    for load in (40, 50, 40):
        assert post(client, 'sets', series(bench, load)).status_code == 200
    assert state(client, sid=squat)['model']['calibrated']
    model = state(client, sid=bench)['model']
    assert model['exercise'] == 'Press banca' and model['count'] == 3 and not model['calibrated']


def test_history_without_exercise_is_still_a_squat_history(client):
    sid = post(client, 'sessions', dict(date='2026-10-02', variant='Barra alta', context='Habitual', notes='')).json()['id']
    exported = client.get('/api/real/export').json()
    assert exported['sessions'][0]['exercise'] == 'Sentadilla'
    legacy = copy.deepcopy(exported)
    del legacy['sessions'][0]['exercise']
    assert post(client, 'import', dict(data=legacy, confirmed=True)).status_code == 200
    assert 'exercise' not in state(client)['data']['sessions'][0]
    assert post(client, 'sets', series(sid)).status_code == 200
    assert state(client, sid=sid)['model']['exercise'] == 'Sentadilla'
    wrong = copy.deepcopy(exported)
    wrong['sessions'][0]['exercise'] = 'Peso muerto'  # «Barra alta» no es una variante de peso muerto
    assert post(client, 'import', dict(data=wrong, confirmed=True)).status_code == 422


def test_deadlift_velocity_is_measured_from_start_to_lockout():
    points = [dict(frame=f, time=t, x=20, y=y, valid=True) for f, t, y in [(0, 0, 50), (2, .2, 10), (4, .5, 50)]]
    interval, calibration = [dict(start=0, bottom=2, end=4)], dict(y1=0, y2=50, meters=.5)
    assert analyse(points, interval, calibration, True, True)['velocities'] == pytest.approx([2])
    with pytest.raises(ValueError, match='bajada'):
        analyse(points, interval, calibration, True)  # como sentadilla, la misma trayectoria está invertida
    squat = [dict(p, y=60-p['y']) for p in points]
    with pytest.raises(ValueError, match='bloqueo'):
        analyse(squat, interval, calibration, True, True)
    # Soltar la barra o cortar el vídeo en el bloqueo no impide medir la subida.
    held = [points[0], points[1], dict(points[2], y=10)]
    assert analyse(held, interval, calibration, True, True)['velocities'] == pytest.approx([2])


def test_deadlift_video_set_survives_export_and_import(client, video_bytes):
    sid = new_session(client, 'Peso muerto', 'Convencional').json()['id']
    video = upload(client, sid, video_bytes)
    url = f"/api/real/videos/{video['token']}/analysis"
    assert client.post(url, json=lift([(0, 10), (2, 50), (4, 10)])).status_code == 422  # trayectoria de sentadilla
    measured = client.post(url, json=lift([(0, 50), (2, 10), (4, 50)]))
    assert measured.status_code == 200, measured.text
    result = measured.json()
    assert result['result']['velocities'] == pytest.approx([2])
    assert result['evidence']['movement'] == 'concentric_first'
    saved = post(client, 'sets', dict(session_id=sid, load=140, reps=1, rest=240, source='video',
                 video_token=video['token'], analysis_id=result['analysis_id']))
    assert saved.status_code == 200, saved.text
    exported = client.get('/api/real/export').json()
    assert post(client, 'import', dict(data=exported, confirmed=True)).status_code == 200
    tampered = copy.deepcopy(exported)
    del tampered['sets'][0]['evidence']['movement']  # sin el orden de fases, la velocidad guardada ya no se puede recalcular
    assert post(client, 'import', dict(data=tampered, confirmed=True)).status_code == 422


def test_bench_video_uses_the_same_phases_as_the_squat(client, video_bytes):
    sid = new_session(client, 'Press banca', 'Con pausa').json()['id']
    video = upload(client, sid, video_bytes)
    measured = client.post(f"/api/real/videos/{video['token']}/analysis", json=lift([(0, 10), (2, 50), (4, 10)]))
    assert measured.status_code == 200, measured.text
    assert 'movement' not in measured.json()['evidence']


def test_demo_history_is_valid_and_calibrates_every_exercise():
    data = demo()
    validate(data, 'demo')
    assert [s['exercise'] for s in data['sessions']] == ['Press banca', 'Peso muerto', 'Sentadilla']
    for session in data['sessions']:
        model = fit(data, session)
        assert model['calibrated'] and model['count'] == 6 and model['slope'] < 0
