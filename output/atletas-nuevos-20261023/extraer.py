"""Extract original videos once, with the application's isolated detector."""
import concurrent.futures
import hashlib
import json
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PYTHON = 'C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe'
DATA = ROOT / 'data/datasets/atletas-nuevos-20261023/poses'


def extract(row):
    dest = DATA / (row['sha256'][:24] + '.npz')
    if not dest.exists():
        with dest.with_suffix('.log').open('w', encoding='utf-8') as log:
            result = subprocess.run([PYTHON, str(ROOT/'extract_depth_pose.py'), str(ROOT/row['file']),
                                     str(dest), '--start', '0', '--end', str(row['duration'])],
                                    stdout=log, stderr=log, cwd=ROOT, timeout=900)
        if result.returncode:
            return dict(file=row['file'], error='Extraction failed; log retained')
    return dict(file=row['file'], pose=dest.relative_to(ROOT).as_posix(),
                pose_sha256=hashlib.sha256(dest.read_bytes()).hexdigest())


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    rows = [r for r in json.loads((OUT/'catalogo.json').read_text())
            if r['repo'] != 'Hantuch/BIOM9541-final']
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for future in concurrent.futures.as_completed([pool.submit(extract, r) for r in rows]):
            result = future.result()
            results.append(result)
            (OUT/'extracciones.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
            print(len(results), len(rows), Path(result['file']).name, 'OK' if 'pose' in result else 'ERROR', flush=True)


if __name__ == '__main__':
    main()
