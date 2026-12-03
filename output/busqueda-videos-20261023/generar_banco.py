"""Generar un catálogo local sin mostrar predicciones durante la revisión."""
import json
from pathlib import Path
OUT=Path(__file__).resolve().parent
rows=json.loads((OUT/'catalogo-videos.json').read_text(encoding='utf-8'))
byfile={r['file']:r for r in json.loads((OUT/'extraction-jobs.json').read_text())}
original_count=len(rows)
clips={r['file']:r for r in json.loads((OUT/'mmfit-clips.json').read_text())}
expanded=OUT/'mmfit-todas-series.json'
if expanded.exists():clips.update({r['file']:r for r in json.loads(expanded.read_text()) if 'error' not in r})
rows += [dict(r,license='CC-BY-4.0',synthetic=False) for r in clips.values()]
p=OUT/'previsualizaciones.json';previews={r['file']:r for r in json.loads(p.read_text()) if 'preview_file' in r} if p.exists() else {}
p=OUT/'diagnostico-modelos.json';diagnostic={r['file']:r for r in json.loads(p.read_text(encoding='utf-8'))['videos']} if p.exists() else {}
for row in rows:
 row['file']=row['file'].replace('\\','/');row['synthetic']=row.get('synthetic',False)
 repetitions=byfile.get(row['file'],{}).get('repetitions',[])
 if repetitions:row['repetitions']=[{k:v for k,v in r.items() if k in ('repetition_number','first_frame','last_frame')} for r in repetitions]
 elif row['file'] in diagnostic:row['proposals']=[dict(start=r['start'],end=r['end']) for r in diagnostic[row['file']]['intervals']]
 if row['file'] in previews:row['preview_file']=previews[row['file']]['preview_file']
payload=dict(original_count=original_count,derived_count=len(clips),rows=rows)
s=json.dumps(payload,ensure_ascii=False).replace('<','\\u003c');template=(OUT/'banco-template.html').read_text(encoding='utf-8');(OUT/'banco-videos.html').write_text(template.replace('__CATALOG__',s),encoding='utf-8')
print('Catalog records',len(rows),'previews',len(previews))
