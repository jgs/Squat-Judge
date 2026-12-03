import numpy as np
import pytest

from depth_tracking_quality import tracking_geometry_quality


def trajectory():
    points = np.full((60, 33, 4), .5)
    points[:, :, 3] = .99
    points[:, [11, 12], 1] = .2
    points[:, [23, 24], 1] = .6
    points[:, [25, 26], 0] = .75
    points[:, [25, 26], 1] = .8 - .15*np.sin(np.linspace(0, np.pi, 60))[:, None]
    return points.reshape(60, 132), np.arange(60)/30


def test_good_motion_survives_resize_mirror_and_padding_with_correct_dimensions():
    raw, times = trajectory()
    first = tracking_geometry_quality(raw, times, [640, 480], 'left')
    tracking_geometry_quality(raw, times, [1280, 960], 'left')
    reflected = raw.copy().reshape(-1, 33, 4)
    reflected[:, :, 0] = 1-reflected[:, :, 0]
    tracking_geometry_quality(reflected.reshape(-1, 132), times, [640, 480], 'left')
    padded = raw.copy().reshape(-1, 33, 4)
    padded[:, :, 0] = (padded[:, :, 0]*640+320)/1280
    other = tracking_geometry_quality(padded.reshape(-1, 132), times, [1280, 480], 'left')
    assert first['tracking_geometry_checked'] and other['tracking_geometry_checked']
    for limb in ('torso', 'thigh'):
        assert np.isclose(first['tracking_limb_diagnostics'][limb]['minimum_ratio'],
                          other['tracking_limb_diagnostics'][limb]['minimum_ratio'])


@pytest.mark.parametrize('joint', [11, 25])
def test_sustained_confident_collapse_is_rejected_even_when_visibility_is_high(joint):
    raw, times = trajectory()
    points = raw.reshape(-1, 33, 4)
    points[25:31, joint, :2] = points[25:31, 23, :2] + .005
    with pytest.raises(ValueError, match='poco fiable'):
        tracking_geometry_quality(raw, times, [640, 480], 'left')


def test_one_frame_glitch_does_not_trigger_sustained_collapse():
    raw, times = trajectory()
    points = raw.reshape(-1, 33, 4)
    points[25, 11, :2] = points[25, 23, :2] + .005
    assert tracking_geometry_quality(raw, times, [640, 480], 'left')['tracking_geometry_checked']


def test_short_collapse_inside_five_frames_used_for_depth_is_rejected():
    raw, times = trajectory()
    points = raw.reshape(-1, 33, 4)
    points[28:30, 25, :2] = points[28:30, 23, :2] + .005
    assert tracking_geometry_quality(raw, times, [640, 480], 'left')['tracking_geometry_checked']
    with pytest.raises(ValueError, match='poco fiable en el fondo'):
        tracking_geometry_quality(raw, times, [640, 480], 'left', bottom_index=30)
    assert tracking_geometry_quality(raw, times, [640, 480], 'left', bottom_index=40)['tracking_geometry_checked']


def test_bad_points_on_hidden_side_do_not_reject_the_selected_visible_side():
    raw, times = trajectory()
    points = raw.reshape(-1, 33, 4)
    points[25:31, 12, :2] = points[25:31, 24, :2]
    assert tracking_geometry_quality(raw, times, [640, 480], 'left')['tracking_geometry_checked']


def test_time_gap_does_not_join_separate_short_glitches_into_a_persistent_event():
    raw, times = trajectory()
    points = raw.reshape(-1, 33, 4)
    points[25:27, 11, :2] = points[25:27, 23, :2]+.005
    times[26:] += 1
    assert tracking_geometry_quality(raw, times, [640, 480], 'left')['tracking_geometry_checked']


@pytest.mark.parametrize('size', [None, [0, 480], [True, 480], [float('nan'), 480], [640]])
def test_missing_or_invalid_dimensions_do_not_silently_skip_geometry_check(size):
    raw, times = trajectory()
    with pytest.raises(ValueError, match='dimensiones'):
        tracking_geometry_quality(raw, times, size, 'left')
