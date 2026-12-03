"""Consolidar evidencia de evaluación; no genera etiquetas de referencia."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from evaluate_depth_video import evaluate

OUT = Path(__file__).resolve().parent / 'externa'
inventory = json.loads((OUT / 'inventario.json').read_text(encoding='utf-8'))
protocol = json.loads((OUT / 'protocolo-estres.json').read_text(encoding='utf-8'))
stress = [json.loads((OUT / (case['id'] + '-estres.json')).read_text(encoding='utf-8')) for case in protocol['cases']]
normal = [json.loads((OUT / (name + '-registro.json')).read_text(encoding='utf-8')) for name in ['rohan-rep1', 'rohan-rep2']]
exclusions = {
    'ATG_IMG_0441.mov': 'Plano oblicuo desde abajo; perfil lateral no confirmado',
    'pradnya.mp4': 'Vista posterior oblicua; perfil lateral no confirmado',
    'ngo-squat-demo.mp4': 'Vista frontal; perfil lateral no confirmado',
    'squat_no_errors10.mp4': 'Vista frontal oblicua; perfil lateral no confirmado',
    'squat_butt_wink10.mp4': 'Clip termina en el fondo, sin subida completa; plano oblicuo',
}
screening = []
for row in inventory:
    file = row['file']
    name = Path(file).name
    reason = ('Vista frontal; sin plano lateral confirmado' if file.startswith('OfficeSquat') else exclusions.get(name))
    if reason:
        result = evaluate(SimpleNamespace(target_confirmed=True, side_view=False, bottom_visible=True))
        assert result['status'] == 'No evaluable' and 'model_sha256' not in result
    else:
        result = {'status': 'Dos intervalos enviados al clasificador; véase protocolo.json'}
    screening.append(dict(file=file, sha256=row['sha256'], source=row['source'],
                          screening=reason or 'Perfil lateral revisado; dos repeticiones completas',
                          gate_result=result['status'], independent_depth_label=None,
                          model_executed_in_protected_flow=not bool(reason)))
(OUT / 'cribado.json').write_text(json.dumps(screening, ensure_ascii=False, indent=2), encoding='utf-8')
rows = []
for record in normal:
    case, result = record['case'], record['result']
    rows.append(dict(case=case['id'], file=case['file'], start=case['start'], end=case['end'],
                     scope='Perfil lateral; flujo protegido', label=result.get('label', result.get('reason')),
                     score=result.get('score_valid'), usable_frames=result.get('quality', {}).get('usable_frames'),
                     independent_depth_label='', seconds=record['elapsed_seconds']))
for record in stress:
    case = record['case']
    rows.append(dict(case=case['id'], file=case['file'], start=case['start'], end=case['end'],
                     scope='Estrés fuera de condiciones; no resultado del flujo protegido',
                     label=record.get('diagnostic_label', record.get('reason', record['diagnostic_status'])),
                     score=record.get('score_valid'), usable_frames=record.get('quality', {}).get('usable_frames'),
                     independent_depth_label='', seconds=record['elapsed_seconds']))
with (OUT / 'resultados.csv').open('w', encoding='utf-8-sig', newline='') as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
model = ROOT / 'data/models/depth-mediapipe-v3-visible-final/classifier.npz'
summary = dict(date='2026-10-23', downloaded_videos=len(inventory), unique_video_hashes=len({r['sha256'] for r in inventory}),
               source_groups=6, decoder_errors=sum('decoder_error' in r for r in inventory),
               screen_excluded_videos=sum(not r['model_executed_in_protected_flow'] for r in screening),
               protected_flow_videos=1, protected_flow_intervals=len(normal),
               protected_flow_labels=dict(Counter(r['result'].get('label', r['result']['status']) for r in normal)),
               stress_intervals=len(stress), stress_labels=dict(Counter(r.get('diagnostic_label', r['diagnostic_status']) for r in stress)),
               independent_depth_labels=0, external_accuracy=None, athlete_disjoint=None,
               model_sha256=hashlib.sha256(model.read_bytes()).hexdigest(), threshold=protocol['threshold'],
               weights_changed=False, training_performed=False)
(OUT / 'resumen.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(summary, ensure_ascii=True, indent=2))
