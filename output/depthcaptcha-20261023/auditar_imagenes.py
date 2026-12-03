"""Inventory static depth references without converting ambiguity into binary labels."""

import collections
import hashlib
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
REPO = ROOT/'data/datasets/depthcaptcha-20261023/repository'
COMMIT = '43400e3439416cb9f96ee9383ca25c2baf510f35'
assert subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip() == COMMIT
tree = subprocess.check_output(['git', '-C', str(REPO), 'ls-tree', '-r', 'HEAD', 'images'], text=True)
git_entries = {line.split('\t', 1)[1]: line.split()[2] for line in tree.splitlines()}
rows = []
for path in sorted((REPO/'images').rglob('*.jpg')):
    blob = path.read_bytes()
    relative = path.relative_to(REPO).as_posix()
    git_sha = hashlib.sha1(f'blob {len(blob)}\0'.encode()+blob).hexdigest()
    assert git_sha == git_entries[relative]
    with Image.open(path) as original:
        image = ImageOps.exif_transpose(original).convert('RGB')
        image.load()
    label = path.parent.name
    assert label in {'good', 'bad', 'borderline'}
    thumb = image.copy()
    thumb.thumbnail((236, 200))
    canvas = Image.new('RGB', (240, 230), '#eef1ed')
    canvas.paste(thumb, ((240-thumb.width)//2, 0))
    ImageDraw.Draw(canvas).text((5, 207), f'{label}/{path.name}', fill='black')
    canvas.save(OUT/f'image-{len(rows):02d}.jpg')
    small = image.resize((9, 8)).convert('L')
    pixels = small.tobytes()
    dhash = sum(int(pixels[y*9+x] > pixels[y*9+x+1]) << (y*8+x) for y in range(8) for x in range(8))
    rows.append(dict(file=path.relative_to(ROOT).as_posix(), source_path=relative, source_label=label,
                     binary_depth_reference=1 if label == 'good' else 0 if label == 'bad' else None,
                     bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(), git_blob_sha1=git_sha,
                     decoded_pixel_sha256=hashlib.sha256(str(image.size).encode()+image.tobytes()).hexdigest(),
                     image_size=list(image.size), dhash=f'{dhash:016x}',
                     athlete_id=None, repetition_id=None, independent_review_validated=False,
                     training_approved=False, temporal_model_eligible=False))
duplicates = [dict(first=a['source_path'], second=b['source_path'], same_label=a['source_label'] == b['source_label'])
              for i, a in enumerate(rows) for b in rows[i+1:]
              if a['sha256'] == b['sha256'] or a['decoded_pixel_sha256'] == b['decoded_pixel_sha256']]
near = [dict(first=a['source_path'], second=b['source_path'], hamming=(int(a['dhash'], 16)^int(b['dhash'], 16)).bit_count())
        for i, a in enumerate(rows) for b in rows[i+1:]
        if (int(a['dhash'], 16)^int(b['dhash'], 16)).bit_count() <= 6]
for start in range(0, len(rows), 20):
    count = min(20, len(rows)-start)
    sheet = Image.new('RGB', (1200, 230*((count+4)//5)), '#eef1ed')
    for i in range(count):
        sheet.paste(Image.open(OUT/f'image-{start+i:02d}.jpg'), ((i%5)*240, (i//5)*230))
    sheet.save(OUT/f'contacto-{start//20+1}.jpg')
manifest = dict(source='https://gitlab.com/openpowerlifting/depthcaptcha', commit=COMMIT,
                counts=dict(collections.Counter(r['source_label'] for r in rows)),
                code_license='AGPL-3.0-or-later; third-party source code not executed or incorporated',
                image_rights='Original authors retain copyright; source states educational fair use, not an open image license',
                exact_or_pixel_duplicates=duplicates, near_duplicate_candidates=near,
                near_duplicate_scope='dHash candidates only, not verified shared identities or repetitions', rows=rows)
(OUT/'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print(json.dumps({k: v for k, v in manifest.items() if k != 'rows'}))
