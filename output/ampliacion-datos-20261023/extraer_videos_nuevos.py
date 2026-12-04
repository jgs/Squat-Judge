"""Extraer únicamente los vídeos descargados del nuevo lote, con el detector local."""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT/'data/datasets/mendeley-multiview-20261023'
PYTHON = Path('C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe')


def extract(row):
    pose = DATA/(Path(row['name']).stem+'-pose.npz')
    prior = DATA/'subject-001-pose.npz'
    if row['name'] == 'subject_001_squat_bad_side.mp4' and prior.exists():
        return dict(row, pose=str(prior.relative_to(ROOT)), extraction_end=32.0)
    stop = (row['frames']-1)/row['fps']
    if not pose.exists():
        command = [str(PYTHON), str(ROOT/'extract_depth_pose.py'), str(DATA/row['name']), str(pose),
                   '--start', '0', '--end', str(stop)]
        with pose.with_suffix('.log').open('w', encoding='utf-8') as log:
            result = subprocess.run(command, cwd=ROOT, stdout=log, stderr=log, timeout=240)
        if result.returncode:
            return dict(row, error='Extraction failed; see local log')
    print(row['name'], flush=True)
    return dict(row, pose=str(pose.relative_to(ROOT)), extraction_end=stop)


if __name__ == '__main__':
    rows = json.loads((DATA/'manifest.json').read_text())
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(extract, rows))
    (DATA/'extraction-manifest.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
