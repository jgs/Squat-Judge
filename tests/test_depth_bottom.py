import numpy as np
import pytest

from depth_bottom import locate_bottom
from depth_bottom import bottom_features, predict_bottom


def trajectory():
    points = np.full((120, 33, 4), .5)
    points[:, :, 3] = .99
    hip = .45+.18*np.sin(np.linspace(0, np.pi, 120))
    points[:, [23, 24], 1] = hip[:, None]
    points[:, [11, 12], 1] = hip[:, None]-.3
    points[:, [25, 26], 0] = .7
    points[:, [25, 26], 1] = .6
    return points.reshape(-1, 132), np.arange(120)/30


def test_observed_bottom_is_at_hip_lowest_position_and_not_last_frame():
    raw, times = trajectory()
    bottom = locate_bottom(raw, times, [640, 480], 'left')
    assert abs(bottom['timestamp_seconds']-2) < .1
    assert bottom['support_frames'] == 5 and bottom['fully_observed_interior']
    assert bottom['competition_valid'] is None


def test_isolated_hip_spike_does_not_override_robust_bottom():
    raw, times = trajectory()
    points = raw.reshape(-1, 33, 4)
    points[10, 23, 1] = .99
    assert abs(locate_bottom(raw, times, [640, 480], 'left')['timestamp_seconds']-2) < .1


def test_absent_points_at_bottom_preserve_missing_tracking_uncertainty():
    raw, times = trajectory()
    raw.reshape(-1, 33, 4)[55:65, 23, 3] = 0
    bottom = locate_bottom(raw, times, [640, 480], 'left')
    assert not bottom['fully_observed_interior'] and bottom['interior_tracking_missing_frames'] == 10


def test_resizing_reflection_and_pixel_preserving_padding_preserve_event_and_geometry():
    raw, times = trajectory()
    first = locate_bottom(raw, times, [640, 480], 'left')
    padded = raw.copy().reshape(-1, 33, 4)
    padded[:, :, 0] = (padded[:, :, 0]*640+320)/1280
    other = locate_bottom(padded.reshape(-1, 132), times, [1280, 480], 'left')
    mirror = raw.copy().reshape(-1, 33, 4)
    mirror[:, :, 0] = 1-mirror[:, :, 0]
    reflected = locate_bottom(mirror.reshape(-1, 132), times, [640, 480], 'left')
    resized = locate_bottom(raw, times, [1280, 960], 'left')
    for result in (other, reflected, resized):
        assert result['timestamp_seconds'] == first['timestamp_seconds']
        assert np.isclose(result['joint_center_gap_thigh_ratio'], first['joint_center_gap_thigh_ratio'])


@pytest.mark.parametrize('size', [None, [0, 480], [True, 480]])
def test_invalid_dimensions_cannot_generate_a_bottom_marker(size):
    raw, times = trajectory()
    with pytest.raises(ValueError, match='dimensiones'):
        locate_bottom(raw, times, size, 'left')


def test_missing_side_or_discontinuous_time_does_not_silently_select_a_frame():
    raw, times = trajectory()
    with pytest.raises(ValueError, match='lado'):
        locate_bottom(raw, times, [640, 480], 'unknown')
    times[40] = times[39]
    with pytest.raises(ValueError, match='tiempos'):
        locate_bottom(raw, times, [640, 480], 'left')


def test_static_model_uses_only_the_located_bottom_and_verifies_its_weights(tmp_path):
    import json
    import hashlib
    raw, times = trajectory()
    bottom = locate_bottom(raw, times, [640, 480], 'left')
    path = tmp_path/'classifier.npz'
    np.savez(path, mean=np.zeros(6), scale=np.ones(6), coefficients=np.ones(6), intercept=np.array(0.))
    contract = dict(architecture='logistic_bottom_v1',
        features='median_5_frames_at_observed_hip_bottom_pixel_torso_normalized_6',
        model_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), threshold=.6, lower_threshold=.4)
    path.with_suffix('.contract.json').write_text(json.dumps(contract))
    first, _ = predict_bottom(raw, [640, 480], bottom, path)
    changed = raw.copy().reshape(-1, 33, 4)
    changed[:20, 11, 0] = .1
    second, _ = predict_bottom(changed.reshape(-1, 132), [640, 480], bottom, path)
    assert first == second
    assert bottom_features(raw, [640, 480], bottom).shape == (6,)
    path.write_bytes(b'changed')
    with pytest.raises(ValueError, match='contrato'):
        predict_bottom(raw, [640, 480], bottom, path)
