import numpy as np

import judge_commands as judge
import person_select
import lift_rules as rules
from test_lift_rules import SIZE, pose


def test_solo_cuentan_ordenes_aisladas_con_confianza_y_dentro_del_tramo():
    segments = [[(1.0, 'Start.', .9)], [(2.0, 'The', .9), (2.2, 'judge', .9), (2.4, 'says', .9), (2.6, 'press', .9)],
                [(4.0, ' Press!', .8)], [(5.0, 'Rack', .3)], [(9.0, 'Rack.', .9)], [(6.0, 'Down', .9)], []]
    heard = judge.commands_in(segments, 'Press banca', 0, 8)
    assert [(item['command'], item['time']) for item in heard] == [('Start', 1.0), ('Press', 4.0)]
    assert [item['command'] for item in judge.commands_in(segments, 'Peso muerto')] == ['Down']
    assert judge.commands_in(segments, 'Otro') == []
    assert judge.commands_in([[(1.0, "Don't", .9), (1.2, 'press!', .9)]], 'Press banca') == []
    assert [item['command'] for item in judge.commands_in([[(1.0, 'Start', .9), (1.4, 'Press', .9)]], 'Press banca')] == ['Start', 'Press']


def test_compara_cada_orden_con_el_movimiento_que_autoriza():
    heard = [dict(command='Start', time=1.0), dict(command='Press', time=4.0)]
    ok = judge.timing_checks(heard, dict(descent_start_time=1.5, press_start_time=4.3), 'Press banca')
    assert [check['state'] for check in ok] == ['ok', 'ok']
    early = judge.timing_checks(heard, dict(descent_start_time=1.5, press_start_time=3.2), 'Press banca')
    assert early[1]['state'] == 'warn' and '0,8 s antes' in early[1]['text']
    missing = judge.timing_checks([], dict(press_start_time=3.2), 'Press banca')
    assert all(check['state'] == 'unknown' for check in missing)
    assert judge.timing_checks(heard, {}, 'Press banca')[0]['state'] == 'unknown'
    down = judge.timing_checks([dict(command='Down', time=5.0)], dict(lowering_start_time=4.0), 'Peso muerto')
    assert down[0]['state'] == 'warn'
    close = judge.timing_checks(heard, dict(descent_start_time=.9, press_start_time=4.1), 'Press banca')
    assert [check['state'] for check in close] == ['unknown', 'unknown'] and 'a la vez' in close[0]['text']


def test_afina_el_inicio_de_la_orden_con_la_energia():
    envelope = np.full(500, .01)
    envelope[200:230] = 1.
    assert abs(judge.onset(envelope, 50, 3.6, 4.6) - 4.0) < .05
    assert judge.onset(np.zeros(2), 50, 1.0, 1.2) == 1.0


def person(shoulder, hip, box):
    keypoints = np.zeros((17, 3))
    keypoints[5], keypoints[11] = [*shoulder, .9], [*hip, .9]
    return box, keypoints.tolist()


def test_recorta_alrededor_de_quien_esta_tumbado_aunque_haya_gente_de_pie():
    lying = person((200, 500), (380, 520), [150, 430, 520, 600])
    standing = person((600, 200), (600, 380), [550, 150, 660, 640])
    frames = [[standing, lying]]*8 + [[standing]]*2
    region = person_select.lying_region(frames, [720, 1280])
    assert region[0] < 150 and region[1] < 430 and region[0]+region[2] > 520 and region[0]+region[2] < 600
    assert person_select.people_count(frames) == 2
    assert person_select.lying_region([[standing]]*10, [720, 1280]) is None
    assert person_select.lying_region([], [720, 1280]) is None and person_select.people_count([]) == 0


def test_eventos_del_press_localizan_bajada_pecho_y_empuje():
    frames = []
    for i in range(60):
        wrist_y = 200 if i < 15 else 200+10*(i-15) if i < 30 else 350 if i < 40 else 350-10*(i-40) if i < 55 else 200
        frames.append({11: (200, 300), 23: (320, 300), 25: (410, 290), 15: (210, wrist_y)})
    raw, times = pose(frames), np.arange(60)/20
    events = rules.press_events(raw, times, SIZE)
    assert .7 <= events['descent_start_time'] <= .9 and 1.5 <= events['chest_time'] <= 2.0 and 2.0 <= events['press_start_time'] <= 2.2
    assert rules.press_events(pose([{11: (200, 300)}]*20), np.arange(20)/20, SIZE) == {}


def test_eventos_del_press_no_confunden_el_pecho_con_las_manos_que_caen_al_dejar_la_barra():
    wrist = np.concatenate([np.full(30, 200.), np.linspace(200, 400, 30), np.full(15, 400.), np.linspace(400, 200, 30), np.full(30, 200.)])
    dropped = np.concatenate([wrist, np.linspace(200, 430, 20), np.full(20, 430.)])
    def events(values):
        frames = [{11: (200, 300), 23: (320, 300), 25: (410, 290), 15: (210, y)} for y in values]
        return rules.press_events(pose(frames), np.arange(len(values))/30, [640, 480])
    assert events(dropped) == events(wrist) and 1.8 < events(dropped)['chest_time'] < 2.6
    assert events(wrist[:55]) == {} and rules.press_events(np.zeros((0, 132)), np.zeros(0), SIZE) == {}
