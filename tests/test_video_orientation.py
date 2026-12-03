import numpy as np
import pytest

from video_orientation import configure_orientation, rotation_degrees, upright_frame


@pytest.mark.parametrize('angle,k', [(0, 0), (90, -1), (180, -2), (270, -3), (-90, -3)])
def test_metadata_rotation_matches_upright_pixel_coordinates(angle, k):
    frame = np.arange(18).reshape(2, 3, 3)
    actual = upright_frame(frame, angle)
    assert np.array_equal(actual, np.rot90(frame, k=k))
    assert actual.flags.c_contiguous
    assert np.array_equal(frame, np.arange(18).reshape(2, 3, 3))


@pytest.mark.parametrize('angle', [float('nan'), float('inf'), 45, True, '90'])
def test_invalid_metadata_is_not_silently_ignored(angle):
    with pytest.raises(ValueError):
        rotation_degrees(angle)


def test_decoder_auto_rotation_disabled_to_avoid_double_rotation():
    import cv2

    class Capture:
        auto = 1

        def get(self, property_id):
            return 90 if property_id == cv2.CAP_PROP_ORIENTATION_META else self.auto

        def set(self, property_id, value):
            assert property_id == cv2.CAP_PROP_ORIENTATION_AUTO
            self.auto = value

    capture = Capture()
    assert configure_orientation(capture) == 90
    assert capture.auto == 0


def test_decoder_that_ignores_rotation_control_abstains():
    import cv2

    class Capture:
        def get(self, property_id):
            return 0 if property_id == cv2.CAP_PROP_ORIENTATION_META else 1

        def set(self, property_id, value):
            pass

    with pytest.raises(ValueError):
        configure_orientation(Capture())


def test_reader_rotates_frames_and_preserves_timestamps_and_cache(monkeypatch):
    import cv2
    from video_analysis import VideoFrames
    original = np.arange(18, dtype=np.uint8).reshape(2, 3, 3)

    class Capture:
        def __init__(self):
            self.position, self.auto = 0, 1

        def read(self):
            if self.position >= 2:
                return False, None
            self.position += 1
            return True, original.copy()

        def get(self, key):
            return {cv2.CAP_PROP_ORIENTATION_META: 90, cv2.CAP_PROP_ORIENTATION_AUTO: self.auto,
                    cv2.CAP_PROP_POS_MSEC: (self.position-1)*100,
                    cv2.CAP_PROP_POS_FRAMES: self.position}.get(key, 0)

        def set(self, key, value):
            if key == cv2.CAP_PROP_ORIENTATION_AUTO:
                self.auto = value
                return True
            return False

        def release(self):
            pass

    monkeypatch.setattr(cv2, 'VideoCapture', lambda path: Capture())
    reader = VideoFrames(b'fixture')
    try:
        actual = reader.frame(0)
        assert actual.shape == (3, 2, 3)
        assert np.array_equal(actual, np.rot90(original, -1))
        count = reader.decoded_frames
        assert np.array_equal(reader.frame(0), actual)
        assert count == reader.decoded_frames
        assert reader.times == [0, .1]
    finally:
        reader.close()
