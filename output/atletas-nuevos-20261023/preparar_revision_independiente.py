"""Build a prediction-free local review queue from existing, pinned videos."""
import hashlib
import json
import random
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def main():
    rows = []
    catalog = json.loads((OUT/'catalogo.json').read_text())
    for row in catalog:
        if row['cohort']:
            interval = next(r for r in row['annotations'] if r['rep']==3)
            rows.append(dict(file=row['file'],sha256=row['sha256'],duration=row['duration'],
                review_start=round(interval['start'],3), review_end=round(interval['end'],3),
                source_family='new_cohort', source_identity_group=row['participant_group'],
                license='Condiciones de los medios pendientes de verificación; evaluación local.',
                movement='bodyweight_squat'))
        elif row['repo']=='shong/squatcheck-v2' and Path(row['file']).name!='five-squats.mp4':
            rows.append(dict(file=row['file'],sha256=row['sha256'],duration=row['duration'],
                review_start=0, review_end=round((row['frames']-1)/row['fps'],3),
                source_family='barbell', source_identity_group='shong-conservative-session-group',
                license='Sin permiso explícito verificado para redistribuir los medios.',movement='barbell_squat'))
    old = json.loads((ROOT/'output/pruebas-atletas-20261023/catalogo.json').read_text())
    for row in old:
        if Path(row['file']).name not in ('squat2_side.mp4','mikeSquat.MOV','rcmedlowangle1.mov'):
            continue
        rows.append(dict(file=row['file'],sha256=row['sha256'],duration=row['duration'],
            review_start=0,review_end=round((row['frames']-1)/row['fps'],3),source_family='barbell',
            source_identity_group='03y-identity-unverified' if '/03y/' in row['file'] else 'rishic3-identity-unverified',
            license='Sin permiso explícito verificado para redistribuir los medios.',movement='barbell_squat'))
    random.Random(20261026).shuffle(rows)
    for index,row in enumerate(rows,1):
        assert hashlib.sha256((ROOT/row['file']).read_bytes()).hexdigest()==row['sha256']
        row.update(case_id=f'Caso {index:02d}',synthetic=False,view='side',
                   evaluation_group='development_seen',source_rights_verified=False,
                   source_identity_verified=False, training_approved=False,
                   proposals=[dict(start=row['review_start'],end=row['review_end'])])
    payload=dict(original_count=len(rows),derived_count=0,rows=rows)
    serialized=json.dumps(payload,ensure_ascii=False)
    assert all(word not in serialized for word in ('score_valid','predictions','shallow_reference','standard_reference'))
    (OUT/'catalogo-revision-independiente.json').write_text(serialized,encoding='utf-8')
    template=(ROOT/'output/busqueda-videos-20261023/banco-template.html').read_text(encoding='utf-8')
    template=template.replace('Banco de vídeos','Revisión independiente · 25 casos')
    template=template.replace('squat_video_manual_review_v1','squat_blind_review_20261026_v1')
    template=template.replace('observaciones-profundidad.json','revision-independiente-20261026.json')
    template=template.replace("row.file.split('/').pop()","row.case_id")
    template=template.replace("r.file.split('/').pop()","r.case_id")
    template=template.replace("$('start').value='0';$('end').value='';",
                              "$('start').value=String(row.review_start);$('end').value=String(row.review_end);")
    template=re.sub(r'(<select id="source">).*?(</select>)',
                    r'\1<option value="">Todos</option><option value="new_cohort">Sentadilla sin barra</option><option value="barbell">Sentadilla con barra</option>\2',
                    template,flags=re.S)
    template=template.replace('Los sintéticos se conservan aparte.',
        'Revisa por separado y sin consultar las respuestas de otro revisor ni las salidas del modelo. '
        'Esta cola incluye casos ya observados y seleccionados para investigar fallos: no estima precisión poblacional. '
        'Los cinco clips con barra no equivalen a cinco atletas ni traen etiquetas previas. '
        'Si un clip contiene varias repeticiones, selecciona exactamente una y documenta los límites. '
        'El segundo revisor debe recibir la misma selección. Los sintéticos se conservan aparte.')
    template=template.replace("payload.original_count+' archivos descargados y '+payload.derived_count+' series recortadas. Las copias y variantes siguen identificadas en el catálogo.'",
        "payload.original_count+' casos: 20 sin barra y 5 con barra. Sin predicciones ni etiquetas sugeridas. No cuentan como atletas nuevos.'")
    html=template.replace('__CATALOG__',serialized.replace('<','\\u003c'))
    (OUT/'revision-independiente.html').write_text(html,encoding='utf-8')
    protocol=dict(schema='barbell_external_evaluation_plan_v1', status='prepared_not_recorded_not_labelled',
        target_new_athletes=6,target_repetitions_per_athlete=4,target_total=24,
        planned_per_athlete=['two_clearly_sufficient','one_clearly_insufficient','one_near_boundary'],
        capture='Stable side camera, full athlete and unoccluded hip/knee surfaces, natural complete standing-to-standing repetitions. '
                'Use a comfortable load and normal supervision; no maximal or forced attempts requested.',
        identity='Assign participant/session IDs before creating clips. Keep all sessions of one person in the same split. '
                 'Verify no training overlap; filenames or aliases alone do not prove independence.',
        annotation='Two experienced reviewers independently label actual observed depth, not instructed condition. '
                   'Record bottom frame, anatomical evidence, view, visibility and uncertainty. Resolve disagreement before scoring. '
                   'Near-boundary clips may remain not_evaluable; do not force binary labels.',
        evaluation='Freeze model hashes/thresholds before inference. Do not train or tune on these participants. '
                   'Report per-person and per-class errors, false acceptances, abstentions and coverage on all 24 intended cases. '
                   'If no clear positive or negative references survive, do not estimate that class performance.',
        consent_and_rights='Use recordings with participant consent and permission for the stated evaluation use. '
                           'No new recording or permission is claimed by this plan.',
        independent_review_validated=False,training_approved=False)
    (OUT/'protocolo-barra-20261026.json').write_text(json.dumps(protocol,indent=2),encoding='utf-8')
    print('Prepared',len(rows),'unlabelled cases;',sum(r['movement']=='barbell_squat' for r in rows),'barbell clips')


if __name__=='__main__':
    main()
