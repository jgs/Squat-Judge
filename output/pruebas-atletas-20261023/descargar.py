"""Download pinned public media, verifying Git blob hashes; no third-party code runs."""

import concurrent.futures
import hashlib
import json
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
DATA = ROOT/'data/datasets/athlete-tests-20261023'


def fetch(job):
    repo, commit, row = job
    path = row['path']
    dest = DATA/repo.split('/')[0]/path
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f'https://raw.githubusercontent.com/{repo}/{commit}/'+urllib.parse.quote(path, safe='/')
    if not dest.exists():
        temp = dest.with_suffix(dest.suffix+'.part')
        with urllib.request.urlopen(url, timeout=120) as response, temp.open('wb') as stream:
            while block := response.read(1024*1024):
                stream.write(block)
        temp.replace(dest)
    content = dest.read_bytes()
    digest = hashlib.sha1(f'blob {len(content)}\0'.encode()+content).hexdigest()
    if len(content) != row['size'] or digest != row['sha']:
        raise ValueError('Published Git blob mismatch: '+path)
    return dict(file=dest.relative_to(ROOT).as_posix(), repo=repo, commit=commit,
                source=url, bytes=len(content), sha256=hashlib.sha256(content).hexdigest(),
                git_blob_sha1=digest, training_approved=False,
                license='No explicit media license found; local evaluation only, no redistribution/training')


def main():
    jobs = []
    for inventory in sorted(OUT.glob('*-inventory.json')):
        data = json.loads(inventory.read_text(encoding='utf-8'))
        jobs.extend((data['repo'], data['sha'], row) for row in data['tree'] if row['type'] == 'blob')
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for result in pool.map(fetch, jobs):
            results.append(result)
            (OUT/'manifest.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
            print(len(results), len(jobs), Path(result['file']).name, flush=True)


if __name__ == '__main__':
    main()
