import copy
import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from pose_classifier import YOLO_CONTRACT, classify_window, interpret_scores, model_status, normalize_yolo


def artifact(tmp_path, *, validation=True):
    path = tmp_path / 'model.h5'
    path.write_bytes(b'artefacto simulado para comprobar el contrato')
    contract = {'model_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'features': copy.deepcopy(YOLO_CONTRACT), 'classes': {'0': 'Invalid', '1': 'Valid'},
                'validation': {'reviewed': validation, 'athlete_disjoint': validation, 'report': 'Informe de prueba'}}
    path.with_suffix('.contract.json').write_text(json.dumps(contract), encoding='utf-8')
    return path, contract


def test_class_mapping_and_uncertain_output():
    assert interpret_scores([.8, .2])['label'] == 'Inválida'
    assert interpret_scores([.2, .8])['label'] == 'Válida'
    assert interpret_scores([.51, .49])['class_index'] is None


@pytest.mark.parametrize('scores', [[float('nan'), .8], [.8, .8], [-.1, 1.1], [True, False], [.9]])
def test_invalid_output_rejected(scores):
    with pytest.raises(ValueError):
        interpret_scores(scores)


def test_old_model_abstains_on_known_high_squat_without_inference():
    # Salida observada en el clip confirmado como alto: nunca debe convertirse
    # en un «válida» por el pipeline YOLO incompatible con ese artefacto.
    path = Path(__file__).resolve().parents[1] / 'legacy' / 'modelo_squat_biomecanico.h5'
    calls = []

    def predictor(_):
        calls.append(True)
        return [[.39503592252731323, .604964017868042]]

    result = classify_window(path, np.zeros((30, 51)), predictor)
    assert result['status'] == 'No evaluable'
    assert result['requires_retraining']
    assert result['classification'] is None
    assert result['competition_valid'] is None
    assert calls == []


@pytest.mark.parametrize('change', ['missing', 'hash', 'features', 'classes', 'validation', 'malformed'])
def test_incompatible_or_unverified_artifact_is_blocked(tmp_path, change):
    path, contract = artifact(tmp_path)
    meta = path.with_suffix('.contract.json')
    if change == 'missing':
        meta.unlink()
    else:
        if change == 'hash':
            path.write_bytes(b'modelo distinto')
        elif change == 'features':
            contract['features']['channels'] = ['x', 'y', 'z']
        elif change == 'classes':
            contract['classes'] = {'0': 'Valid', '1': 'Invalid'}
        elif change == 'validation':
            contract['validation']['athlete_disjoint'] = False
        else:
            contract = []
        meta.write_text(json.dumps(contract), encoding='utf-8')
    assert not model_status(path)['ready']


def test_normalization_preserves_confidence_and_is_resolution_invariant():
    points = np.tile([40., 80., .9], (17, 1))
    points[0, :2] = [20, 30]
    original = points.copy()
    output = normalize_yolo(points, 100, 200).reshape(17, 3)
    assert np.array_equal(points, original)
    assert output[0] == pytest.approx([-.2, -.25, .9])
    assert output[:, 2] == pytest.approx(points[:, 2])
    doubled = points.copy()
    doubled[:, :2] *= 2
    assert normalize_yolo(doubled, 200, 400) == pytest.approx(output.flatten())


def test_missing_hips_and_bad_dimensions_rejected():
    points = np.tile([40., 80., .9], (17, 1))
    with pytest.raises(ValueError):
        normalize_yolo(points, 0, 200)
    points[11, 2] = .2
    with pytest.raises(ValueError, match='Caderas'):
        normalize_yolo(points, 100, 200)


def test_valid_classifier_still_requires_visibility_and_never_certifies_lift(tmp_path):
    path, _ = artifact(tmp_path)
    calls = []

    def predict(sequence):
        calls.append(sequence.shape)
        return [[.1, .9]]

    sequence = np.zeros((30, 51))
    sequence[:, 2::3] = .9
    assert classify_window(path, sequence, predict)['classification'] is None
    assert not calls
    review = {'target_confirmed': True, 'bottom_visible': True, 'side_view': True}
    result = classify_window(path, sequence, predict, review=review)
    assert result['classification']['label'] == 'Válida'
    assert result['competition_valid'] is None
    assert result['status'] == 'Revisión humana necesaria'
    assert calls == [(1, 30, 51)]
    assert classify_window(path, sequence[:10], predict, review=review)['classification'] is None
    sequence[10, 13*3+2] = .1
    assert classify_window(path, sequence, predict, review=review)['classification'] is None
    assert calls == [(1, 30, 51)]
