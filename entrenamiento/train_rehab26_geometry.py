"""Comparación interpretable de desarrollo; no declara una nueva prueba ciega."""
import _raiz  # noqa: F401  (añade la raíz del proyecto a la ruta de importación)
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression

from depth_training import classification_metrics
from rehab26_geometry import femur_projection


def fit_candidate(x, labels, validation_x, validation_y):
    best = None
    for regularization in (.1, 1., 10.):
        model = LogisticRegression(C=regularization, class_weight='balanced', random_state=20261023)
        model.fit(x, labels)
        scores = model.predict_proba(validation_x)[:, 1]
        threshold = max(.6, float(np.nextafter(float(scores[validation_y == 0].max()), float('inf'))))
        metrics = classification_metrics(validation_y, scores, threshold)
        rank = (metrics['true_valid']/metrics['valid_count'], -regularization)
        if best is None or rank > best['rank']:
            best = dict(model=model, rank=rank, C=regularization, threshold=threshold, validation=metrics)
    return best


def main():
    cache = Path('data/models/rehab26-v5-prepared.npz')
    with np.load(cache, allow_pickle=False) as data:
        metadata = json.loads(str(data['metadata']))
        features = np.stack([femur_projection(row) for row in data['sequences']])
    rows = metadata['records']
    labels = np.array([row['label'] for row in rows])
    people = np.array([row['person'] for row in rows])
    splits = np.array([row['split'] for row in rows])
    train, val, test = [splits == name for name in ('train', 'validation', 'test')]
    best = fit_candidate(features[train], labels[train], features[val], labels[val])
    score = best['model'].predict_proba(features[test])[:, 1]
    output = Path('data/models/depth-rehab26-geometry-20261023')
    output.mkdir(parents=True, exist_ok=False)
    model = best['model']
    artifact = output / 'classifier.npz'
    np.savez_compressed(artifact, coefficient=model.coef_, intercept=model.intercept_)
    observations = [dict(clip=row['clip'], label=row['label'], score_valid=float(value))
                    for row, value in zip([row for row in rows if row['split'] == 'test'], score)]
    # Evaluación adicional por personas. Cada predicción externa usa modelo y
    # regularización elegidos sin esa persona; el diseño global ya vio V5.
    folds = []
    for held in sorted(set(people)):
        remaining = sorted(set(people)-{held})
        # Una persona de validación distinta en cada pliegue, regla fija alfabética.
        valid_person = remaining[-1]
        training = (people != held) & (people != valid_person)
        validation = people == valid_person
        held_mask = people == held
        candidate = fit_candidate(features[training], labels[training], features[validation], labels[validation])
        held_score = candidate['model'].predict_proba(features[held_mask])[:, 1]
        folds.append(dict(test_person=held, validation_person=valid_person, threshold=candidate['threshold'],
                          C=candidate['C'], metrics=classification_metrics(labels[held_mask], held_score, candidate['threshold'])))
    report = dict(task='rehab26_correct_vs_explicit_shallow', feature='lower_decile_vertical_femur_projection',
                  scope='Desarrollo posterior a V5, no nueva prueba ciega; criterio de rehabilitación, no IPF',
                  source_doi='10.5281/zenodo.23018128', cache_sha256=hashlib.sha256(cache.read_bytes()).hexdigest(),
                  C=best['C'], threshold=best['threshold'], validation=best['validation'],
                  test_metrics=classification_metrics(labels[test], score, best['threshold']),
                  test_observations=observations, person_folds=folds,
                  model_sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
                  production_promoted=False)
    (output/'training-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
