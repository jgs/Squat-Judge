import hashlib
import json
import sys
from pathlib import Path

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from depth_yolo import predict
rows=json.loads((OUT/'extracciones.json').read_text())
windows=json.loads((OUT/'ventanas.json').read_text())
report=json.loads((OUT/'resultados.json').read_text())
assert len(rows)==len(windows)==181 and len({r['clip'] for r in rows})==181
people={split:{r['person'] for r in rows if r['split']==split} for split in ('train','validation','test')}
assert not (people['train']&people['validation'] or people['train']&people['test'] or people['validation']&people['test'])
sources={}
for row in rows:
    key=row['source_sha256']
    if key in sources:assert sources[key][1]==row['split']
    sources[key]=(row['source'],row['split'])
for expected,(source,_) in sources.items():assert hashlib.sha256((ROOT/source).read_bytes()).hexdigest()==expected
assert {r['person'] for r in rows if r['split']=='train'}==set(report['model']['train_people'])
baseline=json.loads((ROOT/'output/prueba-profundidad-20261108/resultados.json').read_text())
old={r['clip']:int(r['label']=='sufficient') for r in baseline['rows'] if r['dataset']=='rehab26_seen_test'}
new={r['clip']:r['label'] for r in report['rows'] if r['split']=='test'}
assert old==new and len(new)==37
model=ROOT/'data/models/depth-yolo-bottom-v1-20261108/classifier.npz'
assert hashlib.sha256(model.read_bytes()).hexdigest()==report['model']['model_sha256']
for window,row in zip(windows,report['rows']):
    if row['result']['verdict']=='not_evaluable':continue
    actual=predict(window['window'],window['side'],model)
    assert actual==row['result']
assert hashlib.sha256((ROOT/'data/models/depth-bottom-v1-20261026/classifier.npz').read_bytes()).hexdigest()=='4c4cc52822a65faf6ef6ad074b57b468fa22991fb2c5fbb556b5f74a0d26134a'
print(json.dumps(dict(ok=True,clips=181,source_files=len(sources),people={k:sorted(v) for k,v in people.items()},test_intervals_matched=37,baseline_weights_unchanged=True)))
series=json.loads((OUT/'series-pose.json').read_text())
assert series['complete'] and len(series['rows'])==5
for row in series['rows']:
    assert hashlib.sha256((ROOT/row['source']['file']).read_bytes()).hexdigest()==row['source']['sha256']
    intervals=row['reference']['reps']
    assert all(a['end_sec']<b['start_sec'] for a,b in zip(intervals,intervals[1:]))
    if row['source'].get('dataset')=='REHAB26':assert all('bottom_sec' not in r for r in intervals)
print(json.dumps(dict(series_verified=5,reference_intervals=sum(len(r['reference']['reps']) for r in series['rows']))))
