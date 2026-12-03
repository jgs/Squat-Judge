import copy
import json
import hashlib
import numpy as np
import pytest

from depth_yolo import features, predict, FEATURES
from live_pose import YOLO_SHA256
import live_depth


def test_training_solver_converges_with_imbalanced_and_redundant_features():
    import importlib.util
    from pathlib import Path
    location=Path(__file__).resolve().parents[1]/'output/yolo-profundidad-20261108/entrenar.py'
    spec=importlib.util.spec_from_file_location('yolo_training_probe',location)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    x=np.column_stack((np.r_[np.linspace(-2,-1,5),np.linspace(1,2,25)],np.zeros((30,5))))
    y=np.r_[np.zeros(5),np.ones(25)]
    model=module.fit(x,y,1)
    assert np.allclose(model['mean'],x.mean(axis=0))
    assert all(module.score(model,row)<.5 for row in x[:5])
    assert all(module.score(model,row)>.5 for row in x[5:])
    assert all(np.isfinite(value).all() for value in model.values())

def observations():
    points=np.zeros((33,4))
    points[11]=[.4,.2,0,.99]
    points[23]=[.45,.55,0,.99]
    points[25]=[.7,.6,0,.99]
    return [dict(landmarks=points.tolist(),width=640,height=480,detector='YOLOv8n Pose',model_sha256=YOLO_SHA256,people_detected=1) for _ in range(5)]

def test_features_invariant_to_scale_mirroring_and_translation():
    rows=observations()
    base=features(rows,'left')[0]
    resized=copy.deepcopy(rows)
    for row in resized:
        row['width']*=2
        row['height']*=2
    assert np.allclose(base,features(resized,'left')[0])
    mirrored=copy.deepcopy(rows)
    for row in mirrored:
        for p in row['landmarks']:
            p[0]=1-p[0]
    assert np.allclose(base,features(mirrored,'left')[0])
    moved=copy.deepcopy(rows)
    for row in moved:
        for p in row['landmarks']:
            p[0]+=.05
            p[1]+=.05
    assert np.allclose(base,features(moved,'left')[0])

def test_never_accept_holistic_or_multiple_people_or_invisible_bottom():
    for mutate in (lambda r:r.update(detector='MediaPipe Holistic 0.10.21'),lambda r:r.update(people_detected=2),
                   lambda r:r['landmarks'][23].__setitem__(3,.1)):
        rows=observations()
        mutate(rows[2])
        with pytest.raises(ValueError):
            features(rows,'left')

def test_model_contract_and_tamper_detection(tmp_path):
    path=tmp_path/'classifier.npz'
    np.savez(path,mean=np.zeros(6),scale=np.ones(6),coefficients=np.zeros(6),intercept=np.asarray(2.))
    contract=dict(architecture='logistic_yolo_bottom_v1',features=FEATURES,pose_sha256=YOLO_SHA256,
                  model_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),threshold=.8,lower_threshold=.3)
    path.with_suffix('.contract.json').write_text(json.dumps(contract))
    result=predict(observations(),'left',path)
    assert result['verdict']=='sufficient' and result['competition_valid'] is None
    path.write_bytes(path.read_bytes()+b'changed')
    with pytest.raises(ValueError,match='Contrato'):
        predict(observations(),'left',path)

def test_opt_in_runs_only_yolo_and_keeps_actual_five_images(monkeypatch):
    monkeypatch.setenv('SQUAT_LIVE_DEPTH_MODEL','yolo')
    monkeypatch.setattr(live_depth.bottom_detector,'infer',lambda _:pytest.fail('Holistic must not run'))
    seen=[]
    monkeypatch.setattr(live_depth.yolo_bottom_detector,'infer',lambda image:seen.append(image) or observations()[0])
    monkeypatch.setattr(live_depth,'YOLO_MODEL',__import__('pathlib').Path(__file__))
    import depth_yolo
    monkeypatch.setattr(depth_yolo,'predict',lambda rows,side,path:dict(verdict='insufficient',score_valid_reference=.1,model_sha256='candidate'))
    images=[b'\xff\xd8'+bytes([i]) for i in range(5)]
    result=live_depth.evaluate_live_bottom(images,[0,.1,.2,.3,.4],'left')
    assert seen==images and result['verdict']=='insufficient'
    assert result['method']=='yolo_bottom_five_observations' and result['competition_valid'] is None
    assert result['experimental'] and not result['retained_frames']
