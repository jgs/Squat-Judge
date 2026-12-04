"""Evaluación del flujo con poses locales: cobertura y abstención explícitas."""
import _raiz  # noqa: F401  (añade la raíz del proyecto a la ruta de importación)
import csv
import json
from pathlib import Path

import numpy as np

from depth_motion_quality import repetition_motion_quality
from depth_network import load_network
from depth_training import classification_metrics
from normalized_side import prepare_normalized_side
from visible_side import prepare_visible_side

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT/'output/verificacion-2026-10-23/rehab26'


def main():
    manifest = json.loads((ROOT/'data/datasets/rehab26/local-holistic-holdout/manifest.json').read_text(encoding='utf-8'))
    records, summaries = [], {}
    for version, folder, preparer in [('v3', 'depth-mediapipe-v3-visible-final', prepare_visible_side),
                                      ('v4', 'depth-mediapipe-v4-normalized-20261023', prepare_normalized_side)]:
        path = ROOT/'data/models'/folder/'classifier.npz'
        contract = json.loads(path.with_suffix('.contract.json').read_text(encoding='utf-8'))
        model = load_network(path, contract['architecture']['units'], 6)
        results = []
        labels, scores = [], []
        for row in manifest:
            item = dict(version=version, clip=row['clip'], source_label=row['label'])
            with np.load(ROOT/row['pose_file'], allow_pickle=False) as data:
                raw, times = data['raw'].copy(), data['timestamps'].copy()
            try:
                sequence, quality = preparer(raw, times)
                quality.update(repetition_motion_quality(sequence))
                score = float(model(sequence[None, ...], training=False).numpy()[0, 1])
                prediction = 1 if score >= contract['threshold'] else 0 if score <= .4 else None
                item.update(score=score, prediction=prediction, status='decisive' if prediction is not None else 'uncertain')
                labels.append(row['label'])
                scores.append(score)
            except ValueError as error:
                item.update(score=None, prediction=None, status='not_evaluable', reason=str(error))
            results.append(item)
        decided = [row for row in results if row['prediction'] is not None]
        correct = sum(row['prediction'] == row['source_label'] for row in decided)
        summaries[version] = dict(total=len(results), model_inferences=len(scores), decisive=len(decided),
                                  uncertain=sum(row['status'] == 'uncertain' for row in results),
                                  not_evaluable=sum(row['status'] == 'not_evaluable' for row in results),
                                  coverage=len(decided)/len(results), correct_decisive=correct,
                                  selective_accuracy=correct/len(decided) if decided else None,
                                  false_accept=sum(row['source_label'] == 0 and row['prediction'] == 1 for row in decided),
                                  false_reject=sum(row['source_label'] == 1 and row['prediction'] == 0 for row in decided),
                                  binary_metrics_on_inferred_only=classification_metrics(labels, scores, contract['threshold']) if scores else None)
        records.extend(results)
    report = dict(scope='Seguimiento local Holistic 0.10.21 y controles actuales de segmento; comparación de desarrollo',
                  labels='Anotación REHAB26 correcta vs explícitamente superficial; no etiquetas IPF',
                  subjects=1, repetitions=37, athlete_disjoint_from_legacy_training='No verificable: el entrenamiento legado carece de identidades',
                  summaries=summaries, observations=records)
    (OUT/'benchmark-local.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    with (OUT/'benchmark-local.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['version', 'clip', 'source_label', 'score', 'prediction', 'status', 'reason'])
        writer.writeheader()
        writer.writerows(records)
    print(json.dumps(summaries), flush=True)


if __name__ == '__main__':
    main()
