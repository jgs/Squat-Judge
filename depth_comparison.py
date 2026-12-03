"""Comparación optativa con una candidata local: nunca sustituye el resultado principal."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from depth_network import load_network
from normalized_side import NORMALIZED_SIDE_CONTRACT

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT/'data/models/depth-mixed-research-20261023'


def compare_candidate(sequence, extraction, primary_prediction):
    unavailable = dict(status='No disponible', experimental=True, competition_valid=None,
                       reason='No se pudo ejecutar la candidata local. La evaluación principal sigue disponible.')
    try:
        if extraction.get('detector') != 'holistic' or extraction.get('mediapipe_version') != '0.10.21':
            return dict(unavailable, reason='Esta comparación necesita el detector local Holistic 0.10.21.')
        values = np.asarray(sequence)
        if values.shape != (30, 6) or not np.isfinite(values).all():
            return dict(unavailable, reason='La secuencia no corresponde a la representación de la candidata.')
        artifact = BUNDLE/'research-classifier.npz'
        report = json.loads((BUNDLE/'research-report.json').read_text(encoding='utf-8'))
        threshold, units = report.get('threshold'), report.get('selected_units')
        if (report.get('feature_representation') != NORMALIZED_SIDE_CONTRACT
                or report.get('plan', {}).get('task') != 'standard_vs_explicit_shallow_not_ipf'
                or report.get('plan', {}).get('balance_sources') is not True
                or units not in (16, 32) or isinstance(units, bool)
                or isinstance(threshold, bool) or not isinstance(threshold, (float, int))
                or not math.isfinite(threshold) or not .6 <= threshold <= 1
                or hashlib.sha256(artifact.read_bytes()).hexdigest() != report.get('candidate_sha256')):
            return dict(unavailable, reason='Los pesos o los metadatos de la candidata no son compatibles.')
        network = load_network(artifact, units, 6)
        probabilities = network(values[None], training=False).numpy()[0]
        if (probabilities.shape != (2,) or not np.isfinite(probabilities).all()
                or (probabilities < 0).any() or (probabilities > 1).any()
                or not np.isclose(probabilities.sum(), 1)):
            return dict(unavailable, reason='La candidata no ha producido una salida válida.')
        score = float(probabilities[1])
        prediction = 'standard_reference' if score >= threshold else 'shallow_reference' if score <= .4 else 'uncertain'
        agreement = ('inconclusive' if 'uncertain' in (prediction, primary_prediction) else
                     'agree' if prediction == primary_prediction else 'disagree')
        return dict(status='Comparación experimental', model_name='Candidata mixta',
                    task='mixed_standard_vs_shallow_research', class_prediction=prediction,
                    agreement=agreement, same_pose_sequence=True, score_standard=score, threshold=threshold,
                    model_sha256=report['candidate_sha256'], experimental=True, competition_valid=None,
                    reason='Referencia académica de ejecución estándar frente a superficial. La comparación de desarrollo ya fue observada; no valida profundidad IPF.')
    except (OSError, ValueError, KeyError, TypeError):
        return unavailable
