import hashlib
import json
from types import SimpleNamespace

import numpy as np
import pytest

import depth_comparison
from normalized_side import NORMALIZED_SIDE_CONTRACT


def bundle(tmp_path, monkeypatch, scores=(.8, .2)):
    artifact = tmp_path/'research-classifier.npz'
    artifact.write_bytes(b'weights-test')
    report = dict(threshold=.6, selected_units=32, candidate_sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
                  feature_representation=NORMALIZED_SIDE_CONTRACT,
                  plan=dict(task='standard_vs_explicit_shallow_not_ipf', balance_sources=True))
    (tmp_path/'research-report.json').write_text(json.dumps(report))
    monkeypatch.setattr(depth_comparison, 'BUNDLE', tmp_path)
    monkeypatch.setattr(depth_comparison, 'load_network', lambda *a: lambda *args, **kwargs:
                        SimpleNamespace(numpy=lambda: np.array([scores])))
    return report


@pytest.mark.parametrize('scores,primary,expected', [((.8, .2), 'standard_reference', 'disagree'),
                                                   ((.1, .9), 'standard_reference', 'agree'),
                                                   ((.5, .5), 'standard_reference', 'inconclusive'),
                                                   ((.8, .2), 'uncertain', 'inconclusive')])
def test_comparison_preserves_disagreements_and_abstentions(tmp_path, monkeypatch, scores, primary, expected):
    bundle(tmp_path, monkeypatch, scores)
    result = depth_comparison.compare_candidate(np.zeros((30, 6)), dict(detector='holistic', mediapipe_version='0.10.21'), primary)
    assert result['agreement'] == expected and result['same_pose_sequence']
    assert result['competition_valid'] is None and result['experimental']


@pytest.mark.parametrize('mutation', ['hash', 'threshold', 'task', 'detector', 'output'])
def test_incompatible_candidate_fails_without_exposing_paths(tmp_path, monkeypatch, mutation):
    report = bundle(tmp_path, monkeypatch, (.8, .8) if mutation == 'output' else (.2, .8))
    if mutation == 'hash':
        report['candidate_sha256'] = 'wrong'
    elif mutation == 'threshold':
        report['threshold'] = float('nan')
    elif mutation == 'task':
        report['plan']['task'] = 'ipf_certified'
    (tmp_path/'research-report.json').write_text(json.dumps(report))
    extraction = dict(detector='pose' if mutation == 'detector' else 'holistic', mediapipe_version='0.10.21')
    result = depth_comparison.compare_candidate(np.zeros((30, 6)), extraction, 'standard_reference')
    assert result['status'] == 'No disponible' and result['competition_valid'] is None
    assert str(tmp_path) not in result['reason']
