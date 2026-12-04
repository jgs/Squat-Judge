import copy
import json

import pytest

from twin import (Store, add_set, analyse, decide, demo, empty, fit, identifier,
                  loss, predict, recommend, validate, validation)


def real_data():
    data = demo()
    data['mode'] = 'real'
    # La demostración incluye los tres ejercicios; estas pruebas trabajan con la sentadilla.
    data['sessions'] = [s for s in data['sessions'] if s['exercise'] == 'Sentadilla']
    data['sets'] = [r for r in data['sets'] if r['session_id'] == data['sessions'][0]['id']]
    for r in data['sets']:
        r['source'] = 'device'
        r['device'] = 'Referencia de prueba'
    return data


def test_loss_fastest_not_first():
    assert loss([.5, .6, .48]) == pytest.approx(20)


def test_model_and_insufficient_data():
    data = real_data()
    model = fit(data, data['sessions'][0])
    assert model['calibrated']
    assert predict(model, 70) == pytest.approx(.56)
    assert predict(model, 100) is None
    assert model['version'] == fit(data, data['sessions'][0])['version']
    data['sets'] = data['sets'][:2]
    assert not fit(data, data['sessions'][0])['calibrated']


def test_incompatible_and_synthetic_excluded():
    data = real_data()
    data['sets'][0]['source'] = 'synthetic'
    assert fit(data, data['sessions'][0])['count'] == 5
    other = dict(data['sessions'][0], id=identifier(), variant='Frontal')
    data['sessions'].append(other)
    assert fit(data, other)['count'] == 0
    other['variant'] = 'Barra alta'
    other['context'] = 'Material cambiado'
    assert fit(data, other)['count'] == 0


@pytest.mark.parametrize('field,value', [('pain', True), ('incident', 'Desplazamiento'), ('quality', 'invalid'), ('velocities', [])])
def test_no_automatic_adjustment_on_invalid(field, value):
    data = real_data()
    record = copy.deepcopy(data['sets'][-1])
    record[field] = value
    r = recommend(record, fit(data, data['sessions'][0]), data['rules'])
    assert r['action'] == 'Revisión humana'
    assert r['load'] is None


def test_conservative_rules():
    data = real_data()
    record = copy.deepcopy(data['sets'][1])
    model = fit(data, data['sessions'][0])
    assert recommend(record, model, data['rules'])['action'] == 'Aumentar'
    record['velocities'] = [.6, .55, .45]
    result = recommend(record, model, data['rules'])
    assert result['action'] == 'Reducir'
    assert record['load']-result['load'] <= 5
    assert result['rest'] == 240
    model['calibrated'] = False
    record['velocities'] = [.6, .59, .58]
    assert recommend(record, model, data['rules'])['action'] == 'Mantener'


def video_fixture():
    points = [dict(frame=i, time=t, y=y, valid=True) for i, (t, y) in enumerate([(0, 100), (.7, 200), (1.7, 100), (2.0, 200), (4, 100)])]
    intervals = [dict(start=0, bottom=1, end=2), dict(start=2, bottom=3, end=4)]
    return points, intervals, dict(y1=0, y2=100, meters=.5)


def test_video_timestamps_phases_and_velocity():
    points, intervals, calibration = video_fixture()
    result = analyse(points, intervals, calibration, True)
    assert result['velocities'] == pytest.approx([.5, .25])
    assert result['rows'][1]['loss'] == pytest.approx(50)


@pytest.mark.parametrize('spatial,temporal', [(False, True), (True, False), (False, False)])
def test_uncalibrated_video(spatial, temporal):
    points, intervals, calibration = video_fixture()
    with pytest.raises(ValueError, match='calibración'):
        analyse(points, intervals, calibration if spatial else None, temporal)


def test_video_occlusion_and_bad_intervals():
    points, intervals, calibration = video_fixture()
    points[3]['valid'] = False
    result = analyse(points, intervals, calibration, True)
    assert len(result['velocities']) == 1
    assert not result['rows'][1]['valid']
    intervals[0]['bottom'] = 0
    with pytest.raises(ValueError):
        analyse(points, intervals, calibration, True)


def test_persistence_import_and_isolation(tmp_path):
    store = Store(tmp_path / 'real.json', 'real')
    assert store.read() == empty()
    data = real_data()
    store.write(data)
    assert store.read() == data
    with pytest.raises(ValueError):
        store.write(demo())
    bad = copy.deepcopy(data)
    bad['sets'][0]['velocities'] = [float('nan')]
    with pytest.raises(ValueError):
        store.write(bad)
    assert store.read() == data
    assert validate(json.loads(json.dumps(data)), 'real') == data


def test_closed_loop_and_held_out_validation(tmp_path):
    from datetime import date
    data = real_data()
    data['sessions'][0]['date'] = date.today().isoformat()  # decisión tomada el mismo día: cuenta como prospectiva
    record = data['sets'][-1]
    model = fit(data, data['sessions'][0])
    rec = recommend(record, model, data['rules'])
    decision = decide(data, record, rec, 'Modificar', 70, 180, 'Prueba')
    assert decision['retrospective'] is False
    outcome = dict(record, id=identifier(), load=70, velocities=[.6, .56, .52])
    add_set(data, outcome)
    assert decision['actual_load'] == 70
    assert decision['outcome_id'] == outcome['id']
    assert outcome['id'] not in decision['recommendation']['model']['training_ids']
    assert validation(data)['n'] == 1
    assert validation(data)['mae'] == pytest.approx(0)
    decision['actual_rest'] = 120
    assert validation(data)['n'] == 0
    decision['actual_rest'] = 180
    Store(tmp_path / 'real.json', 'real').write(data)
    with pytest.raises(ValueError):
        decide(data, record, rec, 'Aceptar', 70, 180, '')


def test_next_set_invalid_still_closes_loop_without_precision():
    data = real_data()
    record = data['sets'][-1]
    decide(data, record, recommend(record, fit(data, data['sessions'][0]), data['rules']), 'Rechazar', 70, 180, '')
    add_set(data, dict(record, id=identifier(), load=70, velocities=[], source='manual'))
    assert data['decisions'][0]['outcome_id']
    assert validation(data)['n'] == 0


def test_planned_or_other_session_cannot_close_decision():
    data = real_data()
    record = data['sets'][-1]
    decision = decide(data, record, recommend(record, fit(data, data['sessions'][0]), data['rules']), 'Aceptar', 80, 180, '')
    add_set(data, dict(record, id=identifier(), status='planned'))
    assert decision['outcome_id'] is None
    other = dict(data['sessions'][0], id=identifier())
    data['sessions'].append(other)
    add_set(data, dict(record, id=identifier(), session_id=other['id']))
    assert decision['outcome_id'] is None


@pytest.mark.parametrize('mutation', ['profile', 'video_path', 'velocities', 'session', 'device'])
def test_reject_malformed_import(mutation):
    data = real_data()
    if mutation == 'profile':
        data['athlete']['weight'] = -10
    elif mutation == 'video_path':
        data['sets'][0]['video_hash'] = '../../privado'
    elif mutation == 'velocities':
        data['sets'][0]['velocities'] = [float('inf')]
    elif mutation == 'session':
        data['sets'][0]['session_id'] = 'ausente'
    elif mutation == 'device':
        data['sets'][0]['device'] = ''
    with pytest.raises(ValueError):
        validate(data, 'real')


def test_duplicate_or_negative_video_timestamps_rejected():
    points, intervals, calibration = video_fixture()
    points[1]['time'] = points[0]['time']
    with pytest.raises(ValueError):
        analyse(points, intervals, calibration, True)
    points[0]['time'] = -1
    with pytest.raises(ValueError):
        analyse(points, intervals, calibration, True)


def test_same_load_evolution_is_also_reported_with_synthetic_data():
    from twin import fatigue
    first, second = (dict(status='done', quality='valid', source='synthetic', load=60, reps=2, velocities=v, pain=False, incident='')
                     for v in ([.5, .5], [.45, .45]))
    assert any('Evolución a la misma carga: -10,0 %' in reason for reason in fatigue(second, first, synthetic=True))
    # Sin indicarlo, los registros sintéticos siguen sin contar como medición real.
    assert not any('Evolución' in reason for reason in fatigue(second, first))


def scattered_data():
    """Seis series en tres cargas donde la velocidad casi no depende del peso: mucha dispersión, pendiente apenas negativa."""
    data = real_data()
    template = data['sets'][0]
    data['sets'] = []
    for load, speed in [(60, .40), (60, .90), (70, .41), (70, .88), (80, .39), (80, .89)]:
        data['sets'].append(dict(copy.deepcopy(template), id=identifier(), load=load, velocities=[speed, speed, speed], rpe=6, rir=None,
                                 pain=False, incident=''))
    return data


def test_calibrated_line_with_large_scatter_does_not_propose_increase():
    data = scattered_data()
    model = fit(data, data['sessions'][0])
    assert model['calibrated'] and model['slope'] < 0
    assert model['r2'] < .01
    record = next(r for r in data['sets'] if r['load'] == 70)
    result = recommend(record, model, data['rules'])
    assert result['action'] == 'Mantener' and result['load'] == 70
    assert any('variación de velocidad' in reason for reason in result['reasons'])
    validate(dict(data, models=[model]), 'real')


def test_good_fit_reports_its_quality_and_old_models_stay_valid():
    data = real_data()
    model = fit(data, data['sessions'][0])
    assert model['r2'] > .9
    legacy = {k: v for k, v in model.items() if k != 'r2'}
    validate(dict(data, models=[legacy]), 'real')
    record = dict(data['sets'][0], rpe=6, rir=None, pain=False, incident='')
    assert recommend(record, legacy, data['rules'])['action'] == recommend(record, model, data['rules'])['action']
    with pytest.raises(ValueError):
        validate(dict(data, models=[dict(model, r2=1.5)]), 'real')
