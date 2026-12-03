"""Paired representations from the same local detector and same accepted repetitions."""

import hashlib
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))


def main():
    import numpy as np
    from isotropic_side import ISOTROPIC_SIDE_CONTRACT, prepare_isotropic_side
    from normalized_side import NORMALIZED_SIDE_CONTRACT, prepare_normalized_side
    from depth_motion_quality import repetition_motion_quality
    rows = json.loads((OUT/'extracciones.json').read_text(encoding='utf-8'))
    if len(rows) != 181 or len({r['clip'] for r in rows}) != 181:
        raise ValueError('Wait for all 181 unique extraction outcomes')
    records, rejected, v4, v6 = [], [], [], []
    for row in sorted(rows, key=lambda r: r['clip']):
        if 'pose_file' not in row:
            rejected.append(row)
            continue
        with np.load(ROOT/row['pose_file'], allow_pickle=False) as data:
            raw, times = data['raw'].copy(), data['timestamps'].copy()
            extraction = json.loads(str(data['metadata']))
        assert extraction['detector'] == 'holistic' and extraction['mediapipe_version'] == '0.10.21'
        width, height = extraction['upright_size']
        assert (width, height) == (row['width'], row['height'])
        try:
            a, qa = prepare_normalized_side(raw, times)
            b, qb = prepare_isotropic_side(raw, width, height, times)
            qa.update(repetition_motion_quality(a))
            qb.update(repetition_motion_quality(b))
        except ValueError as exc:
            rejected.append(dict(row, paired_exclusion_reason=str(exc)))
            continue
        records.append(dict(row, local_pose_sha256=hashlib.sha256(raw.tobytes()).hexdigest(),
                            extraction=extraction, control_quality=qa, isotropic_quality=qb))
        v4.append(a)
        v6.append(b)
    groups = {s: {r['person'] for r in records if r['split'] == s} for s in ('train', 'validation', 'test')}
    assert all(not groups[a] & groups[b] for a, b in [('train', 'validation'), ('train', 'test'), ('validation', 'test')])
    for sequences in (v4, v6):
        fingerprints = {s: {hashlib.sha256(x.tobytes()).hexdigest() for r, x in zip(records, sequences) if r['split'] == s}
                        for s in groups}
        assert all(not fingerprints[a] & fingerprints[b] for a, b in [('train', 'validation'), ('train', 'test'), ('validation', 'test')])
    for split in groups:
        assert {r['label'] for r in records if r['split'] == split} == {0, 1}
    meta = dict(records=records, rejected=rejected, control_contract=NORMALIZED_SIDE_CONTRACT,
                isotropic_contract=ISOTROPIC_SIDE_CONTRACT, source='REHAB26 only; local Holistic for all splits',
                external_source_in_training=False, source_participant_split_verified=True)
    dest = ROOT/'data/datasets/rehab26/isotropic-local/prepared.npz'
    if dest.exists():
        raise ValueError('Do not overwrite an existing prepared experiment')
    np.savez_compressed(dest, control=np.stack(v4), isotropic=np.stack(v6), metadata=json.dumps(meta))
    summary = dict(accepted=len(records), rejected=len(rejected),
                   partitions={s: dict(n=sum(r['split'] == s for r in records),
                                       shallow=sum(r['split'] == s and r['label'] == 0 for r in records),
                                       people=len(groups[s])) for s in groups})
    (OUT/'preparacion.json').write_text(json.dumps(dict(summary=summary, **meta), indent=2), encoding='utf-8')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
