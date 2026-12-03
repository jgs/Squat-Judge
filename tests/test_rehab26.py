import numpy as np
import pytest

from rehab26_dataset import PEOPLE, prepare_rehab_side, selected_camera, source_label
from rehab26_geometry import femur_projection


def points():
    raw = np.full((60, 33, 4), .5)
    raw[:, :, 3] = .99
    raw[:, [11, 12], 1] = .2
    raw[:, [23, 24], 1] = .6
    raw[:, [25, 26], 0] = .7
    raw[:, [25, 26], 1] = .8
    return raw


def test_only_explicit_shallow_or_correct_labels_are_used():
    row = dict(correctness_score='1', error_description='', additional_errors='')
    assert source_label(row) == 1
    assert source_label(dict(row, correctness_score='5', error_description='ERR_SHALLOW_SQUAT')) == 0
    assert source_label(dict(row, correctness_score='5', error_description='ERR_LIFTED_HEELS')) is None
    assert source_label(dict(row, correctness_score='5', additional_errors='ERR_SHALLOW_SQUAT')) == 0
    with pytest.raises(ValueError):
        source_label(dict(row, error_description='ERR_SHALLOW_SQUAT'))


def test_person_partitions_and_camera_mapping_do_not_duplicate_repetitions():
    assert set(PEOPLE.values()) == {'train', 'validation', 'test'}
    assert len(PEOPLE) == 5 and list(PEOPLE.values()).count('test') == 1
    assert [selected_camera(value) for value in (0, 10, 20, 45, 70, 80, 90)] == [3, 3, 3, None, 1, 1, 1]


def test_aspect_and_canvas_changes_preserve_physical_geometry():
    raw = points()
    before = raw.copy()
    first, _ = prepare_rehab_side(raw.reshape(-1, 132), 640, 480)
    raw[:, :, 0] /= 2  # mismo cuerpo en un lienzo dos veces más ancho
    second, quality = prepare_rehab_side(raw.reshape(-1, 132), 1280, 480)
    assert np.allclose(first, second, atol=1e-6)
    assert quality['aspect_corrected'] and quality['scale_normalized']
    assert np.array_equal(before[:, :, 1:], raw[:, :, 1:])


def test_out_of_image_joints_do_not_become_valid_after_isotropic_scaling():
    raw = points()
    raw[:, [11, 12], 0] = 1.2
    with pytest.raises(ValueError, match='Ningún lado'):
        prepare_rehab_side(raw.reshape(-1, 132), 480, 1920)
    with pytest.raises(ValueError, match='Dimensiones'):
        prepare_rehab_side(points().reshape(-1, 132), 0, 1920)


def test_geometric_reference_is_scale_invariant_and_rejects_degenerate_femur():
    sequence, _ = prepare_rehab_side(points().reshape(-1, 132), 640, 480)
    assert np.allclose(femur_projection(sequence), femur_projection(sequence*2))
    assert 0 < femur_projection(sequence)[0] < 1
    sequence[:, 4:6] = 0
    with pytest.raises(ValueError, match='degenerado'):
        femur_projection(sequence)
