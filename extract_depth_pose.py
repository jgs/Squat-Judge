"""Extraer MediaPipe en proceso aislado, sin importar TensorFlow."""
import argparse
import math
import sys
from pathlib import Path

from video_orientation import configure_orientation, upright_frame

# MediaPipe 0.10.21 necesita protobuf 4; TensorFlow 2.21 necesita una versión
# posterior. No se cambian las dependencias globales ni se comparten procesos.
runtime = Path(__file__).resolve().parent / 'data/runtime/mediapipe'
if runtime.is_dir():
    sys.path.insert(0, str(runtime))
sys.modules['tensorflow'] = None


def extract(video, start, end, roi=None, detector_kind='holistic'):
    if detector_kind == 'rehab26_pose':
        matched_runtime = Path(__file__).resolve().parent / 'data/runtime/mediapipe-0.10.20'
        if not matched_runtime.is_dir():
            raise ValueError('Falta el detector aislado MediaPipe 0.10.20 del contrato REHAB26.')
        sys.path.insert(0, str(matched_runtime))
    import cv2
    import mediapipe as mp
    import numpy as np
    required = '0.10.20' if detector_kind == 'rehab26_pose' else '0.10.21'
    if mp.__version__ != required:
        raise ValueError(f'Se requiere MediaPipe {required} para este experimento.')
    capture = cv2.VideoCapture(video)
    raw, times = [], []
    metadata = {'extractor_protocol_version': 2, 'opencv_version': cv2.__version__,
                'mediapipe_version': mp.__version__, 'orientation_applied': True, 'detector': detector_kind}
    try:
        if not capture.isOpened():
            raise ValueError('No se pudo abrir el vídeo.')
        angle = configure_orientation(capture)
        metadata['rotation_degrees'] = angle
        factory = mp.solutions.pose.Pose if detector_kind == 'rehab26_pose' else mp.solutions.holistic.Holistic
        with factory(model_complexity=1, min_detection_confidence=.5, min_tracking_confidence=.5) as detector:
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                seconds = capture.get(cv2.CAP_PROP_POS_MSEC) / 1000
                if seconds < start:
                    continue
                if seconds > end:
                    break
                frame = upright_frame(frame, angle)
                metadata['upright_size'] = [int(frame.shape[1]), int(frame.shape[0])]
                if roi:
                    x, y, width, height = roi
                    fh, fw = frame.shape[:2]
                    if min(x, y) < 0 or min(width, height) <= 0 or x + width > fw or y + height > fh:
                        raise ValueError('Recorte fuera del vídeo.')
                    frame = frame[y:y + height, x:x + width]
                    metadata['upright_size'] = [width, height]
                output = detector.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                raw.append([[p.x, p.y, p.z, p.visibility] for p in output.pose_landmarks.landmark]
                           if output.pose_landmarks else np.zeros((33, 4)))
                times.append(seconds)
    finally:
        capture.release()
    return np.asarray(raw).reshape(-1, 132), np.asarray(times), metadata


if __name__ == '__main__':
    import numpy as np
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video')
    parser.add_argument('output')
    parser.add_argument('--start', type=float, required=True)
    parser.add_argument('--end', type=float, required=True)
    parser.add_argument('--roi', type=int, nargs=4)
    parser.add_argument('--detector', choices=['holistic', 'rehab26_pose'], default='holistic')
    args = parser.parse_args()
    if not math.isfinite(args.start) or not math.isfinite(args.end) or not 0 <= args.start < args.end:
        parser.error('Intervalo temporal no válido.')
    import json
    raw, times, metadata = extract(args.video, args.start, args.end, args.roi, args.detector)
    np.savez_compressed(args.output, raw=raw, timestamps=times, metadata=json.dumps(metadata))
    print(f'Fotogramas extraídos: {len(raw)}. Datos locales; no se ha clasificado la sentadilla.')
