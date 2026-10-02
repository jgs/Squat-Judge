import copy

import pytest

from test_calibration import video_data
from workflow import apply_draft, draft_key, prepare_analysis, prepare_decision


def work_data():
    _, record = video_data()
    work = copy.deepcopy(record['evidence'])
    work['times'] = [p['time'] for p in work['points']]
    return work


def test_review_preserves_form_and_transfers_measured_repetitions():
    work = work_data()
    state = {draft_key('real', 'session'): dict(load='72,5', rest='240', rpe='8,5', pain=True, note='Revisar')}
    evidence = prepare_analysis(state, 'real', 'session', 'video_work', work, 'a'*64)
    assert state['navigation'] == 'Sesión actual'
    apply_draft(state, 'real', 'session')
    assert state['set_load_real_session'] == '72,5'
    assert state['set_pain_real_session'] is True
    assert state['set_reps_real_session'] == '2'
    assert state['set_source_real_session'] == 'Análisis de vídeo revisado'
    assert evidence['result']['velocities'] == pytest.approx([.5, .25])
    work['points'][0]['y'] = 0
    assert evidence['points'][0]['y'] == 100
    assert not apply_draft(state, 'real', 'session')


@pytest.mark.parametrize('failure', ['consumed', 'timestamp', 'invalid'])
def test_rejected_review_keeps_draft_and_never_stages_measurement(failure):
    work = work_data()
    if failure == 'consumed':
        work['used_for_set'] = 'previous'
    elif failure == 'timestamp':
        work['points'][1]['time'] += .1
    else:
        work['points'][1]['valid'] = False
    state = {draft_key('real', 'session'): {'load': '60'}}
    before = copy.deepcopy(state)
    with pytest.raises(ValueError):
        prepare_analysis(state, 'real', 'session', 'video_work', work, 'a'*64)
    assert state == before


def test_human_decision_prefills_only_its_session_and_preserves_other_fields():
    state = {draft_key('real', 's'): {'note': 'Pendiente'}}
    prepare_decision(state, 'real', 's', 72.5, 240)
    apply_draft(state, 'demo', 's')
    assert 'set_load_demo_s' not in state
    apply_draft(state, 'real', 'other')
    assert 'set_load_real_other' not in state
    apply_draft(state, 'real', 's')
    assert state['set_load_real_s'] == '72,5'
    assert state['set_rest_real_s'] == '240'
    assert state['set_note_real_s'] == 'Pendiente'
