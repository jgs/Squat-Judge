"""Fresh local Holistic on all train/validation repetitions; reuse existing local test clips."""

import concurrent.futures
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
DATA = ROOT/'data/datasets/rehab26/isotropic-local'
DATA.mkdir(parents=True, exist_ok=True)


def extract_job(row):
    from extract_depth_pose import extract
    from benchmark_rehab26 import crop_reference
    import numpy as np
    key = hashlib.sha256(row['clip'].encode()).hexdigest()[:20]
    clip, pose = DATA/(key+'.mp4'), DATA/(key+'.npz')
    provenance_file = DATA/(key+'.json')
    if not pose.exists():
        provenance = crop_reference(row, clip)
        raw, times, metadata = extract(str(clip), 0, (row['last_frame']-row['first_frame'])/30)
        np.savez_compressed(pose, raw=raw, timestamps=times, metadata=json.dumps(metadata))
        provenance_file.write_text(json.dumps(provenance), encoding='utf-8')
    return dict(row, pose_file=pose.relative_to(ROOT).as_posix(), provenance=json.loads(provenance_file.read_text()))


def main():
    import numpy as np
    with np.load(ROOT/'data/models/rehab26-v5-prepared.npz', allow_pickle=False) as cache:
        rows = json.loads(str(cache['metadata']))['records']
    results = json.loads((ROOT/'data/datasets/rehab26/local-holistic-holdout/manifest.json').read_text(encoding='utf-8'))
    assert len(results) == 37 and all(r['split'] == 'test' for r in results)
    (OUT/'extracciones.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
    with concurrent.futures.ProcessPoolExecutor(max_workers=3) as pool:
        futures = {pool.submit(extract_job, row): row for row in rows if row['split'] != 'test'}
        for future in concurrent.futures.as_completed(futures):
            row = futures[future]
            try:
                result = future.result()
            except Exception as error:
                result = dict(row, error=str(error))
            results.append(result)
            (OUT/'extracciones.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
            print(len(results), 181, row['clip'], 'OK' if 'pose_file' in result else 'FAIL', flush=True)


if __name__ == '__main__':
    main()
