import zipfile

import numpy as np
import pytest

from squat35_dataset import parse_pose_csv, partition, read_archive
from train_squat35 import outcomes


def csv_pose(frames=None):
    frames = np.arange(30) if frames is None else frames
    header = ['Frame'] + [f'{axis}_{joint}' for joint in range(33) for axis in ('x', 'y', 'z', 'v')]
    return ('\ufeff' + ','.join(header) + '\r\r\n' + '\r\r\n'.join(','.join(map(str, [frame] + [.5, .5, 0., .9] * 33)) for frame in frames)).encode('utf-8')


def test_csv_validates_frames_and_visibility():
    raw, frames = parse_pose_csv(csv_pose())
    assert raw.shape == (30, 132)
    assert np.array_equal(frames, np.arange(30))
    with pytest.raises(ValueError, match='no crecientes'):
        parse_pose_csv(csv_pose(np.zeros(30)))
    with pytest.raises(ValueError, match='Visibilidad'):
        parse_pose_csv(csv_pose().replace(b'0.9', b'1.2'))


def test_archive_uses_entry_label_and_never_unpacks_paths(tmp_path):
    path = tmp_path/'source.zip'
    with zipfile.ZipFile(path, 'w') as archive:
        archive.writestr('00_Standard/p01_Standard_01.csv', csv_pose())
        archive.writestr('01_Err_Shallow/p06_Shallow_01.csv', csv_pose(np.arange(1, 31)))
        archive.writestr('../../escape.csv', 'ignored')
        archive.writestr('02_Err_GoodMorning/p01_GM_01.csv', 'other error')
    records, ignored = read_archive(path)
    assert [r['label'] for r in records] == [1, 0]
    assert [r['split'] for r in records] == ['train', 'test']
    assert len(ignored) == 2
    assert not (tmp_path/'escape.csv').exists()


def test_conflicting_duplicates_fail_and_subject_partition_is_fixed(tmp_path):
    path = tmp_path/'source.zip'
    with zipfile.ZipFile(path, 'w') as archive:
        archive.writestr('00_Standard/p01_Standard_01.csv', csv_pose())
        archive.writestr('01_Err_Shallow/p06_Shallow_01.csv', csv_pose())
    with pytest.raises(ValueError, match='duplicado'):
        read_archive(path)
    assert [partition(p) for p in ['p01', 'p05', 'p06', 'p25']] == ['train', 'validation', 'test', 'test']
    with pytest.raises(ValueError):
        partition('../p01')


def test_report_preserves_abstentions_and_false_acceptances():
    metrics = outcomes(np.array([1, 1, 0, 0, 1]), np.array([.7, .5, .3, .8, .2]), .6)
    assert metrics['n'] == 5
    assert (metrics['correct'], metrics['errors'], metrics['uncertain']) == (2, 2, 1)
    assert metrics['false_accepts'] == metrics['false_rejects'] == 1
