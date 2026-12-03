"""Exploratory collapse diagnostic, never a depth label or production gate."""
import json
from pathlib import Path

import numpy as np

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]


def collapse_diagnostic(raw,times,size,side):
    ids=[11,23,25] if side=='left' else [12,24,26]
    points=np.asarray(raw).reshape(-1,33,4)[:,ids]
    good=(points[:,:,3]>=.5).all(axis=1)&((points[:,:,:2]>=0)&(points[:,:,:2]<=1)).all(axis=(1,2))
    xy=points[:,:,:2]*np.asarray(size)
    result={}
    for name,(a,b) in {'torso':(0,1),'thigh':(1,2)}.items():
        length=np.linalg.norm(xy[:,a]-xy[:,b],axis=1)
        reference=float(np.quantile(length[good],.9))
        ratios=length/reference
        flagged=good&(ratios<.35)
        spans=[];start=None;previous=None
        for i in range(len(times)):
            if flagged[i]:
                if start is None or (previous is not None and times[i]-times[previous]>.1):
                    if start is not None:spans.append(float(times[previous]-times[start]))
                    start=i
                previous=i
            elif start is not None:
                spans.append(float(times[previous]-times[start]));start=None;previous=None
        if start is not None:spans.append(float(times[previous]-times[start]))
        longest=max(spans,default=0)
        result[name]=dict(minimum_ratio=float(ratios[good].min()),flagged_frames=int(flagged.sum()),
                          longest_contiguous_seconds=longest,persistent_collapse=longest>=.08)
    return dict(limbs=result,flagged=any(r['persistent_collapse'] for r in result.values()))


def main():
    report=json.loads((OUT/'comprobacion-aplicacion.json').read_text())
    rows=[]
    for row in report['rows']:
        prediction=row['predictions']['v4']
        if 'quality' not in prediction:continue
        with np.load(ROOT/row['pose'],allow_pickle=False) as archive:
            raw,times=archive['raw'],archive['timestamps']
            size=json.loads(str(archive['metadata']))['upright_size']
        diagnostic=collapse_diagnostic(raw,times,size,prediction['quality']['visible_side'])
        # Diagnostics should not depend on uniform image resize or image reflection.
        scaled=collapse_diagnostic(raw,times,[s*2 for s in size],prediction['quality']['visible_side'])
        reflected=raw.copy().reshape(-1,33,4);reflected[:,:,0]=1-reflected[:,:,0]
        mirrored=collapse_diagnostic(reflected.reshape(-1,132),times,size,prediction['quality']['visible_side'])
        assert diagnostic['flagged']==scaled['flagged']==mirrored['flagged']
        rows.append(dict(participant_group=row['participant_group'],previous_prediction=prediction['result'],
                         provisional_reference=row['reference'],diagnostic=diagnostic))
    result=dict(scope='Development diagnostic on observed cases only; NOT activated in application. '
                      'Not a detector of anatomical depth and not independently validated.',
                policy=dict(reference='90th percentile visible 2D limb length in real pixels',
                            suspicious_ratio_below=.35,min_contiguous_seconds=.08,
                            notes='Generous projected-length heuristic, selected for investigation after seeing tracking failures. '
                                  'View changes, foreshortening and real motion may trigger it; independent validation required.'),
                rows=rows,summary=dict(evaluable_sample=len(rows),flagged=[r['participant_group'] for r in rows if r['diagnostic']['flagged']]))
    (OUT/'coherencia-experimental-20261026.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result['summary']))


if __name__=='__main__':main()
