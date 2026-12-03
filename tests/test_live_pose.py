import pytest
from fastapi.testclient import TestClient

import live_pose
import server


def test_live_defaults_to_yolo_and_bottom_remains_holistic():
    assert live_pose.detector.kind == 'yolo'
    assert live_pose.bottom_detector.kind == 'holistic'


def test_nested_duplicate_boxes_do_not_pause_a_single_athlete():
    a = [[.5,.5,.9] for _ in range(17)]
    b = [[.51,.5,.9] for _ in range(17)]
    assert live_pose.count_distinct_people([[.1,.1,.9,.9],[.3,.2,.8,.9]],[a,b],[.8,.7]) == 1
    far = [[.75,.5,.9] for _ in range(17)]
    assert live_pose.count_distinct_people([[.1,.1,.9,.9],[.3,.2,.8,.9]],[a,far],[.8,.7]) == 2


def test_coco_mapping_preserves_actual_points_and_keeps_missing_joints_invisible():
    points = [[.1+i*.03, .2+i*.02, .8] for i in range(17)]
    mapped = live_pose.map_yolo_landmarks(points)
    assert len(mapped) == 33
    for target, source in ((11,5),(12,6),(23,11),(24,12),(25,13),(26,14),(27,15),(28,16)):
        assert mapped[target] == [points[source][0], points[source][1], 0, .8]
    assert mapped[29] == [0,0,0,0] and mapped[31] == [0,0,0,0]
    points[11] = [float('nan'), .5, .99]
    assert live_pose.map_yolo_landmarks(points)[23] == [0,0,0,0]
    with pytest.raises(ValueError):
        live_pose.map_yolo_landmarks(points[:16])


def test_invalid_frames_do_not_launch_process(monkeypatch):
    detector = live_pose.LivePose()
    monkeypatch.setattr(detector, '_start', lambda: pytest.fail('Must not start'))
    for content in (b'', b'not a JPEG', b'\xff\xd8' + b'x'*live_pose.MAX_FRAME):
        with pytest.raises(ValueError):
            detector.infer(content)


def test_busy_detector_does_not_queue_frames():
    detector = live_pose.LivePose()
    detector.lock.acquire()
    try:
        with pytest.raises(BlockingIOError):
            detector.infer(b'\xff\xd8test')
    finally:
        detector.lock.release()


def test_live_route_size_limit_and_error_codes(monkeypatch):
    calls = []

    def infer(content):
        calls.append(content)
        return dict(landmarks=[], retained_frame=False, competition_valid=None)

    monkeypatch.setattr(server.live_detector, 'infer', infer)
    client = TestClient(server.create_app())
    result = client.post('/api/live/pose', files={'file': ('frame.jpg', b'\xff\xd8test', 'image/jpeg')})
    assert result.status_code == 200 and result.json()['retained_frame'] is False
    assert len(calls) == 1
    assert client.post('/api/live/pose', files={'file': ('huge.jpg', b'x'*(live_pose.MAX_FRAME+1))}).status_code == 413
    assert len(calls) == 1

    def busy(content):
        raise BlockingIOError('Ocupado')

    monkeypatch.setattr(server.live_detector, 'infer', busy)
    assert client.post('/api/live/pose', files={'file': ('frame.jpg', b'\xff\xd8test')}).status_code == 409

    def missing(content):
        raise RuntimeError('Detector no disponible')

    monkeypatch.setattr(server.live_detector, 'infer', missing)
    assert client.post('/api/live/pose', files={'file': ('frame.jpg', b'\xff\xd8test')}).status_code == 503
