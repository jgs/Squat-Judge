"""Create a development-only review queue; never infer depth labels."""

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
catalog = {r['file']: r for r in json.loads((OUT / 'catalogo-videos.json').read_text(encoding='utf-8'))}
diagnostic = json.loads((OUT / 'diagnostico-modelos.json').read_text(encoding='utf-8'))
queue = []
for video in diagnostic['videos']:
    row = catalog.get(video['file'])
    if not row or row.get('evaluation_group') != 'development' or row.get('duplicate_of') or row.get('synthetic'):
        continue
    for interval in video.get('intervals', []):
        if interval.get('agreement') not in {'disagree', 'inconclusive'}:
            continue
        queue.append({
            'file': row['file'], 'source_sha256': row['sha256'],
            'source_identity_group': row.get('source_identity_group'),
            'start': interval['start'], 'end': interval['end'],
            'label': None, 'reviewer': None, 'notes': None,
            'training_approved': False, 'independent_review_validated': False,
        })
result = {
    'schema': 'priority_manual_review_queue_v1',
    'scope': 'Development cases selected by model disagreement or abstention; not an unbiased evaluation sample.',
    'boundary_source': 'Existing proposals; reviewer must verify complete repetition and anatomical visibility.',
    'predictions_hidden': True, 'intervals': queue,
}
(OUT / 'revision-prioritaria.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'{len(queue)} development intervals, no inferred labels')
