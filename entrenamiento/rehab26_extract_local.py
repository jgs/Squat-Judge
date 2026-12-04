"""Reextraer los 37 intervalos reservados con el detector local, sin TensorFlow."""
import _raiz  # noqa: F401  (añade la raíz del proyecto a la ruta de importación)
import json
from pathlib import Path

import numpy as np

from benchmark_rehab26 import crop_reference
from extract_depth_pose import extract

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT/'data/datasets/rehab26'
OUT = DATA/'local-holistic-holdout'


def main():
    OUT.mkdir(exist_ok=True)
    with np.load(ROOT/'data/models/rehab26-v5-prepared.npz', allow_pickle=False) as cache:
        metadata = json.loads(str(cache['metadata']))
    rows = [row for row in metadata['records'] if row['split'] == 'test']
    results = []
    for index, row in enumerate(rows):
        output = OUT/f'pose-{index:02d}.npz'
        clip = OUT/f'clip-{index:02d}.mp4'
        if output.exists():
            raise ValueError('No sobrescribir una extracción anterior')
        provenance = crop_reference(row, clip)
        end = (row['last_frame']-row['first_frame'])/30
        raw, times, extraction = extract(str(clip), 0, end)
        np.savez_compressed(output, raw=raw, timestamps=times, metadata=json.dumps(extraction))
        results.append(dict(row, pose_file=str(output.relative_to(ROOT)), provenance=provenance))
        print(f'Extraído {index+1}/{len(rows)}: {len(raw)} fotogramas', flush=True)
    (OUT/'manifest.json').write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
