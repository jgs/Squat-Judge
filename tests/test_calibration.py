import copy

import pytest

from calibration import (add_comparison, calibration_status, click_coordinates,
                         measurement_report, video_measurement)
from twin import Store, analyse, demo, empty, validate


def video_data(mode='real'):
    data = demo()
    data['mode'] = mode
    record = copy.deepcopy(data['sets'][0])
    record.update(source='video' if mode == 'real' else 'synthetic', reps=2)
    points = [dict(frame=i, time=t, y=y, valid=True) for i, (t, y) in enumerate([(0, 100), (.7, 200), (1.7, 100), (2, 200), (4, 100)])]
    intervals = [dict(start=0, bottom=1, end=2), dict(start=2, bottom=3, end=4)]
    calibration = dict(y1=0, y2=100, meters=.5)
    result = analyse(points, intervals, calibration, True)
    record['velocities'] = result['velocities']
    record['evidence'] = dict(video_hash='a'*64, timing='Marcas temporales revisadas', points=points,
                              intervals=intervals, calibration=calibration, result=result)
    data['sets'] = [record]
    return data, record


def reference(data, record, values=None, paired=True, independent=True):
    return add_comparison(data, record, values if values is not None else [.45, .30],
                          'Transductor de prueba', 'Calibrado; mismas fases y reloj', '2026-10-02', paired, independent)


def test_wizard_insufficient_and_calibrated():
    status = calibration_status(empty(), None)
    assert not status['ready']
    assert status['count'] == 0
    assert len(status['pending']) == 5
    data = demo()
    status = calibration_status(data, data['sessions'][0])
    assert status['ready']
    assert status['count'] == 6
    assert status['loads'] == 3
    assert not status['pending']


def test_reference_errors_and_persistence(tmp_path):
    data, record = video_data()
    reference(data, record)
    report = measurement_report(data)
    assert report['n'] == 2
    assert report['sets'] == 1
    assert report['mae'] == pytest.approx(.05)
    assert report['bias'] == pytest.approx(0)
    assert report['rmse'] == pytest.approx(.05)
    assert report['within_goal'] == 2
    assert report['rows'][0]['difference'] == pytest.approx(.05)
    assert not report['synthetic']
    store = Store(tmp_path / 'real.json', 'real')
    store.write(data)
    assert measurement_report(store.read()) == report
    assert measurement_report(data, device='Otro dispositivo')['n'] == 0
    assert measurement_report(data, protocol='Otro protocolo')['n'] == 0


@pytest.mark.parametrize('values,paired,independent', [([.4], True, True), ([.4, float('nan')], True, True),
                                                     ([.4, -.4], True, True), ([.4, .4], False, True), ([.4, .4], True, False)])
def test_invalid_reference_not_saved(values, paired, independent):
    data, record = video_data()
    with pytest.raises(ValueError):
        reference(data, record, values, paired, independent)
    assert not data['comparisons']


def test_duplicate_reference_and_bad_import_rejected():
    data, record = video_data()
    reference(data, record)
    with pytest.raises(ValueError):
        reference(data, record)
    broken = copy.deepcopy(data)
    broken['comparisons'][0]['reference_velocities'] = [.1]
    with pytest.raises(ValueError):
        validate(broken, 'real')
    old = demo()
    old.pop('comparisons')
    assert validate(old, 'demo') == old


def test_video_reference_requires_reviewed_evidence():
    data, record = video_data()
    assert video_measurement(record, 'real')
    record['source'] = 'device'
    assert not video_measurement(record, 'real')
    with pytest.raises(ValueError):
        reference(data, record)
    record['source'] = 'video'
    record['evidence']['points'][1]['valid'] = False
    assert not video_measurement(record, 'real')


def test_video_reference_accepts_a_deadlift_measured_from_the_floor():
    from twin import analyse
    points = [dict(frame=i, time=i*.1, y=y, valid=True) for i, y in enumerate([300, 250, 200, 150, 100, 100, 200, 300])]
    intervals, calibration = [dict(start=0, bottom=4, end=7)], dict(y1=0, y2=100, meters=1)
    velocities = analyse(points, intervals, calibration, True, True)['velocities']
    record = dict(status='done', quality='valid', source='video', reps=1, velocities=velocities,
                  evidence=dict(points=points, intervals=intervals, calibration=calibration, timing=True, movement='concentric_first', reference=None))
    assert video_measurement(record, 'real')


def test_demo_metrics_are_explicitly_synthetic():
    data, record = video_data('demo')
    reference(data, record)
    assert measurement_report(data)['synthetic']
    with pytest.raises(ValueError):
        validate(data, 'real')


@pytest.mark.parametrize('payload', [None, {'x': -1, 'y': 2}, {'x': 640, 'y': 2}, {'x': 2, 'y': 480}, {'x': float('nan'), 'y': 2}])
def test_click_coordinate_bounds(payload):
    with pytest.raises(ValueError):
        click_coordinates(payload, 640, 480)


def test_click_original_coordinates():
    assert click_coordinates({'x': 320, 'y': 240}, 640, 480) == (320, 240)
    assert click_coordinates({'x': 639.9, 'y': 479.9}, 640, 480) == (639, 479)
