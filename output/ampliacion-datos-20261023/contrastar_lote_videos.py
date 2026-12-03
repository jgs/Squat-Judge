"""Diagnóstico de vídeos con etiquetas generales de técnica, sin fabricar etiquetas IPF."""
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
from normalized_side import prepare_normalized_side
from depth_motion_quality import repetition_motion_quality

OUT = Path(__file__).resolve().parent
DATA = ROOT/'data/datasets/mendeley-multiview-20261023'


def standing_proposals(raw, times, fps):
    points = raw.reshape(-1, 33, 4)
    good = (points[:, [23, 24], 3] >= .5).all(axis=1)
    if good.sum() < 30:
        return []
    hip = points[:, [23, 24], 1].mean(axis=1)
    # Interpolación solo para proponer límites; la preparación posterior verifica los puntos originales.
    hip = np.interp(np.arange(len(hip)), np.flatnonzero(good), hip[good])
    smooth = np.array([np.median(hip[max(0, i-3):i+4]) for i in range(len(hip))])
    radius = max(8, int(fps*.45))
    minima = []
    for i in range(radius, len(times)-radius):
        if smooth[i] <= smooth[i-radius:i+radius+1].min() and (not minima or times[i]-times[minima[-1]] >= .8):
            minima.append(i)
    return [(a, b) for a, b in zip(minima, minima[1:]) if 1.5 <= times[b]-times[a] <= 10]


def main():
    models, thresholds = {}, {}
    base = ROOT/'data/models/depth-mediapipe-v4-normalized-20261023/classifier.npz'
    contract = json.loads(base.with_suffix('.contract.json').read_text())
    models['v4'] = load_network(base, contract['architecture']['units'], 6)
    thresholds['v4'] = contract['threshold']
    for name, folder in [('single_source', 'depth-squat35-research-20261023'), ('mixed_sources', 'depth-mixed-research-20261023')]:
        root = ROOT/'data/models'/folder
        report = json.loads((root/'research-report.json').read_text(encoding='utf-8'))
        models[name] = load_network(root/'research-classifier.npz', report['selected_units'], 6)
        thresholds[name] = report['threshold']
    videos = []
    for row in json.loads((DATA/'extraction-manifest.json').read_text()):
        if 'pose' not in row:
            videos.append(dict(name=row['name'], error=row.get('error')))
            continue
        with np.load(ROOT/row['pose'], allow_pickle=False) as d:
            raw, times = d['raw'].copy(), d['timestamps'].copy()
        intervals = []
        for a, b in standing_proposals(raw, times, row['fps']):
            item = dict(start=float(times[a]), end=float(times[b]), raw_frames=b-a+1, depth_label=None)
            try:
                sequence, quality = prepare_normalized_side(raw[a:b+1], times[a:b+1])
                quality.update(repetition_motion_quality(sequence))
                item['quality'] = quality
                predictions = {}
                for name, model in models.items():
                    score = float(model(sequence[None], training=False).numpy()[0, 1])
                    predictions[name] = dict(score=score, result='compatible_standard' if score >= thresholds[name] else 'compatible_shallow' if score <= .4 else 'uncertain')
                item['predictions'] = predictions
            except ValueError as error:
                item['no_evaluable'] = str(error)
            intervals.append(item)
        videos.append(dict(name=row['name'], source_form_label=row['source_form_label'], depth_label=None,
                           raw_frames=len(raw), proposals=len(intervals), intervals=intervals))
        print(row['name'], len(intervals), flush=True)
    result = dict(videos=videos, thresholds=thresholds,
                  scope='Unscored development diagnostics. Good/bad source form labels are not IPF depth labels. Proposed intervals need human review. Full-video tracking is reused, not fresh application extraction per repetition.',
                  summary=dict(videos=len(videos), proposals=sum(v.get('proposals', 0) for v in videos),
                               evaluable=sum('predictions' in i for v in videos for i in v.get('intervals', []))))
    (OUT/'contraste-lote-videos.json').write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(result['summary']), flush=True)


if __name__ == '__main__':
    main()
