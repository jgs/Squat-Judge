"""Regresión sobre material ya observado y contraste sin etiquetas con el vídeo nuevo."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')

import numpy as np

from depth_network import load_network
from depth_motion_quality import repetition_motion_quality
from normalized_side import prepare_normalized_side
from train_squat35 import outcomes

OUT = Path(__file__).resolve().parent
DATA = ROOT/'data/datasets/mendeley-multiview-20261023'


def main():
    report = json.loads((OUT/'research-report.json').read_text(encoding='utf-8'))
    candidate = load_network(ROOT/'data/models/depth-squat35-research-20261023/research-classifier.npz', report['selected_units'], 6)
    path = ROOT/'data/models/depth-mediapipe-v4-normalized-20261023/classifier.npz'
    contract = json.loads(path.with_suffix('.contract.json').read_text())
    baseline = load_network(path, contract['architecture']['units'], 6)
    manifest = json.loads((ROOT/'data/datasets/rehab26/local-holistic-holdout/manifest.json').read_text())
    sequences, labels, rejected = [], [], []
    for row in manifest:
        with np.load(ROOT/row['pose_file'], allow_pickle=False) as d:
            try:
                sequence, quality = prepare_normalized_side(d['raw'], d['timestamps'])
                repetition_motion_quality(sequence)
            except ValueError as error:
                rejected.append(dict(clip=row['clip'], reason=str(error)))
                continue
        sequences.append(sequence)
        labels.append(row['label'])
    x, y = np.stack(sequences), np.array(labels)
    cs, bs = candidate(x, training=False).numpy()[:, 1], baseline(x, training=False).numpy()[:, 1]
    regression = dict(already_observed_development_not_new_blind_test=True,
                      candidate=outcomes(y, cs, report['threshold']), v4=outcomes(y, bs, contract['threshold']), rejected=rejected)
    intervals = [(2.8, 4.87), (8.87, 11.0), (15.13, 17.4)]
    with np.load(DATA/'subject-001-pose.npz', allow_pickle=False) as data:
        raw, times = data['raw'].copy(), data['timestamps'].copy()
    videos = []
    for start, end in intervals:
        keep = (times >= start) & (times <= end)
        row = dict(source='subject_001_squat_bad_side.mp4', start=start, end=end,
                   source_form_label='bad', depth_label=None,
                   interval_selection='hip-height extrema proposal, no independent per-repetition review')
        try:
            sequence, quality = prepare_normalized_side(raw[keep], times[keep])
            quality.update(repetition_motion_quality(sequence))
            row.update(quality=quality, candidate_score=float(candidate(sequence[None], training=False).numpy()[0, 1]),
                       v4_score=float(baseline(sequence[None], training=False).numpy()[0, 1]))
        except ValueError as error:
            row.update(no_evaluable=str(error))
        videos.append(row)
    result = dict(regression_rehab26=regression, new_video_development=videos,
                  video_note='Whole-video tracking reused across intervals: diagnostic contrast, not a fresh reset-per-clip application benchmark',
                  decision='Keep production v4. New source improves its own holdout but is research only; no IPF-specific labels.')
    (OUT/'contraste-regresion-y-video.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=True), flush=True)


if __name__ == '__main__':
    main()
