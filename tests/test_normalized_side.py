import numpy as np
import pytest

from normalized_side import normalize_visible_sequence, prepare_normalized_side


def pose(frames=60):
    points = np.zeros((frames, 33, 4))
    points[:, :, :2], points[:, :, 3] = .5, .99
    points[:, [11, 12], 1] = .2
    points[:, [23, 24], 1] = .6 + .1 * np.sin(np.linspace(0, np.pi, frames))[:, None]
    points[:, [25, 26], 1] = .8
    return points


def test_uniform_framing_scale_and_translation_preserve_representation():
    original = pose()
    before = original.copy()
    first, _ = prepare_normalized_side(original.reshape(-1, 132))
    transformed = original.copy()
    transformed[:, :, :2] = (transformed[:, :, :2] - .5) * .65 + .45
    second, _ = prepare_normalized_side(transformed.reshape(-1, 132))
    assert np.allclose(first, second, atol=1e-6)
    assert np.array_equal(original, before)


def test_normalization_preserves_relative_hip_knee_depth_and_time():
    points = pose()
    sequence, quality = prepare_normalized_side(points.reshape(-1, 132), np.arange(60, dtype=float)**2)
    assert sequence.shape == (30, 6)
    assert quality['scale_normalized'] and quality['time_source'] == 'video_timestamps'
    assert np.all(sequence[:, 5] > 0)
    changed = points.copy()
    changed[:, [25, 26], 1] = .5
    deeper, _ = prepare_normalized_side(changed.reshape(-1, 132))
    assert np.all(deeper[:, 5] < 0)


def test_degenerate_uncentered_and_nonfinite_sequences_are_rejected():
    for sequence in (np.zeros((30, 6)), np.full((30, 6), np.nan), np.ones((30, 6))):
        with pytest.raises(ValueError):
            normalize_visible_sequence(sequence)


def test_occluded_side_is_not_reconstructed_or_switched():
    points = pose()
    points[:30, [11, 23, 25], 3] = .1
    points[30:, [12, 24, 26], 3] = .1
    with pytest.raises(ValueError, match='Ningún lado'):
        prepare_normalized_side(points.reshape(-1, 132))
