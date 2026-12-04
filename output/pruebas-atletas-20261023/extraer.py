"""Extract new videos with the same local detector as the application."""

import concurrent.futures
import json
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PYTHON = 'C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe'
POSE = ROOT/'data/datasets/athlete-tests-20261023/poses'
POSE.mkdir(exist_ok=True, parents=True)


def extract(row):
    dest = POSE/(row['sha256'][:24]+'.npz')
    if not dest.exists():
        with dest.with_suffix('.log').open('w', encoding='utf-8') as stream:
            try:
                result = subprocess.run([PYTHON, str(ROOT/'extract_depth_pose.py'), str(ROOT/row['file']),
                                         str(dest), '--start', '0', '--end', str(row['duration'])],
                                        cwd=ROOT, stdout=stream, stderr=stream, timeout=900)
            except subprocess.TimeoutExpired:
                return dict(file=row['file'], error='Extraction timeout')
        if result.returncode:
            return dict(file=row['file'], error='Extraction failed; local log retained')
    return dict(file=row['file'], pose=dest.relative_to(ROOT).as_posix())


def main():
    if (OUT/'catalogo.json').exists():
        rows = json.loads((OUT/'catalogo.json').read_text())
    else:
        import cv2
        rows = []
        for row in json.loads((OUT/'manifest.json').read_text()):
            path = ROOT/row['file']
            if path.suffix.lower() not in {'.mp4', '.mov'}:
                continue
            capture = cv2.VideoCapture(str(path))
            fps, frames = capture.get(cv2.CAP_PROP_FPS), capture.get(cv2.CAP_PROP_FRAME_COUNT)
            capture.release()
            if fps > 0 and frames > 0:
                rows.append(dict(row, duration=frames/fps, view='side' if '_side_' in path.stem else 'pending'))
    rows.sort(key=lambda r: (r['view'] != 'side', r['file']))
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(extract, row) for row in rows]
        for future in concurrent.futures.as_completed(futures):
            item = future.result()
            results.append(item)
            (OUT/'extracciones.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
            print(len(results), len(rows), Path(item['file']).name, 'OK' if 'pose' in item else 'FAIL', flush=True)


if __name__ == '__main__':
    main()
