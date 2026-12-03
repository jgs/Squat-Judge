import cv2
import numpy as np
import pytest

from bar_tracking import track_bar


class Frames:
    def __init__(self, images, times=None):
        self.images = images
        self.times = times if times is not None else [i*.1 for i in range(len(images))]

    def frame(self, index):
        return self.images[index].copy()


def moving_texture(count=8):
    patch = np.random.default_rng(17).integers(0, 256, (21, 21, 3), dtype=np.uint8)
    images = []
    for i in range(count):
        image = np.full((100, 120, 3), 30, np.uint8)
        image[30+i*2:51+i*2, 40+i:61+i] = patch
        images.append(image)
    return images


def test_tracks_translation_without_certifying_points():
    result = track_bar(Frames(moving_texture()), 0, 7, 50, 40)
    assert result['stopped_frame'] is None
    assert [(p['x'], p['y']) for p in result['points']] == [(50+i, 40+i*2) for i in range(8)]
    assert all(p['valid'] is False for p in result['points'])
    assert result['elapsed_ms'] >= 0


def test_abstains_at_occlusion_without_inventing_continuation():
    images = moving_texture()
    images[3][:] = 30
    result = track_bar(Frames(images), 0, 7, 50, 40)
    assert result['stopped_frame'] == 3
    assert [p['frame'] for p in result['points']] == [0, 1, 2]


def test_repeated_texture_is_ambiguous():
    images = moving_texture(2)
    images[1][32:53, 63:84] = images[0][30:51, 40:61]
    assert track_bar(Frames(images), 0, 1, 50, 40)['stopped_frame'] == 1


@pytest.mark.parametrize('x,y', [(0, 0), (120, 50), (float('nan'), 40), (float('inf'), 40)])
def test_rejects_edge_or_invalid_seed(x, y):
    with pytest.raises(ValueError):
        track_bar(Frames(moving_texture()), 0, 7, x, y)


def test_rejects_blank_seed():
    with pytest.raises(ValueError, match='textura'):
        track_bar(Frames([np.zeros((100, 120, 3), np.uint8)]*2), 0, 1, 50, 40)


@pytest.mark.parametrize('start,end', [(0, 0), (-1, 2), (0, 8), (3, 2)])
def test_rejects_bad_interval(start, end):
    with pytest.raises(ValueError):
        track_bar(Frames(moving_texture()), start, end, 50, 40)


def test_limits_actual_duration_not_assumed_fps():
    with pytest.raises(ValueError, match='10 segundos'):
        track_bar(Frames(moving_texture(2), [0, 10.1]), 0, 1, 50, 40)


def test_rescaled_coordinates_remain_in_original_pixels():
    images = [cv2.resize(image, (1200, 1000), interpolation=cv2.INTER_NEAREST) for image in moving_texture(3)]
    result = track_bar(Frames(images), 0, 2, 500, 400)
    assert result['stopped_frame'] is None
    assert result['points'][-1]['x'] == pytest.approx(520, abs=3)
    assert result['points'][-1]['y'] == pytest.approx(440, abs=3)


def fading_texture(count=14):
    rng = np.random.default_rng(23)
    first, last = (rng.integers(0, 256, (21, 21, 3)).astype(float) for _ in range(2))
    images = []
    for i in range(count):
        image = np.full((100, 120, 3), 30, np.uint8)
        mix = .75*i/(count-1)
        image[30+i*2:51+i*2, 40+i:61+i] = ((1-mix)*first+mix*last).astype(np.uint8)
        images.append(image)
    return images


def test_follows_gradual_appearance_change_and_reports_renewed_reference():
    result = track_bar(Frames(fading_texture()), 0, 13, 50, 40)
    assert result['stopped_frame'] is None
    assert [(p['x'], p['y']) for p in result['points']] == [(50+i, 40+i*2) for i in range(14)]
    assert result['renewals'] >= 1 and 'cambios de aspecto' in result['reason']
    assert min(p['correlation'] for p in result['points'][1:]) >= .6


def test_abrupt_change_still_stops_even_after_gradual_change():
    images = fading_texture()
    images[9][:] = 30
    result = track_bar(Frames(images), 0, 13, 50, 40)
    assert result['stopped_frame'] == 9 and result['points'][-1]['frame'] == 8


def test_straight_edge_uses_a_larger_patch_instead_of_sliding_along_it():
    images = []
    for i in range(6):
        image = np.full((160, 200, 3), 30, np.uint8)
        image[60+i*2:66+i*2, 40:140] = 220  # manguito horizontal
        image[48+i*2:78+i*2, 136:142] = 220  # tope en su extremo
        images.append(image)
    result = track_bar(Frames(images), 0, 5, 126, 63)
    assert result['template_radius'] > 10 and result['stopped_frame'] is None
    assert [(p['x'], p['y']) for p in result['points']] == [(126, 63+i*2) for i in range(6)]
