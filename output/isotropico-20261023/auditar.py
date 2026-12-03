"""Verify experiment integrity and retain rejected cases in the end-to-end denominator."""

import hashlib
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
extracts = json.loads((OUT/'extracciones.json').read_text())
prepared = json.loads((OUT/'preparacion.json').read_text())
comparison = json.loads((OUT/'comparacion-final.json').read_text())
integration = json.loads((OUT/'integracion-video.json').read_text())
assert len(extracts) == len({r['clip'] for r in extracts}) == 181
assert not any('error' in r for r in extracts)
assert prepared['summary']['accepted'] == 173 and len(prepared['rejected']) == 8
assert all(r['label'] == 0 for r in prepared['rejected'])
assert not prepared['external_source_in_training']
checks = 5
for folder in ['depth-holistic-isotropic-v6-20261023', 'depth-holistic-aspect-control-20261023']:
    directory = ROOT/'data/models'/folder
    report = json.loads((directory/'research-report.json').read_text())
    contract = json.loads((directory/'classifier.contract.json').read_text())
    assert report['reload_max_diff'] == 0
    assert hashlib.sha256((directory/'classifier.npz').read_bytes()).hexdigest() == report['model_sha256'] == contract['model_sha256']
    assert .6 <= contract['threshold'] <= 1
    manifest = json.loads((directory/'split-manifest.json').read_text())
    people = {s: {r['person'] for r in manifest if r['split'] == s} for s in ('train', 'validation', 'test')}
    assert all(not people[a] & people[b] for a, b in [('train', 'validation'), ('train', 'test'), ('validation', 'test')])
    assert len(manifest) == 173
    assert all(r['extraction']['detector'] == 'holistic' and r['extraction']['mediapipe_version'] == '0.10.21' for r in manifest)
    checks += 6
with np.load(ROOT/'data/datasets/rehab26/isotropic-local/prepared.npz', allow_pickle=False) as data:
    assert data['control'].shape == data['isotropic'].shape == (173, 30, 6)
    assert np.isfinite(data['control']).all() and np.isfinite(data['isotropic']).all()
    checks += 2
for name, counts in comparison['rehab26_full_heldout'].items():
    assert counts['total'] == 37
    assert counts['correct']+counts['errors']+counts['uncertain']+counts['not_evaluable'] == 37
    checks += 2
assert len(comparison['cfrep_intervals']) == 84
assert sum(r['publisher_combined_validity'] == 'rep' for r in comparison['cfrep_intervals']) == 74
assert all(r['depth_only_label'] is None for r in comparison['cfrep_intervals'])
assert comparison['coordinate_padding_invariance']['isotropic_v6']['prediction_changes'] == 0
assert comparison['coordinate_padding_invariance']['isotropic_v6']['max_sequence_difference'] < 1e-5
assert len(integration['videos']) == 6
checks += 6
for name in ['rehab-1', 'rehab-0', 'cfrep-valid']:
    pair = [r for r in integration['videos'] if r['name'] == name]
    assert len(pair) == 2 and pair[0]['provenance']['frames'] == pair[1]['provenance']['frames']
    assert pair[0]['provenance']['fps'] == pair[1]['provenance']['fps']
    assert all(r['results']['v6']['competition_valid'] is None for r in pair)
    checks += 3
expected = {
    'depth-mediapipe-v4-normalized-20261023/classifier.npz': '2df9afe6494d9ec9bdf15e14e0e1452744c1d70c79d708e54d54fd453baef1c8',
    'depth-mixed-research-20261023/research-classifier.npz': '152427c1845c26c84e80b663b04bbe001fa97459fc8b5b1d4f013325751f9b2e',
}
for file, digest in expected.items():
    assert hashlib.sha256((ROOT/'data/models'/file).read_bytes()).hexdigest() == digest
    checks += 1
report = dict(checks_passed=checks, extraction_outcomes=181, paired_sequences=173, paired_exclusions=8,
              rejected_labels={"shallow": 8}, external_source_in_training=False,
              production_weights_changed=False, optional_comparison_weights_changed=False,
              scope='Integrity and experiment checks, not new independent IPF accuracy')
(OUT/'auditoria-final.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report))
