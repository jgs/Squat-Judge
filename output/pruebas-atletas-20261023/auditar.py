"""Final provenance and evaluation checks; does not certify depth labels."""

import csv
import hashlib
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
manifest = json.loads((OUT/'manifest.json').read_text())
catalog = json.loads((OUT/'catalogo.json').read_text())
extractions = json.loads((OUT/'extracciones.json').read_text())
results = json.loads((OUT/'resultados.json').read_text(encoding='utf-8'))
assert len(manifest) == 54 and len(catalog) == 42
assert len(extractions) == len(results['videos']) == results['summary']['processed'] == 42
assert sum(r['bytes'] for r in catalog) == 606867796
assert sum(bool(r['previous_duplicate']) for r in catalog) == 5
assert len({r['sha256'] for r in catalog}) == 42
checks = 6
for row in manifest:
    content = (ROOT/row['file']).read_bytes()
    assert len(content) == row['bytes']
    assert hashlib.sha256(content).hexdigest() == row['sha256']
    assert hashlib.sha1(f'blob {len(content)}\0'.encode()+content).hexdigest() == row['git_blob_sha1']
    checks += 3
for row in catalog:
    if row['previous_duplicate']:
        assert hashlib.sha256((ROOT/row['previous_duplicate']).read_bytes()).hexdigest() == row['sha256']
        checks += 1
    if row.get('publisher_annotation_verified'):
        config = ROOT/'data/datasets/athlete-tests-20261023/lc-leonardo/CFRep/video_config.csv'
        record = next(r for r in csv.DictReader(config.open()) if r['video_path'] == Path(row['file']).name)
        assert record['binary_label'] == row['publisher_binary_label']
        checks += 1
timestamp_anomalies = []
for row in extractions:
    if 'pose' not in row:
        continue
    with np.load(ROOT/row['pose'], allow_pickle=False) as data:
        raw, times = data['raw'], data['timestamps']
        metadata = json.loads(str(data['metadata']))
        assert raw.shape == (len(times), 132) and len(times) > 0
        assert np.isfinite(raw).all() and np.isfinite(times).all()
        if not np.all(np.diff(times) > 0):
            timestamp_anomalies.append(dict(file=row['file'], nonincreasing_steps=int((np.diff(times) <= 0).sum())))
        assert metadata['detector'] == 'holistic' and metadata['mediapipe_version'] == '0.10.21'
        checks += 3
expected = {'v4': '2df9afe6494d9ec9bdf15e14e0e1452744c1d70c79d708e54d54fd453baef1c8',
            'mixed_previous': '152427c1845c26c84e80b663b04bbe001fa97459fc8b5b1d4f013325751f9b2e'}
assert all(results['model_sha256'][name] == sha for name, sha in expected.items())
for counts in results['summary']['source_reference'].values():
    assert counts['publisher_valid_total'] == 74
    assert counts['publisher_combined_invalid_not_depth_truth_total'] == 10
    checks += 2
for row in results['videos']:
    if row['previous_duplicate']:
        assert not row['intervals']
    for interval in row['intervals']:
        assert interval['depth_label'] is None
        if 'predictions' in interval:
            assert set(interval['predictions']) == {'v4', 'mixed_previous', 'participant_only'}
            assert all(0 <= r['score'] <= 1 for r in interval['predictions'].values())
            checks += 2
adapter = json.loads((OUT/'adaptador-repeticion-nueva.json').read_text(encoding='utf-8'))
assert adapter['quality']['frames'] == adapter['quality']['usable_frames'] == 43
assert adapter['score_valid'] <= .4 and adapter['comparison']['class_prediction'] == 'shallow_reference'
assert adapter['competition_valid'] is None
checks += 4
report = dict(checks_passed=checks, videos=42, newly_downloaded_content_relative_to_prior=37,
              pose_process_failures=sum('error' in r for r in extractions),
              processed=results['summary']['processed'], intervals=results['summary']['intervals'],
              evaluable_intervals=results['summary']['evaluable'], timestamp_anomalies=timestamp_anomalies,
              scope='File integrity and execution audit only; not accuracy/IPF certification')
(OUT/'auditoria-final.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
print(json.dumps(report))
