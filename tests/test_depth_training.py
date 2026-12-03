import numpy as np
import pytest

from depth_training import classification_metrics, load_dataset, prepare_sequence, split_records


def clip(frames=60):
    points = np.zeros((frames, 33, 4))
    points[:, :, :2] = .5
    points[:, :, 3] = .99
    points[:, 25:27, 1] = .8
    points[:, 23:25, 1] = .6 + .1 * np.sin(np.linspace(0, np.pi, frames))[:, None]
    return points.reshape(frames, 132)


def test_same_preparation_preserves_input_and_centers_xyz():
    raw = clip()
    before = raw.copy()
    sequence, quality = prepare_sequence(raw)
    assert sequence.shape == (30, 51)
    assert quality['usable_frames'] == 60
    assert np.array_equal(raw, before)
    assert np.allclose(sequence.reshape(30, 17, 3)[:, [11, 12]], 0)


def test_real_timestamps_used_for_video_resampling():
    raw = clip()
    first, _ = prepare_sequence(raw)
    second, quality = prepare_sequence(raw, np.arange(60, dtype=float) ** 2)
    assert quality['time_source'] == 'video_timestamps'
    assert not np.allclose(first, second)
    with pytest.raises(ValueError, match='temporales'):
        prepare_sequence(raw, np.zeros(60))


def test_occlusion_and_short_sequences_abstain():
    with pytest.raises(ValueError):
        prepare_sequence(clip(20))
    raw = clip().reshape(60, 33, 4)
    raw[20:40, 25, 3] = .1
    with pytest.raises(ValueError, match='Seguimiento'):
        prepare_sequence(raw.reshape(60, 132))
    raw = clip().reshape(60, 33, 4)
    raw[25:33, 25, 3] = .1
    with pytest.raises(ValueError, match='prolongada'):
        prepare_sequence(raw.reshape(60, 132))


def test_missing_initial_frame_is_not_a_pose():
    raw = clip()
    raw[0] = 0
    _, quality = prepare_sequence(raw)
    assert quality['usable_frames'] == 59


def test_split_keeps_paired_ids_together_and_is_reproducible():
    records = [{'group': str(i), 'label': label, 'sha256': f'{i}-{label}'} for i in range(30) for label in (0, 1)]
    parts = split_records(records)
    assert parts == split_records(records)
    group_sets = [{r['group'] for r in rows} for rows in parts.values()]
    assert not group_sets[0] & group_sets[1]
    assert not group_sets[0] & group_sets[2]
    assert not group_sets[1] & group_sets[2]
    for rows in parts.values():
        assert len(rows) == 2 * len({r['group'] for r in rows})


def test_duplicate_clips_and_insufficient_data_block_training():
    with pytest.raises(ValueError, match='duplicados'):
        split_records([{'group': str(i), 'sha256': 'same'} for i in range(12)])
    with pytest.raises(ValueError, match='insuficientes'):
        split_records([{'group': str(i), 'sha256': str(i)} for i in range(3)])


def test_metrics_count_false_accepts_without_inverting_classes():
    result = classification_metrics([0, 0, 1, 1], [.1, .8, .3, .9])
    assert result['false_accept'] == 1
    assert result['false_reject'] == 1
    assert result['accuracy'] == .5
    with pytest.raises(ValueError):
        classification_metrics([0], [float('nan')])


def test_files_are_sorted_numerically_and_missing_frames_are_rejected(tmp_path):
    raw = clip(30)
    for category in ('Invalid', 'Valid'):
        folder = tmp_path / category / '0'
        folder.mkdir(parents=True)
        for i, frame in enumerate(raw):
            np.save(folder / f'{i}.npy', frame)
    records, rejected = load_dataset(tmp_path)
    assert len(records) == 2 and not rejected
    assert np.allclose(records[0]['sequence'], prepare_sequence(raw)[0])
    (tmp_path / 'Valid/0/10.npy').rename(tmp_path / 'Valid/0/40.npy')
    records, rejected = load_dataset(tmp_path)
    assert len(records) == 1
    assert 'ausentes' in rejected[0]['reason']
