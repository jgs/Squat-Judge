import numpy as np
import pytest

from visible_side import prepare_visible_side


def pose(frames=60):
    points = np.zeros((frames, 33, 4))
    points[:, :, :2] = .5
    points[:, :, 3] = .99
    points[:, [11, 12], 1] = .2
    points[:, [23, 24], 1] = .6 + .1 * np.sin(np.linspace(0, np.pi, frames))[:, None]
    points[:, [25, 26], 1] = .8
    return points


def test_hidden_leg_excluded_and_visible_hip_centered():
    points = pose()
    points[:, [11, 23, 25], 3] = .1
    raw = points.reshape(-1, 132)
    before = raw.copy()
    sequence, quality = prepare_visible_side(raw)
    assert sequence.shape == (30, 6)
    assert quality['visible_side'] == 'right'
    assert quality['usable_frames'] == 60
    assert np.array_equal(raw, before)
    assert np.allclose(sequence.reshape(30, 3, 2)[:, 1], 0)


def test_occluded_coordinates_do_not_affect_representation():
    points = pose()
    points[:, [11, 23, 25], 3] = .1
    first, _ = prepare_visible_side(points.reshape(-1, 132))
    points[:, [11, 23, 25], :3] = 10
    second, _ = prepare_visible_side(points.reshape(-1, 132))
    assert np.array_equal(first, second)


def test_cannot_switch_legs_to_stitch_two_bad_tracks():
    points = pose()
    points[:30, [11, 23, 25], 3] = .1
    points[30:, [12, 24, 26], 3] = .1
    with pytest.raises(ValueError, match='Ningún lado'):
        prepare_visible_side(points.reshape(-1, 132))


def test_internal_occlusion_and_invalid_times_abstain():
    points = pose()
    points[25:33, [25, 26], 3] = .1
    with pytest.raises(ValueError):
        prepare_visible_side(points.reshape(-1, 132))
    with pytest.raises(ValueError, match='temporales'):
        prepare_visible_side(pose().reshape(-1, 132), np.zeros(60))


def test_selected_side_requires_in_frame_points():
    points = pose()
    points[:, [11, 12], 0] = 1.5
    with pytest.raises(ValueError):
        prepare_visible_side(points.reshape(-1, 132))
