import numpy as np
import pytest

from isotropic_side import ISOTROPIC_SIDE_CONTRACT, prepare_isotropic_side
from normalized_side import NORMALIZED_SIDE_CONTRACT


def pose():
    points = np.full((60, 33, 4), .5)
    points[:, :, 3] = .99
    points[:, [11, 12], 1] = .2
    points[:, [23, 24], 1] = .5
    points[:, [25, 26], 1] = .7
    points[:, [25, 26], 0] = .7
    return points


@pytest.mark.parametrize('new_width,new_height,pad_x,pad_y', [(1280, 480, 200, 0), (640, 960, 0, 100), (1280, 960, 100, 50)])
def test_same_body_with_different_canvas_has_same_representation(new_width, new_height, pad_x, pad_y):
    raw = pose()
    original = raw.copy()
    expected, _ = prepare_isotropic_side(raw.reshape(-1, 132), 640, 480)
    padded = raw.copy()
    padded[:, :, 0] = (raw[:, :, 0]*640+pad_x)/new_width
    padded[:, :, 1] = (raw[:, :, 1]*480+pad_y)/new_height
    actual, quality = prepare_isotropic_side(padded.reshape(-1, 132), new_width, new_height)
    np.testing.assert_allclose(actual, expected, atol=1e-6)
    np.testing.assert_array_equal(raw, original)
    assert quality['aspect_corrected'] and quality['representation_version'] == 6


def test_uniform_resize_preserves_geometry():
    raw = pose().reshape(-1, 132)
    a, _ = prepare_isotropic_side(raw, 640, 480)
    b, _ = prepare_isotropic_side(raw, 1280, 960)
    np.testing.assert_allclose(a, b, atol=1e-6)


@pytest.mark.parametrize('width,height', [(None, 480), (True, 480), (0, 480), (640, float('nan'))])
def test_dimensions_are_required_and_validated(width, height):
    with pytest.raises(ValueError):
        prepare_isotropic_side(pose().reshape(-1, 132), width, height)


def test_out_of_frame_points_are_not_rescued_by_scaling():
    raw = pose()
    raw[:, [11, 12], 0] = 1.2
    with pytest.raises(ValueError):
        prepare_isotropic_side(raw.reshape(-1, 132), 480, 1920)


def test_contract_does_not_change_previous_models():
    assert ISOTROPIC_SIDE_CONTRACT != NORMALIZED_SIDE_CONTRACT
    assert NORMALIZED_SIDE_CONTRACT['version'] == 4
