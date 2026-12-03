import numpy as np

import lift_rules as rules

SIZE = [640, 480]


def pose(frames):
    """frames: lista de dicts articulación -> (x, y) en píxeles para el lado izquierdo; el derecho queda poco visible."""
    raw = np.zeros((len(frames), 33, 4))
    for i, joints in enumerate(frames):
        for index, (x, y) in joints.items():
            raw[i, index] = [x/SIZE[0], y/SIZE[1], 0, .95]
    return raw.reshape(len(frames), 132)


def deadlift(top_knee_bend=0, frames=40):
    """Sube la cadera durante la primera mitad y mantiene arriba. top_knee_bend desplaza la rodilla al final."""
    out = []
    for i in range(frames):
        k = min(1, i/(frames/2))
        hip = (300-40*(1-k), 300-80*k)
        knee = (300+40*(1-k)+top_knee_bend*k, 330)
        shoulder = (hip[0]+120*(1-k), hip[1]-120*k-20*(1-k))
        out.append({11: shoulder, 23: hip, 25: knee, 27: (300, 440)})
    return pose(out), np.arange(frames)/20


def bench(lift=0, frames=40, torso=120):
    out = []
    for i in range(frames):
        up = lift if frames*.4 < i < frames*.8 else 0
        out.append({11: (200, 300), 23: (200+torso, 300-up), 25: (200+torso+90, 290)})
    return pose(out), np.arange(frames)/20


def test_peso_muerto_distingue_bloqueo_completo_de_rodillas_flexionadas():
    raw, times = deadlift()
    result = rules.evaluate(raw, times, SIZE, 'Peso muerto', upright=True, frontal=False)
    assert result['reading'] == 'locked' and result['held_seconds'] > .5 and result['competition_valid'] is None
    raw, times = deadlift(top_knee_bend=45)
    result = rules.evaluate(raw, times, SIZE, 'Peso muerto', upright=True, frontal=False)
    assert result['reading'] == 'not_locked' and result['knee_angle'] < rules.UNLOCKED


def test_press_banca_detecta_cadera_que_se_eleva_y_no_la_inventa():
    raw, times = bench()
    assert rules.evaluate(raw, times, SIZE, 'Press banca', upright=False, frontal=False)['reading'] == 'hips_stay'
    raw, times = bench(lift=30)
    result = rules.evaluate(raw, times, SIZE, 'Press banca', upright=False, frontal=False)
    assert result['reading'] == 'hips_lift' and .2 < result['hip_rise'] < .3 and .8 < result['peak_time'] < 1.6
    raw, times = bench(lift=15)
    assert rules.evaluate(raw, times, SIZE, 'Press banca', upright=False, frontal=False)['reading'] == 'uncertain'


def test_se_abstiene_cuando_no_corresponde_o_no_se_ve():
    raw, times = bench()
    assert rules.evaluate(raw, times, SIZE, 'Press banca', upright=True, frontal=False)['reason_code'] == 'not_lying'
    assert rules.evaluate(raw, times, SIZE, 'Peso muerto', upright=False, frontal=False)['reason_code'] == 'not_upright'
    assert rules.evaluate(*bench(torso=40), SIZE, 'Press banca', upright=False, frontal=False)['reason_code'] == 'too_small'
    lift, lift_times = deadlift()
    assert rules.evaluate(lift, lift_times, SIZE, 'Peso muerto', upright=True, frontal=True)['reason_code'] == 'frontal_view'
    hidden = lift.reshape(-1, 33, 4).copy()
    hidden[:, 27, 3] = .1
    assert rules.evaluate(hidden.reshape(-1, 132), lift_times, SIZE, 'Peso muerto', upright=True, frontal=False)['reason_code'] == 'unstable_tracking'
    still = np.repeat(lift[-1:], 40, axis=0)
    assert rules.evaluate(still, lift_times, SIZE, 'Peso muerto', upright=True, frontal=False)['reason_code'] == 'incomplete_motion'
    assert rules.evaluate(lift, lift_times[:-1], SIZE, 'Peso muerto', upright=True, frontal=False)['status'] == 'No evaluable'
    assert rules.evaluate(lift, lift_times, SIZE, 'Sentadilla', upright=True, frontal=False)['reason_code'] == 'unknown_exercise'


def test_api_valida_ejercicio_y_confirmacion(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from server import create_app
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    with TestClient(create_app()) as client:
        files = {'file': ('clip.mp4', b'video', 'video/mp4')}
        assert client.post('/api/lift/evaluate', data={'exercise': 'Sentadilla', 'confirmed': 'true'}, files=files).status_code == 422
        response = client.post('/api/lift/evaluate', data={'exercise': 'Press banca'}, files=files)
        assert response.status_code == 422 and 'Confirme' in response.json()['detail']
        assert client.post('/api/lift/evaluate', data={'exercise': 'Press banca', 'confirmed': 'true'}, files=files).status_code == 422


def test_estar_de_pie_antes_del_levantamiento_no_cuenta_como_bloqueo():
    lift, _ = deadlift(top_knee_bend=45)
    standing, _ = deadlift()
    raw = np.concatenate([np.repeat(standing[-1:], 20, axis=0), lift])
    result = rules.evaluate(raw, np.arange(len(raw))/20, SIZE, 'Peso muerto', upright=True, frontal=False)
    assert result['reading'] == 'not_locked'


def test_huecos_de_seguimiento_y_ausencia_de_persona_dan_abstencion_sin_fallar():
    raw, _ = bench(frames=50)
    gaps = raw.reshape(-1, 33, 4).copy()
    gaps[2::5] = 0
    result = rules.evaluate(gaps.reshape(-1, 132), np.arange(50)/20, SIZE, 'Press banca', upright=False, frontal=False)
    assert result['status'] in ('Evaluado', 'No evaluable') and result['competition_valid'] is None
    empty = rules.evaluate(np.zeros((40, 132)), np.arange(40)/20, SIZE, 'Press banca', upright=True, frontal=False)
    assert empty['reason_code'] == 'unstable_tracking' and 'No se detecta' in empty['reason']
