"""Static pose feasibility only: no LSTM prediction and no repeated-frame sequences."""

import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT/'data/runtime/mediapipe'))
sys.modules['tensorflow'] = None


def main():
    import mediapipe as mp
    import numpy as np
    from PIL import Image, ImageOps
    assert mp.__version__ == '0.10.21'
    manifest = json.loads((OUT/'manifest.json').read_text())
    results, poses = [], []
    with mp.solutions.holistic.Holistic(static_image_mode=True, model_complexity=1,
                                       min_detection_confidence=.5) as detector:
        for row in manifest['rows']:
            with Image.open(ROOT/row['file']) as image:
                rgb = np.asarray(ImageOps.exif_transpose(image).convert('RGB'))
            output = detector.process(rgb)
            pose = np.array([[p.x, p.y, p.z, p.visibility] for p in output.pose_landmarks.landmark]) if output.pose_landmarks else np.zeros((33, 4))
            candidates = []
            for side, ids in [('left', [11, 23, 25]), ('right', [12, 24, 26])]:
                points = pose[ids]
                if ((points[:, :2] >= 0) & (points[:, :2] <= 1)).all() and (points[:, 3] >= .5).all():
                    candidates.append(side)
            poses.append(pose)
            results.append(dict(file=row['file'], source_label=row['source_label'],
                                pose_detected=output.pose_landmarks is not None,
                                sides_with_visible_shoulder_hip_knee=candidates,
                                target_person_confirmed=False, depth_prediction=None,
                                scope='Static detector feasibility only; visibility is not correct-person or anatomical/IPF validation'))
            print(len(results), len(manifest['rows']), row['source_path'], bool(candidates), flush=True)
    destination = ROOT/'data/datasets/depthcaptcha-20261023/static-poses.npz'
    np.savez_compressed(destination, raw=np.stack(poses), metadata=json.dumps(results))
    report = dict(detector='Holistic 0.10.21 static_image_mode', images=len(results),
                  pose_detected=sum(r['pose_detected'] for r in results),
                  visible_triad=sum(bool(r['sides_with_visible_shoulder_hip_knee']) for r in results),
                  temporal_inferences=0, training_approved=False, results=results)
    (OUT/'diagnostico-estatico.json').write_text(json.dumps(report, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
