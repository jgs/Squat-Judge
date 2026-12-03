"""Fetch pinned media for external evaluation; never execute downloaded code."""
import concurrent.futures
import hashlib
import json
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
DATA = ROOT / 'data/datasets/atletas-nuevos-20261023'


def fetch(job):
    repo, commit, row = job
    path = row['path']
    destination = DATA / repo / path
    destination.parent.mkdir(parents=True, exist_ok=True)
    url = f'https://raw.githubusercontent.com/{repo}/{commit}/' + urllib.parse.quote(path, safe='/')
    if not destination.exists():
        with urllib.request.urlopen(url, timeout=120) as response:
            content = response.read()
        if len(content) != row['size']:
            raise ValueError('Size mismatch: ' + path)
        digest = hashlib.sha1(f'blob {len(content)}\0'.encode() + content).hexdigest()
        if digest != row['sha']:
            raise ValueError('Git blob mismatch: ' + path)
        destination.write_bytes(content)
    content = destination.read_bytes()
    assert hashlib.sha1(f'blob {len(content)}\0'.encode() + content).hexdigest() == row['sha']
    return dict(file=destination.relative_to(ROOT).as_posix(), repo=repo, commit=commit,
                source=url, bytes=len(content), sha256=hashlib.sha256(content).hexdigest(),
                git_blob_sha1=row['sha'], training_approved=False,
                media_license='No explicit media license located; local inspection only')


def main():
    jobs = []
    for repo in ['Hantuch/BIOM9541-final', 'shong/squatcheck-v2', 'mmnasser2000/DepthChecker',
                 'nihar787airobotics/squat_dataset_publication', 'okupacolossal/SquatMlDetection']:
        inventory = json.loads((OUT / (repo.replace('/', '--') + '-tree.json')).read_text())
        for row in inventory['tree']:
            path = row['path']
            selected = path.lower().endswith(('.mp4', '.mov', '.meta.json')) and (
                repo != 'Hantuch/BIOM9541-final' or path.startswith('Documentation/')
                or path in ('Results/Deep_Side.mp4', 'Results/Shallow_Side.mp4')
            )
            if repo == 'nihar787airobotics/squat_dataset_publication':
                selected = path.startswith('data/raw/side/') or (
                    path.startswith('data/processed/segments/side/') and path.endswith('_repetitions.csv'))
                selected = selected and row['type'] == 'blob'
            if selected:
                jobs.append((repo, inventory['sha'], row))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(fetch, jobs))
    (OUT / 'manifest.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    print(json.dumps([(r['file'], r['bytes']) for r in rows], indent=2), flush=True)


if __name__ == '__main__':
    main()
