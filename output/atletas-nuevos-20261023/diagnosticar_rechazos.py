"""Audit all original failures without weakening quality gates or changing models."""
import collections
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
from normalized_side import prepare_normalized_side
from depth_motion_quality import repetition_motion_quality


def side_metrics(points, ids):
    selected = points[:, ids]
    in_frame = ((selected[:, :, :2] >= 0) & (selected[:, :, :2] <= 1)).all(axis=(1, 2))
    confident = selected[:, :, 3] >= .5
    good = confident.all(axis=1) & in_frame
    indices = np.flatnonzero(good)
    limit = max(3, int(len(points)*.1))
    longest_gap = int(np.diff(indices).max()) if len(indices) > 1 else None
    blockers = []
    if len(indices) < 30:
        blockers.append('fewer_than_30_usable_frames')
    if 1-good.mean() > .2:
        blockers.append('more_than_20_percent_missing')
    if longest_gap is not None and longest_gap > limit:
        blockers.append('internal_gap_too_long')
    return dict(usable_frames=int(good.sum()), missing_fraction=float(1-good.mean()),
                landmarks_below_visibility={joint: int((~confident[:, i]).sum())
                    for i, joint in enumerate(('shoulder','hip','knee'))},
                out_of_frame_frames=int((~in_frame).sum()), longest_good_frame_index_gap=longest_gap,
                allowed_gap=limit, quality_blockers=blockers)


def diagnose(raw, times):
    points = raw.reshape(-1, 33, 4)
    report = dict(raw_frames=len(raw), no_pose_frames=int((points[:, :, 3].max(axis=1) == 0).sum()),
                  sides={name:side_metrics(points, ids) for name, ids in
                         [('left',[11,23,25]),('right',[12,24,26])]})
    try:
        sequence, quality = prepare_normalized_side(raw, times)
        report['side_preparation'] = quality
        try:
            report['motion'] = repetition_motion_quality(sequence)
            report['status'] = 'quality_passed'
        except ValueError as error:
            report.update(status='motion_gate_rejected', reason=str(error))
            knee = sequence.reshape(30,3,2)[:,2]
            projection = knee[:,1]/np.linalg.norm(knee,axis=1)
            smooth = np.median(np.lib.stride_tricks.sliding_window_view(projection,3),axis=1)
            bottom = int(np.argmin(smooth))+1
            report['motion_diagnostic'] = dict(bottom_phase_index=bottom,
                descent=float(np.median(projection[:3])-smooth[bottom-1]),
                recovery=float(np.median(projection[-3:])-smooth[bottom-1]))
    except ValueError as error:
        report.update(status='side_quality_rejected', reason=str(error))
    return report


def main():
    catalog = {r['file']:r for r in json.loads((OUT/'catalogo.json').read_text()) if r['cohort']}
    extractions = {r['file']:r for r in json.loads((OUT/'extracciones.json').read_text())}
    prior = json.loads((OUT/'resultados.json').read_text())
    rows = []
    for video in prior['videos']:
        source = extractions[video['file']]
        with np.load(ROOT/source['pose'],allow_pickle=False) as archive:
            raw, times = archive['raw'], archive['timestamps']
        for interval in video['intervals']:
            indices = np.flatnonzero((times >= interval['start']-1e-6)&(times <= interval['end']+1e-6))
            d = diagnose(raw[indices],times[indices])
            old = interval['predictions']['v4']['result']
            assert (d['status'] != 'quality_passed') == (old == 'not_evaluable')
            rows.append(dict(file=video['file'], participant_group=video['participant_group'],
                             rep=interval['rep'], start=interval['start'], bottom=interval['bottom'], end=interval['end'],
                             previous_result=old, diagnostic=d))
    rejected = [r for r in rows if r['previous_result']=='not_evaluable']
    blockers = collections.Counter()
    landmark_failures = collections.Counter()
    for row in rejected:
        sides = row['diagnostic']['sides']
        best = max(sides.values(),key=lambda s:s['usable_frames'])
        if row['diagnostic']['status']=='side_quality_rejected':
            blockers.update(best['quality_blockers'])
            for name,count in best['landmarks_below_visibility'].items():
                if count/row['diagnostic']['raw_frames'] > .2:
                    landmark_failures[name] += 1
    summary = dict(total=len(rows), rejected=len(rejected),
                   rejection_kind=dict(collections.Counter(r['diagnostic']['status'] for r in rejected)),
                   technical_blockers_best_available_side=dict(blockers),
                   landmark_visibility_over_20_percent_missing=dict(landmark_failures),
                   rejected_with_no_pose_frames=sum(r['diagnostic']['no_pose_frames']>0 for r in rejected),
                   note='Blockers can overlap. Low visibility does not prove anatomical occlusion or cause. No gates changed.')
    result = dict(scope='Technical diagnosis of the same seen cohort; not new accuracy or independent labels.',
                  source_result_sha256=hashlib.sha256((OUT/'resultados.json').read_bytes()).hexdigest(),
                  summary=summary, rows=rows)
    (OUT/'diagnostico-rechazos-20261026.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__ == '__main__':
    main()
