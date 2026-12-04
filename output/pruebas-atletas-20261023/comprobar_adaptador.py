"""Fresh per-repetition application extraction on one new publisher-valid interval."""

import json
import subprocess
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
rows = json.loads((OUT/'catalogo.json').read_text())
row = next(r for r in rows if Path(r['file']).stem == 'squat_side_m32_9_3')
annotation = row['annotations'][0]
assert annotation['label'] == 'rep'
python = 'C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe'
subprocess.run([
    python, str(ROOT/'evaluate_depth_video.py'), str(ROOT/row['file']),
    '--start', str(annotation['start']/row['fps']), '--end', str(annotation['end']/row['fps']),
    '--target-confirmed', '--side-view', '--bottom-visible', '--compare-candidate',
    '--pose-python', python, '--output', str(OUT/'adaptador-repeticion-nueva.json'),
], check=True, cwd=ROOT, timeout=600)
