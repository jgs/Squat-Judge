import cv2
import numpy as np
import pytest

from video_analysis import VideoFrames, inspect_video


def test_index_once_cache_reuses_frames_and_keeps_copies_private(video_bytes):
    reader = VideoFrames(video_bytes, max_cache_bytes=2*64*64*3)
    path = reader.path
    try:
        assert reader.decoded_frames == 10
        assert reader.times == pytest.approx([i/10 for i in range(10)])
        first = reader.frame(5)
        assert reader.decoded_frames == 11
        first[:] = 0
        assert reader.frame(5).mean() > 80
        assert reader.decoded_frames == 11
        reader.frame(6)
        reader.frame(5)
        reader.frame(7)
        assert list(reader.cache) == [5, 7]
        assert reader.cache_bytes <= reader.max_cache_bytes
        assert reader.decoded_frames == 13
        assert path.exists()
    finally:
        reader.close()
    assert not path.exists()
    assert reader.cache_bytes == 0
    reader.close()
    with pytest.raises(ValueError, match='cerrado'):
        reader.frame(5)


def test_consecutive_reads_skip_seeking_and_match_random_access(video_bytes, monkeypatch):
    forward, random = VideoFrames(video_bytes, max_cache_bytes=1), VideoFrames(video_bytes, max_cache_bytes=1)
    try:
        forward.frame(2)
        seeks = []
        capture = forward.capture
        monkeypatch.setattr(forward, 'capture', type('Spy', (), {
            'set': lambda self, *a: seeks.append(a) or capture.set(*a), 'read': lambda self: capture.read(),
            'get': lambda self, *a: capture.get(*a), 'release': lambda self: capture.release()})())
        consecutive = [forward.frame(index) for index in range(3, 8)]
        assert seeks == []  # del 3 al 7 se lee seguido, sin buscar
        for index, frame in zip(range(3, 8), consecutive):
            assert np.array_equal(frame, random.frame(index))
        assert np.array_equal(forward.frame(4), random.frame(4))  # volver atrás sí busca, con el mismo resultado
        assert len(seeks) == 1
    finally:
        forward.close()
        random.close()


def test_oversized_frame_not_cached_and_invalid_indices_rejected(video_bytes):
    reader = VideoFrames(video_bytes, max_cache_bytes=1)
    try:
        assert reader.frame(0).shape == (64, 64, 3)
        assert not reader.cache
        assert reader.cache_bytes == 0
        for index in (-1, 10, True, .5):
            with pytest.raises(ValueError):
                reader.frame(index)
    finally:
        reader.close()


@pytest.mark.parametrize('seek', ['unsupported', 'wrong_time'])
def test_sequential_fallback_preserves_variable_timestamps(monkeypatch, seek):
    times = [0, .04, .11, .19]

    class Capture:
        def __init__(self):
            self.position = 0
            self.sought = False

        def read(self):
            if self.position == len(times):
                return False, None
            self.position += 1
            return True, np.full((2, 2, 3), self.position, dtype=np.uint8)

        def get(self, prop):
            if prop in (cv2.CAP_PROP_ORIENTATION_META, cv2.CAP_PROP_ORIENTATION_AUTO):
                return 0
            if prop == cv2.CAP_PROP_POS_FRAMES:
                return self.position
            return (times[self.position-1] + (.01 if self.sought else 0))*1000

        def set(self, prop, index):
            if prop == cv2.CAP_PROP_ORIENTATION_AUTO:
                return True
            self.position = index
            self.sought = True
            return seek != 'unsupported'

        def release(self):
            pass

    monkeypatch.setattr(cv2, 'VideoCapture', lambda path: Capture())
    reader = VideoFrames(b'fixture')
    try:
        assert reader.times == times
        assert reader.frame(2)[0, 0, 0] == 3
        count = reader.decoded_frames
        reader.frame(2)
        assert reader.decoded_frames == count
        assert reader.times == times
    finally:
        reader.close()


def test_real_decoded_timestamps_and_frame(tmp_path):
    path = tmp_path / 'fixture.mp4'
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'mp4v'), 10, (64, 64))
    for i in range(10):
        writer.write(np.full((64, 64, 3), i*20, dtype=np.uint8))
    writer.release()
    times, frame = inspect_video(path.read_bytes(), 5)
    assert times == pytest.approx([i/10 for i in range(10)])
    assert frame.shape == (64, 64, 3)


def test_undecodable_video():
    with pytest.raises(ValueError):
        inspect_video(b'archivo no valido')


def test_missing_temporal_calibration(monkeypatch):
    class Capture:
        def read(self):
            return True, np.zeros((2, 2, 3), dtype=np.uint8)

        def get(self, key):
            return 0

        def set(self, key, value):
            return True

        def release(self):
            pass

    monkeypatch.setattr(cv2, 'VideoCapture', lambda path: Capture())
    with pytest.raises(ValueError, match='temporales'):
        inspect_video(b'contenido')
