"""Preparar una segunda candidata equilibrada por fuente; pruebas vistas se declaran desarrollo."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np

from normalized_side import prepare_normalized_side
from depth_motion_quality import repetition_motion_quality

OUT = Path(__file__).resolve().parent


def main():
    plan = json.loads((OUT/'plan-previo.json').read_text())
    plan.update(source=['https://zenodo.org/records/19550070', 'https://zenodo.org/records/23018128'],
                balance_sources=True,
                selection='macro source/class validation loss; zero validation shallow acceptances threshold; maximize worst-source standard recall then loss',
                evaluation_scope='development/regression only: both test sets observed before this second design; no new blind accuracy claim',
                motivation='single-source candidate rejected all 31 previously correct REHAB26 examples')
    (OUT/'plan-mezcla.json').write_text(json.dumps(plan, indent=2), encoding='utf-8')
    with np.load(ROOT/'data/datasets/squat35/prepared-v4.npz', allow_pickle=False) as d:
        sequences = list(d['sequences'].copy())
        meta = json.loads(str(d['metadata']))
    records = [dict(r, source_dataset='squat35', person='squat35:'+r['person']) for r in meta['records']]
    rejected = list(meta['rejected'])
    root = ROOT/'data/datasets/rehab26'
    with np.load(ROOT/'data/models/rehab26-v5-prepared.npz', allow_pickle=False) as d:
        rehab = json.loads(str(d['metadata']))
    poses = {}
    for row in rehab['records']:
        if row['split'] == 'test':
            continue  # La regresión utiliza las extracciones Holistic ya existentes, una por repetición.
        identifier = row['clip'].split(':')[0]
        if identifier not in poses:
            poses[identifier] = np.load(root/'mediapipe/ex6'/(identifier+'_2d.npy'), allow_pickle=False)
        raw = poses[identifier][row['first_frame']:row['last_frame']+1].reshape(-1, 132)
        try:
            sequence, quality = prepare_normalized_side(raw)
            quality.update(repetition_motion_quality(sequence))
        except ValueError as error:
            rejected.append(dict(source_dataset='rehab26', clip=row['clip'], reason=str(error)))
            continue
        records.append(dict(row, quality=quality, source_dataset='rehab26', person='rehab26:'+row['person']))
        sequences.append(sequence)
    for row in json.loads((root/'local-holistic-holdout/manifest.json').read_text()):
        with np.load(ROOT/row['pose_file'], allow_pickle=False) as d:
            sequence, quality = prepare_normalized_side(d['raw'], d['timestamps'])
        quality.update(repetition_motion_quality(sequence))
        sequences.append(sequence)
        records.append(dict(row, quality=quality, source_dataset='rehab26', person='rehab26:'+row['person']))
    metadata = dict(source=plan['source'], records=records, rejected=rejected,
                    ignored=meta['ignored'], source_archive_sha256=meta['source_archive_sha256'])
    cache = ROOT/'data/datasets/squat35/mixed-development-v4.npz'
    if cache.exists():
        raise ValueError('No sobrescribir la caché de este experimento.')
    np.savez_compressed(cache, sequences=np.stack(sequences), metadata=json.dumps(metadata))
    print(json.dumps(dict(usable=len(records), rejected=len(rejected),
                         partitions={s: sum(r['split'] == s for r in records) for s in ('train', 'validation', 'test')})))


if __name__ == '__main__':
    main()
