from argparse import Namespace
import hashlib
import json
from types import SimpleNamespace

import numpy as np
import pytest
from numpy.testing import assert_allclose

from evaluate_depth_video import evaluate, frontal_view, not_upright
from visible_side import SIDE_CONTRACT
from normalized_side import NORMALIZED_SIDE_CONTRACT
from rehab26_dataset import REHAB_CONTRACT
from isotropic_side import ISOTROPIC_SIDE_CONTRACT, prepare_isotropic_side


@pytest.mark.parametrize('missing', ['target_confirmed', 'side_view', 'bottom_visible'])
def test_incompatible_view_abstains_before_loading_model_or_detector(missing):
    args = Namespace(target_confirmed=True, side_view=True, bottom_visible=True, model='nonexistent.keras')
    setattr(args, missing, False)
    result = evaluate(args)
    assert result['status'] == 'No evaluable'
    assert result['competition_valid'] is None


@pytest.mark.parametrize('start,end', [(0, float('inf')), (float('nan'), 4), (-1, 4), (4, 4)])
def test_invalid_times_abstain_before_reading_model(start, end):
    args = Namespace(target_confirmed=True, side_view=True, bottom_visible=True,
                     start=start, end=end, model='nonexistent.npz')
    assert evaluate(args)['status'] == 'No evaluable'


@pytest.mark.parametrize('compare', [False, True])
@pytest.mark.parametrize('collapsed', [False, True])
def test_normalized_contract_uses_matching_preprocessing_before_inference(tmp_path, monkeypatch, compare, collapsed):
    model = tmp_path / 'classifier.npz'
    model.write_bytes(b'placeholder')
    contract = dict(model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(),
                    features=NORMALIZED_SIDE_CONTRACT, classes={'0': 'Invalid', '1': 'Valid'},
                    architecture=dict(type='lstm_depth_v2', units=16, features=6), threshold=.97)
    model.with_suffix('.contract.json').write_text(json.dumps(contract), encoding='utf-8')
    points = np.full((60, 33, 4), .5)
    points[:, :, 3] = .99
    points[:, [11, 12], 1] = .2
    points[:, [23, 24], 1] = .6
    points[:, [25, 26], 0] = .75
    points[:, [25, 26], 1] = .8 - .15*np.sin(np.linspace(0, np.pi, 60))[:, None]
    if collapsed:
        points[25:31, 11, :2] = points[25:31, 23, :2] + .005
        points[25:31, 12, :2] = points[25:31, 24, :2] + .005

    extractions = []
    def extract(command, **kwargs):
        extractions.append(command)
        np.savez(command[3], raw=points.reshape(60, 132), timestamps=np.arange(60)/30,
                 metadata=json.dumps({'extractor_protocol_version': 2, 'upright_size': [640, 480]}))
        return SimpleNamespace(returncode=0)

    def network(values, training=False):
        assert not collapsed, 'No debe inferir ni comparar si el seguimiento colapsa'
        assert np.allclose(np.linalg.norm(values[0].reshape(30, 3, 2)[:, 0], axis=1), 1)
        return SimpleNamespace(numpy=lambda: np.array([[.01, .99]]))

    monkeypatch.setattr('evaluate_depth_video.subprocess.run', extract)
    monkeypatch.setattr('evaluate_depth_video.load_network', lambda *args: network)
    comparisons = []
    def comparison(sequence, extraction, primary):
        assert np.allclose(np.linalg.norm(sequence.reshape(30, 3, 2)[:, 0], axis=1), 1)
        comparisons.append(primary)
        return dict(status='Comparación experimental', class_prediction='shallow_reference', competition_valid=None)
    monkeypatch.setattr('evaluate_depth_video.compare_candidate', comparison)
    args = Namespace(target_confirmed=True, side_view=True, bottom_visible=True, start=0, end=2,
                     model=model, video='fake-video', roi=None, compare_candidate=compare)
    result = evaluate(args)
    if collapsed:
        assert result['status'] == 'No evaluable' and result['reason_code'] == 'unstable_tracking'
        assert 'score_valid' not in result and comparisons == []
        return
    assert result['quality']['scale_normalized'] is True
    assert result['competition_valid'] is None and result['score_valid'] == .99
    assert len(extractions) == 1
    assert comparisons == (['standard_reference'] if compare else [])
    assert ('comparison' in result) is compare


@pytest.mark.parametrize('version,expected', [('0.10.20', 'correct_reference'), ('0.10.21', None)])
def test_rehab_model_checks_detector_and_does_not_claim_competition_validity(tmp_path, monkeypatch, version, expected):
    model = tmp_path / 'classifier.npz'
    model.write_bytes(b'placeholder')
    contract = dict(model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(), features=REHAB_CONTRACT,
                    task=REHAB_CONTRACT['task'], classes={'0': 'Shallow_REHAB26', '1': 'Correct_REHAB26'},
                    architecture=dict(type='lstm_depth_v2', units=16, features=6), threshold=.97)
    model.with_suffix('.contract.json').write_text(json.dumps(contract), encoding='utf-8')
    points = np.full((60, 33, 4), .5)
    points[:, :, 3] = .99
    points[:, [11, 12], 1] = .2
    points[:, [23, 24], 1] = .6
    points[:, [25, 26], 0] = .75
    points[:, [25, 26], 1] = .8 - .15*np.sin(np.linspace(0, np.pi, 60))[:, None]

    def extract(command, **kwargs):
        assert command[-2:] == ['--detector', 'rehab26_pose']
        np.savez(command[3], raw=points.reshape(60, 132), timestamps=np.arange(60)/30,
                 metadata=json.dumps(dict(mediapipe_version=version, detector='rehab26_pose', upright_size=[640, 480])))
        return SimpleNamespace(returncode=0)

    def load(*args):
        if expected is None:
            pytest.fail('No debe inferir con un detector incompatible')
        return lambda *a, **kw: SimpleNamespace(numpy=lambda: np.array([[.01, .99]]))

    monkeypatch.setattr('evaluate_depth_video.subprocess.run', extract)
    monkeypatch.setattr('evaluate_depth_video.load_network', load)
    args = Namespace(target_confirmed=True, side_view=True, bottom_visible=True, start=0, end=2,
                     model=model, video='fake-video', roi=None)
    result = evaluate(args)
    assert result['competition_valid'] is None
    assert result.get('class_prediction') == expected


@pytest.mark.parametrize('field,value', [('architecture', None), ('architecture', []),
                                        ('threshold', None), ('threshold', True),
                                        ('threshold', float('nan')), ('threshold', .2)])
def test_bad_metadata_abstains_before_video_extraction(tmp_path, monkeypatch, field, value):
    model = tmp_path / 'model.npz'
    model.write_bytes(b'placeholder')
    contract = {'model_sha256': hashlib.sha256(model.read_bytes()).hexdigest(),
                'features': SIDE_CONTRACT, 'classes': {'0': 'Invalid', '1': 'Valid'},
                'architecture': {'type': 'lstm_depth_v2', 'units': 16, 'features': 6}, 'threshold': .97}
    contract[field] = value
    model.with_suffix('.contract.json').write_text(json.dumps(contract), encoding='utf-8')
    monkeypatch.setattr('evaluate_depth_video.subprocess.run', lambda *a, **kw: pytest.fail('No debe extraer vídeo'))
    args = Namespace(target_confirmed=True, side_view=True, bottom_visible=True, start=0, end=4, model=model)
    assert evaluate(args)['status'] == 'No evaluable'


@pytest.mark.parametrize('size,detector,expected_inference', [([640, 480], 'holistic', True),
                                                          (None, 'holistic', False),
                                                          ([640, 480], 'rehab26_pose', False)])
def test_isotropic_worker_requires_real_dimensions_and_matching_detector(tmp_path, monkeypatch, size, detector, expected_inference):
    model = tmp_path/'classifier.npz'
    model.write_bytes(b'isotropic-test')
    contract = dict(model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(), features=ISOTROPIC_SIDE_CONTRACT,
                    classes={'0': 'Invalid', '1': 'Valid'}, threshold=.6,
                    architecture=dict(type='lstm_depth_v2', units=16, features=6))
    model.with_suffix('.contract.json').write_text(json.dumps(contract))
    points = np.full((60, 33, 4), .5)
    points[:, :, 3] = .99
    points[:, [11, 12], 1] = .2
    points[:, [23, 24], 1] = .6
    points[:, [25, 26], 0] = .75
    points[:, [25, 26], 1] = .8-.15*np.sin(np.linspace(0, np.pi, 60))[:, None]

    def extract(command, **kwargs):
        np.savez(command[3], raw=points.reshape(60, 132), timestamps=np.arange(60)/30,
                 metadata=json.dumps(dict(detector=detector, mediapipe_version='0.10.21', upright_size=size)))
        return SimpleNamespace(returncode=0)

    def network(values, training=False):
        assert expected_inference
        expected, _ = prepare_isotropic_side(points.reshape(60, 132), 640, 480, np.arange(60)/30)
        assert_allclose(values[0], expected, atol=1e-6)
        return SimpleNamespace(numpy=lambda: np.array([[.1, .9]]))

    monkeypatch.setattr('evaluate_depth_video.subprocess.run', extract)
    monkeypatch.setattr('evaluate_depth_video.load_network', lambda *a: network)
    args = Namespace(target_confirmed=True, side_view=True, bottom_visible=True, start=0, end=2,
                     model=model, video='fake', roi=None)
    result = evaluate(args)
    assert ('score_valid' in result) is expected_inference
    assert result['competition_valid'] is None


def pose(hip_gap, frames=20):
    """Postura mínima en un fotograma de 720x1280: hombros y caderas con una separación horizontal dada."""
    import numpy as np
    raw = np.zeros((frames, 33, 4))
    for left, right, height in ((11, 12, .3), (23, 24, .6)):
        raw[:, left] = [.5-hip_gap/2, height, 0, 1]
        raw[:, right] = [.5+hip_gap/2, height, 0, 1]
    return raw.reshape(frames, 132)


def test_frontal_view_is_recognised_from_hip_separation():
    assert frontal_view(pose(.5), [720, 1280]) is True  # hombros y caderas a 360 px con un tronco de 384 px
    assert frontal_view(pose(.1), [720, 1280]) is False  # 72 px: de lado casi se superponen
    assert frontal_view(pose(.5), None) is False
    assert frontal_view(pose(.5, frames=3), [720, 1280]) is False  # muy pocos fotogramas para decidir


def test_lying_person_is_not_evaluated_as_a_squat():
    import numpy as np
    lying = np.zeros((20, 33, 4))
    for left, right, x in ((11, 12, .3), (23, 24, .6)):  # tronco horizontal, como en un press banca
        lying[:, left] = lying[:, right] = [x, .5, 0, 1]
    assert not_upright(lying.reshape(20, 132), [1280, 720]) is True
    assert not_upright(pose(.1), [720, 1280]) is False  # de pie: hombros por encima de las caderas
    assert not_upright(lying.reshape(20, 132), None) is False


def test_cross_check_reports_agreement_without_changing_the_verdict():
    from evaluate_depth_video import cross_check, depth_class
    assert [depth_class(score, .6) for score in (.9, .6, .5, .4, .1)] == ['valid', 'valid', 'uncertain', 'invalid', 'invalid']
    bottom = dict(observed_joint_relation='hip_below_knee')
    assert cross_check('valid', 'valid', 'bottom_features', bottom)['agreement'] == 'agree'
    assert cross_check('valid', 'invalid', 'bottom_features', bottom)['agreement'] == 'disagree'
    assert cross_check('valid', 'uncertain', 'complete_sequence', bottom)['agreement'] == 'inconclusive'
    unavailable = cross_check('invalid', None, 'bottom_features', None)
    assert unavailable['agreement'] == 'unavailable' and unavailable['joint_relation'] is None
    assert all(cross_check(a, b, 'bottom_features', bottom)['competition_valid'] is None for a in ('valid', 'invalid') for b in ('valid', 'invalid', None))
