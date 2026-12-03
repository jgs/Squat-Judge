"""Paired, CPU-only pose benchmark. No keypoint truth or depth accuracy claim."""
import argparse
import hashlib
import json
import os
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
CACHE = ROOT / 'data/runtime/pose-compare-20261108'
sys.path.insert(0, str(ROOT))


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False), encoding='utf-8')


def prepare():
    import cv2
    import numpy as np
    from video_orientation import configure_orientation, upright_frame
    from depth_bottom import locate_bottom
    CACHE.mkdir(parents=True, exist_ok=True)
    reference = ROOT / 'output/atletas-nuevos-20261023/referencia-pedro-20261026.json'
    rows = json.loads(reference.read_text())['rows']
    cases = []
    for i, row in enumerate(rows):
        source = ROOT / row['file']
        assert hashlib.sha256(source.read_bytes()).hexdigest() == row['source_sha256']
        with np.load(ROOT / row['pose'], allow_pickle=False) as archive:
            raw, ts = archive['raw'].reshape(-1, 33, 4), archive['timestamps']
            meta = json.loads(str(archive['metadata']))
        sums = [raw[:, ids, 3].mean() for ids in ([11,23,25], [12,24,26])]
        side = 'left' if sums[0] >= sums[1] else 'right'
        try:
            bottom = locate_bottom(raw.reshape(-1,132), ts, meta['upright_size'], side)['timestamp_seconds']
        except ValueError:
            bottom = None
        cap = cv2.VideoCapture(str(source))
        angle = configure_orientation(cap)
        samples = []
        try:
            for j, seconds in enumerate(np.arange(row['start'], row['end']-.015, .1)):
                cap.set(cv2.CAP_PROP_POS_MSEC, float(seconds)*1000)
                ok, frame = cap.read()
                if not ok:
                    raise ValueError(f'Cannot decode {source.name} at {seconds}')
                frame = upright_frame(frame, angle)
                height, width = frame.shape[:2]
                scale = min(1,640/max(width,height))
                frame = cv2.resize(frame, (round(width*scale), round(height*scale)))
                path = CACHE / f'{i:02d}-{j:03d}.jpg'
                ok, jpeg = cv2.imencode('.jpg',frame,[cv2.IMWRITE_JPEG_QUALITY,75])
                assert ok
                path.write_bytes(jpeg.tobytes())
                samples.append(dict(file=str(path.relative_to(ROOT)), seconds=float(seconds),
                                    width=frame.shape[1],height=frame.shape[0],sha256=hashlib.sha256(jpeg).hexdigest()))
        finally:
            cap.release()
        cases.append(dict(case_id=row['case_id'], source=row['file'], source_sha256=row['source_sha256'],
                          identity_group=row['source_identity_group'], reviewer_label=row['reviewer_label'],
                          start=row['start'],end=row['end'], reference_side=side, reference_bottom=bottom, frames=samples))
    manifest = dict(protocol='paired_pose_cpu_v1', date='2026-11-08', sample_hz=10,
                    inputs='Same decoded upright JPEG75 images; maximum side 640; no upscaling.',
                    source_reference_sha256=hashlib.sha256(reference.read_bytes()).hexdigest(),
                    scope='Seen development intervals, not independent subjects or annotated keypoint accuracy.',cases=cases)
    dump(OUT/'manifest.json',manifest)
    print(json.dumps(dict(cases=len(cases),frames=sum(len(c['frames']) for c in cases))),flush=True)


def run(mode):
    (CACHE/'ultralytics-config').mkdir(parents=True,exist_ok=True)
    os.environ['YOLO_CONFIG_DIR'] = str(CACHE/'ultralytics-config')
    os.environ['YOLO_AUTOINSTALL'] = 'false'
    os.environ['OMP_NUM_THREADS'] = '8'
    os.environ['OPENBLAS_NUM_THREADS'] = '8'
    if mode.startswith('mp_'):
        sys.path.insert(0,str(ROOT/'data/runtime/mediapipe'))
        sys.modules['tensorflow'] = None
    import cv2
    import numpy as np
    cv2.setNumThreads(1)
    manifest = json.loads((OUT/'manifest.json').read_text())
    setup = time.perf_counter()
    model = None
    if mode.startswith('mp_'):
        import mediapipe as mp
        assert mp.__version__ == '0.10.21'
        version = mp.__version__
        model_path = None
    else:
        import torch
        import ultralytics
        from ultralytics import YOLO
        torch.set_num_threads(8)
        torch.set_num_interop_threads(1)
        model_path = ROOT/('yolov8n-pose.pt' if mode == 'yolo8n' else 'data/models/pose-comparison-20261108/yolo26n-pose.pt')
        model = YOLO(str(model_path), task='pose')
        version = ultralytics.__version__
    initialization = time.perf_counter()-setup
    results = []
    for case in manifest['cases']:
        # Reset video tracking at every source boundary; no identity/state leakage.
        if mode.startswith('mp_'):
            factory = mp.solutions.holistic.Holistic if mode == 'mp_holistic_static' else mp.solutions.pose.Pose
            model = factory(static_image_mode=mode!='mp_pose_video',model_complexity=1,
                            min_detection_confidence=.6,min_tracking_confidence=.5)
        outputs = []
        try:
            for frame in case['frames']:
                image = cv2.imread(str(ROOT/frame['file']))
                assert image is not None
                start = time.perf_counter()
                if mode.startswith('mp_'):
                    prediction = model.process(cv2.cvtColor(image,cv2.COLOR_BGR2RGB))
                    points = [[p.x,p.y,p.z,p.visibility] for p in prediction.pose_landmarks.landmark] if prediction.pose_landmarks else []
                    people = int(bool(points))
                    box_score = None
                else:
                    prediction = model.predict(image, imgsz=640, device='cpu', conf=.25, verbose=False, save=False)[0]
                    people = len(prediction.boxes)
                    points, box_score = [], None
                    if people:
                        # Deterministic single-athlete policy: highest person confidence.
                        index = int(prediction.boxes.conf.argmax())
                        xy = prediction.keypoints.xyn[index].cpu().numpy()
                        confidence = prediction.keypoints.conf[index].cpu().numpy()
                        points = np.column_stack([xy, np.zeros(len(xy)), confidence]).tolist()
                        box_score = float(prediction.boxes.conf[index])
                elapsed = (time.perf_counter()-start)*1000
                outputs.append(dict(seconds=frame['seconds'],ms=elapsed,landmarks=points,people=people,box_score=box_score))
        finally:
            if mode.startswith('mp_'):
                model.close()
        results.append(dict(case_id=case['case_id'],frames=outputs))
        print(mode,case['case_id'],len(outputs),flush=True)
    dump(OUT/f'{mode}.json',dict(mode=mode,package_version=version,python=sys.version,platform=platform.platform(),
                               cpu=platform.processor(),cpu_only=True,cv_threads=1,torch_threads=8 if not mode.startswith('mp_') else None,
                               initialization_seconds=initialization,model_sha256=hashlib.sha256(model_path.read_bytes()).hexdigest() if model_path else None,
                               scope='Inference wall time includes model preprocess/postprocess; excludes common JPEG decode and network/UI. First frame per clip reported separately.',cases=results))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=['prepare','mp_pose_static','mp_holistic_static','mp_pose_video','yolo8n','yolo26n'])
    args = parser.parse_args()
    if args.mode == 'prepare':
        prepare()
    else:
        run(args.mode)
