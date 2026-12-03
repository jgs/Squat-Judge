import numpy as np
import pytest

from depth_motion_quality import repetition_motion_quality


def motion():
    values = np.zeros((30, 3, 2))
    values[:, 0, 1] = -.4
    values[:, 2, 0] = .25
    values[:, 2, 1] = .5 - .5*np.sin(np.linspace(0, np.pi, 30))
    return values.reshape(30, 6)


def test_complete_excursion_does_not_depend_on_zoom_or_horizontal_mirror():
    values = motion()
    first = repetition_motion_quality(values)
    mirrored = values.copy().reshape(30, 3, 2)
    mirrored[:, :, 0] *= -1
    other = repetition_motion_quality(mirrored.reshape(30, 6)*.3)
    assert first['temporal_motion_checked'] and other['temporal_motion_checked']
    assert np.isclose(first['descent_projection_change'], other['descent_projection_change'])


def test_still_pose_and_descent_without_recovery_are_not_complete_repetitions():
    values = motion()
    with pytest.raises(ValueError, match='bajada'):
        repetition_motion_quality(np.repeat(values[[0]], 30, axis=0))
    descent = values.copy().reshape(30, 3, 2)
    descent[:, 2, 1] = np.linspace(.5, 0, 30)
    with pytest.raises(ValueError, match='recuperación'):
        repetition_motion_quality(descent.reshape(30, 6))


def test_noisy_single_frame_cannot_replace_a_complete_excursion():
    values = np.repeat(motion()[[0]], 30, axis=0)
    values[15, 5] = 0
    with pytest.raises(ValueError):
        repetition_motion_quality(values)
