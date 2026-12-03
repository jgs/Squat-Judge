import numpy as np
import pytest

from depth_augmentation import participant_batch, temporal_warp


def test_time_warp_preserves_endpoints_order_and_shared_joint_timing():
    x = np.broadcast_to(np.arange(30, dtype=np.float32)[None, :, None], (4, 30, 6)).copy()
    y = temporal_warp(x, np.random.default_rng(13))
    np.testing.assert_array_equal(y[:, 0], x[:, 0])
    np.testing.assert_array_equal(y[:, -1], x[:, -1])
    assert np.all(np.diff(y, axis=1) > 0)
    np.testing.assert_array_equal(y[:, :, 0], y[:, :, 5])
    assert not np.array_equal(x, y)
    assert y.dtype == x.dtype


def test_augmentation_does_not_mutate_source_or_create_motion_in_static_pose():
    x = np.full((2, 30, 6), 2., dtype=np.float32)
    before = x.copy()
    np.testing.assert_array_equal(temporal_warp(x, np.random.default_rng(4)), before)
    np.testing.assert_array_equal(x, before)


def test_balancing_prevents_long_recording_from_dominating_person_selection():
    people = np.array(['one'] * 1000 + ['two'] + ['three'])
    cells = [np.arange(1001), np.array([1001])]
    rng = np.random.default_rng(99)
    batches = [participant_batch(cells, people, rng) for _ in range(200)]
    sampled = people[np.concatenate(batches)]
    assert (sampled == 'three').sum() == 3200
    assert 1400 < (sampled == 'two').sum() < 1800


def test_same_seed_reproduces_training_augmentation():
    x = np.arange(180, dtype=np.float32).reshape(1, 30, 6)
    np.testing.assert_array_equal(temporal_warp(x, np.random.default_rng(2)), temporal_warp(x, np.random.default_rng(2)))


def test_nonfinite_input_rejected():
    with pytest.raises(ValueError):
        temporal_warp(np.full((1, 30, 6), np.nan), np.random.default_rng(0))


def test_empty_source_class_cannot_be_sampled():
    with pytest.raises(ValueError):
        participant_batch([np.array([], dtype=int)], ['one'], np.random.default_rng(0))
