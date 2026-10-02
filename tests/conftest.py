import cv2
import numpy as np
import pytest


@pytest.fixture
def video_bytes(tmp_path):
    path = tmp_path / 'cache.mp4'
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*'mp4v'), 10, (64, 64))
    for i in range(10):
        writer.write(np.full((64, 64, 3), i*20, dtype=np.uint8))
    writer.release()
    return path.read_bytes()
