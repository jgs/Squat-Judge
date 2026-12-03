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
    raw, times = bench(lift=10)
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


def standing_lift(hip_y, knee, hip, size=(1000, 1000)):
    """Perfil de pie con altura de cadera y ángulos de rodilla y cadera dados fotograma a fotograma."""
    raw = np.zeros((len(hip_y), 33, 4))
    for i, (y, k, h) in enumerate(zip(hip_y, knee, hip)):
        a, b = np.radians(180-k), np.radians(180-h)
        joints = {11: (500+200*np.sin(b), y-200*np.cos(b)), 23: (500, y), 25: (500, y+150), 27: (500+150*np.sin(a), y+150+150*np.cos(a))}
        for index, (px, py) in joints.items():
            raw[i, index] = [px/size[0], py/size[1], 0, .9]
    return raw.reshape(len(hip_y), 132), np.arange(len(hip_y))/30, list(size)


def lift_parts(lock_y=300., knee=175., hip=175.):
    stand, down, wait, up, top = np.full(20, 1.), np.linspace(0, 1, 30), np.full(10, 1.), np.linspace(1, 0, 30), np.full(40, 0.)
    bend = np.concatenate([stand*0, down, wait, up, top])
    hip_y = np.concatenate([np.full(20, 300.), np.linspace(300, 400, 30), np.full(10, 400.), np.linspace(400, lock_y, 30), np.full(40, lock_y)])
    late = np.arange(len(bend)) >= 60
    return hip_y, np.where(late, knee-(knee-120)*bend, 175-55*bend), np.where(late, hip-(hip-90)*bend, 175-85*bend)


def test_peso_muerto_completo_aunque_el_bloqueo_quede_mas_bajo_que_la_postura_inicial():
    for lock_y in (298, 303, 310):
        result = rules.deadlift_lockout(*standing_lift(*lift_parts(lock_y)))
        assert result['status'] == 'Evaluado' and result['reading'] == 'locked', lock_y


def test_peso_muerto_no_cuenta_ponerse_de_pie_despues_de_dejar_la_barra():
    hip_y, knee, hip = lift_parts(knee=158, hip=158)
    hip_y = np.concatenate([hip_y, np.linspace(300, 400, 20), np.linspace(400, 300, 20), np.full(30, 300.)])
    knee = np.concatenate([knee, np.linspace(158, 120, 20), np.linspace(120, 176, 20), np.full(30, 176.)])
    hip = np.concatenate([hip, np.linspace(158, 90, 20), np.linspace(90, 176, 20), np.full(30, 176.)])
    result = rules.deadlift_lockout(*standing_lift(hip_y, knee, hip))
    assert result['reading'] != 'locked' and result['knee_angle'] < 160
    assert 4 < result['events']['lowering_start_time'] < 5


def test_peso_muerto_exige_rodilla_y_cadera_extendidas_a_la_vez():
    hip_y, knee, hip = lift_parts()
    knee[-40:], hip[-40:] = np.where(np.arange(40) < 20, 170, 150), np.where(np.arange(40) < 20, 150, 170)
    result = rules.deadlift_lockout(*standing_lift(hip_y, knee, hip))
    assert result['reading'] == 'not_locked' and min(result['knee_angle'], result['hip_angle']) < rules.UNLOCKED


def test_peso_muerto_no_da_bloqueo_si_solo_dura_un_instante():
    hip_y, knee, hip = lift_parts()
    result = rules.deadlift_lockout(*standing_lift(hip_y[:92], knee[:92], hip[:92]))
    assert result['reading'] == 'uncertain' and 'instante' in result['detail']


def test_press_banca_se_abstiene_visto_desde_los_pies_y_avisa_en_oblicuo():
    def view(width):
        frames = [{11: (200, 300), 12: (200, 300+width), 23: (320, 300-(12 if 16 < i < 32 else 0)), 25: (410, 290)} for i in range(40)]
        return rules.bench_hips(pose(frames), np.arange(40)/20, SIZE)
    assert view(95)['reason_code'] == 'frontal_view'
    assert view(65)['reading'] == 'hips_lift' and 'oblicuo' in view(65)['view_note']
    assert 'view_note' not in view(20)


def test_peso_muerto_se_abstiene_si_la_persona_se_ve_demasiado_pequena():
    raw, times, _ = standing_lift(*lift_parts())
    small = raw.reshape(len(raw), 33, 4).copy()
    small[:, :, :2] *= .2
    assert rules.deadlift_lockout(small.reshape(len(raw), 132), times, [1000, 1000])['reason_code'] == 'too_small'


def test_peso_muerto_ignora_el_gesto_de_colocarse_antes_del_despegue():
    hip_y, knee, hip = lift_parts()
    wiggle = np.concatenate([np.linspace(300, 340, 10), np.linspace(340, 305, 10)])
    hip_y = np.concatenate([wiggle, hip_y])
    knee = np.concatenate([np.full(20, 140.), knee])
    hip = np.concatenate([np.full(20, 100.), hip])
    result = rules.deadlift_lockout(*standing_lift(hip_y, knee, hip))
    assert result['reading'] == 'locked' and result['top_time'] > 3


def bench_rep(lifted, flipped=()):
    """Seis segundos de banca: la barra baja y sube entre los fotogramas 60 y 90. lifted y flipped son rangos de fotogramas."""
    out = []
    for i in range(120):
        wrist = 200 + 80*max(0, 1-abs(i-75)/15)
        up = 30 if lifted[0] <= i < lifted[1] else 0
        hip = (80, 240) if any(a <= i < b for a, b in flipped) else (320, 300-up)
        out.append({11: (200, 300), 15: (200, wrist), 23: hip, 25: (410, 290)})
    return rules.bench_hips(pose(out), np.arange(120)/20, SIZE)


def test_press_banca_no_cuenta_el_puente_de_colocacion_antes_de_bajar_la_barra():
    before = bench_rep((5, 30))
    assert before['reading'] == 'hips_stay' and 3 <= before['events']['descent_start_time'] < before['events']['lockout_time'] <= 4.6
    during = bench_rep((62, 88))
    assert during['reading'] == 'hips_lift' and 3 < during['peak_time'] < 4.5


def test_press_banca_ignora_fotogramas_en_que_el_seguimiento_da_la_vuelta_al_cuerpo():
    assert bench_rep((0, 0), flipped=[(70, 76)])['reading'] == 'hips_stay'
