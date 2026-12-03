"""Audit of existing static feature records; no fitting or new accuracy claim."""
import hashlib
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
model = ROOT / 'data/models/depth-bottom-v1-20261026/classifier.npz'
report = json.loads(Path(__file__).with_name('modelo-fondo-20261026.json').read_text())
results = []
with np.load(model, allow_pickle=False) as weights:
    for split in ('validation', 'test'):
        rows = [row for row in report['source_records'] if row['split'] == split and 'features' in row]
        features = np.array([row['features'] for row in rows])
        z = ((features-weights['mean'])/weights['scale'])@weights['coefficients']+weights['intercept']
        scores = 1/(1+np.exp(-np.clip(z,-40,40)))
        for lower in (.4,.5,.55,.6):
            summary = dict(split=split, lower=lower, sufficient_threshold=.6, n=len(rows),
                           false_rejection=0, false_acceptance=0, correct_shallow=0, correct_good=0, uncertain=0)
            for row,score in zip(rows,scores):
                prediction = 1 if score >= .6 else 0 if score <= lower else None
                key = ('uncertain' if prediction is None else
                       ('correct_good' if prediction == 1 else 'correct_shallow') if prediction == row['label'] else
                       'false_acceptance' if prediction == 1 else 'false_rejection')
                summary[key] += 1
            results.append(summary)
output = dict(scope='Seen development features, not new webcam evidence or independent validation. No threshold selected on test.',
              model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(), results=results,
              decision='Retain global thresholds; offer explicit session-only references instead of globally forcing uncertain cases negative.')
Path(__file__).with_name('auditoria-umbral-directo-20261026.json').write_text(json.dumps(output,indent=2),encoding='utf-8')
print(json.dumps(results[:4]))
