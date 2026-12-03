"""Auditoría final de archivos, reservas y trazabilidad; sin inferir etiquetas."""
import collections,csv,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
catalog=json.loads((OUT/'catalogo-videos.json').read_text(encoding='utf-8'));diag=json.loads((OUT/'diagnostico-modelos.json').read_text(encoding='utf-8'));extractions=json.loads((OUT/'extraction-results.json').read_text());clips=json.loads((OUT/'mmfit-todas-series.json').read_text());previews=json.loads((OUT/'previsualizaciones.json').read_text());checks=[]
def checked(name,condition):
 if not condition:raise AssertionError(name)
 checks.append(name)
checked('329 source video files; 324 unique byte hashes',len(catalog)==329 and len({r['sha256'] for r in catalog})==324)
checked('100 synthetic files kept separate',sum(bool(r.get('synthetic')) for r in catalog)==100)
for row in catalog:
 p=(ROOT/row['file']).resolve();checked('catalog file bytes '+p.name,p.is_relative_to(ROOT) and p.is_file() and p.stat().st_size==row['bytes'])
 checked('depth training exclusion '+p.name,row['training_depth_eligible'] is False)
checked('119 successful extractions',len(extractions)==119 and all('pose' in r and (ROOT/r['pose']).is_file() for r in extractions))
checked('119 completed diagnostic entries',diag['summary']['processed']==diag['summary']['expected']==len(diag['videos'])==119)
checked('No predictions for reserved or quarantined participants',all('predictions' not in item for video in diag['videos'] if video['evaluation_group']!='development' for item in video['intervals']))
checked('No predictions counted for exact duplicate copies',all('predictions' not in item for video in diag['videos'] if video.get('duplicate_of') for item in video['intervals']))
checked('No depth predictions in pending views',all('predictions' not in item for video in diag['videos'] if video['view']!='side' for item in video['intervals']))
checked('226 comparable intervals',sum('predictions' in item for video in diag['videos'] for item in video['intervals'])==226)
checked('64 MM-Fit sets from 21 sessions',len(clips)==64 and len({r['source_video'] for r in clips})==21 and not any('error' in r for r in clips))
for row in clips:
 p=ROOT/row['file'];checked('MM-Fit clip bytes '+p.name,p.stat().st_size==row['bytes'] and all(s['decoded'] for s in row['decode_samples']))
checked('127 successful display-only previews',len(previews)==127 and all('preview_file' in r and (ROOT/r['preview_file']).is_file() for r in previews))
for name,folder,artifact in [('v4','depth-mediapipe-v4-normalized-20261023','classifier.npz'),('mixed','depth-mixed-research-20261023','research-classifier.npz')]:
 p=ROOT/'data/models'/folder/artifact;checked('unchanged model hash '+name,hashlib.sha256(p.read_bytes()).hexdigest()==diag['model_sha256'][name])
with (OUT/'cola-etiquetado.csv').open(encoding='utf-8-sig') as f:queue=list(csv.DictReader(f))
checked('849 review intervals without fabricated labels',len(queue)==849 and all(not r['depth_label'] and not r['reviewer'] for r in queue))
result=dict(passed=len(checks),checks=checks,summary=dict(source_files=329,unique_source_hashes=324,synthetic_files=100,mmfit_sets=64,mmfit_session_files=21,mmfit_publisher_repetitions=sum(r['publisher_repetitions'] for r in clips),previews=127,diagnostic=diag['summary']),scope='Catalog size/provenance checks, actual model SHA checks and curation assertions. Per-download CRC/Git blob/MD5 verification is retained in source manifests; this audit does not claim independent depth labels.')
(OUT/'auditoria-final.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf-8');print('Passed',len(checks),json.dumps(result['summary']),flush=True)
