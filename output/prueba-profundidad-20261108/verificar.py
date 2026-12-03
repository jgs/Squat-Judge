"""Check replay provenance and separation without altering predictions."""
import hashlib
import json
from pathlib import Path

out=Path(__file__).resolve().parent
root=out.parents[1]
manifest=json.loads((out/'manifest.json').read_text())
results=json.loads((out/'resultados.json').read_text())
windows=json.loads((out/'windows.json').read_text())
assert len(manifest['cases'])==48
assert len({r['case_id'] for r in manifest['cases']})==48
assert results['interval_depth']['pedro']['n']==11
assert results['interval_depth']['rehab37']['n']==37
sources={}
frames=0
for case in manifest['cases']:
    sources[case['source']]=case['source_sha256']
    for frame in case['frames']:
        assert hashlib.sha256((root/frame['file']).read_bytes()).hexdigest()==frame['sha256']
        frames+=1
for path,expected in sources.items():
    assert hashlib.sha256((root/path).read_bytes()).hexdigest()==expected,path
for request in windows['requests']:
    window=request['window']
    if window:
        assert len(window)==5 and len({f['file'] for f in window})==5
        assert all(b['seconds']>a['seconds'] for a,b in zip(window,window[1:]))
refs=set(results['personalized']['reference_ids'])
assert len(refs)==4
assert not refs.intersection(r['case_id'] for r in results['calibrated_rows'])
assert len(results['calibrated_rows'])==33
for name,expected in {
    'yolov8n-pose.pt':'c6fa93dd1ee4a2c18c900a45c1d864a1c6f7aba75d84f91648a30b7fb641d212',
    'data/models/depth-bottom-v1-20261026/classifier.npz':'4c4cc52822a65faf6ef6ad074b57b468fa22991fb2c5fbb556b5f74a0d26134a',
}.items():
    assert hashlib.sha256((root/name).read_bytes()).hexdigest()==expected
print(json.dumps(dict(ok=True,cases=48,frames=frames,source_files=len(sources),calibration_references_excluded=4,evaluation_cases=33)))
