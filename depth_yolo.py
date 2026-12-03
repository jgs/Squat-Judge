"""YOLO-specific experimental bottom classifier; never accepts Holistic features."""
import hashlib
import json
from pathlib import Path
import numpy as np

from live_pose import YOLO_SHA256

FEATURES='yolo_median5_pixel_geometry_mirror_invariant_v1'

def features(rows, side):
    if side not in ('left','right') or len(rows)!=5:
        raise ValueError('Se requieren cinco observaciones YOLO y un lado visible.')
    if any(r.get('model_sha256')!=YOLO_SHA256 or r.get('detector')!='YOLOv8n Pose' for r in rows):
        raise ValueError('Las articulaciones no proceden del detector YOLO compatible.')
    if any(r.get('people_detected',0)!=1 for r in rows):
        raise ValueError('Debe aparecer una sola persona en el fondo.')
    if len({(r['width'],r['height']) for r in rows})!=1:
        raise ValueError('Las dimensiones cambian durante el fondo.')
    raw=np.asarray([r['landmarks'] for r in rows],dtype=float)
    if raw.shape!=(5,33,4) or not np.isfinite(raw).all():
        raise ValueError('Faltan articulaciones YOLO en el fondo.')
    ids=[11,23,25] if side=='left' else [12,24,26]
    points=raw[:,ids]
    if (points[:,:,3]<.5).any() or (points[:,:,:2]<0).any() or (points[:,:,:2]>1).any():
        raise ValueError('Muestra hombro, cadera y rodilla de perfil durante el fondo.')
    xy=points[:,:,:2]*[rows[0]['width'],rows[0]['height']]
    for a,b in ((0,1),(1,2)):
        lengths=np.linalg.norm(xy[:,a]-xy[:,b],axis=1)
        if lengths.min()<10 or lengths.min()/np.quantile(lengths,.9)<.35:
            raise ValueError('Las articulaciones no son estables en el fondo.')
    shoulder,hip,knee=np.median(xy,axis=0)
    torso=np.linalg.norm(shoulder-hip);thigh=np.linalg.norm(knee-hip)
    gap=float((hip[1]-knee[1])/thigh)
    vector=np.asarray([gap,abs(knee[0]-hip[0])/torso,(knee[1]-hip[1])/torso,
                       abs(shoulder[0]-hip[0])/torso,(shoulder[1]-hip[1])/torso,np.log(thigh/torso)])
    return vector,gap

def predict(rows,side,model_path):
    path=Path(model_path)
    contract=json.loads(path.with_suffix('.contract.json').read_text(encoding='utf-8'))
    if (contract.get('architecture')!='logistic_yolo_bottom_v1' or contract.get('features')!=FEATURES
            or contract.get('pose_sha256')!=YOLO_SHA256
            or contract.get('model_sha256')!=hashlib.sha256(path.read_bytes()).hexdigest()
            or not 0<contract.get('lower_threshold',-1)<contract.get('threshold',-1)<1):
        raise ValueError('Contrato incompatible del clasificador YOLO.')
    vector,gap=features(rows,side)
    with np.load(path,allow_pickle=False) as data:
        mean,scale,coefficients,intercept=[data[k] for k in ('mean','scale','coefficients','intercept')]
    if (any(a.shape!=(6,) or not np.isfinite(a).all() for a in (mean,scale,coefficients))
            or intercept.shape!=() or not np.isfinite(intercept) or (scale<=0).any()):
        raise ValueError('Pesos YOLO no válidos.')
    score=float(1/(1+np.exp(-np.clip(((vector-mean)/scale)@coefficients+intercept,-40,40))))
    verdict='sufficient' if score>=contract['threshold'] else 'insufficient' if score<=contract['lower_threshold'] else 'uncertain'
    return dict(verdict=verdict,score_valid_reference=score,joint_center_depth_ratio=gap,
                model_sha256=contract['model_sha256'],detector='YOLOv8n Pose',experimental=True,competition_valid=None)
