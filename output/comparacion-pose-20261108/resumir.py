"""Operational coverage and geometry proxies, not landmark/depth accuracy."""
import html
import json
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
MODES = ['mp_pose_static','mp_holistic_static','mp_pose_video','yolo8n','yolo26n']
NAMES = {'mp_pose_static':'MediaPipe Pose · actual', 'mp_holistic_static':'MediaPipe Holistic · fondo actual',
         'mp_pose_video':'MediaPipe Pose · temporal', 'yolo8n':'YOLOv8n Pose', 'yolo26n':'YOLO26n Pose'}


def selected(frame, mode, side, n=3):
    ids = ([11,23,25,27] if side=='left' else [12,24,26,28]) if mode.startswith('mp_') else ([5,11,13,15] if side=='left' else [6,12,14,16])
    raw = frame['landmarks']
    return np.asarray([raw[i] for i in ids[:n]],dtype=float) if len(raw)>max(ids[:n]) else np.zeros((n,4))


def valid(points, threshold):
    return bool(np.isfinite(points).all() and (points[:,3]>=threshold).all() and
                (points[:,:2]>=0).all() and (points[:,:2]<=1).all())


def stats(case, frames, mode, side, threshold):
    mask = np.array([valid(selected(f,mode,side),threshold) for f in frames])
    count_mask = np.array([valid(selected(f,mode,side,4),threshold) for f in frames])
    lengths, normalized = [], []
    for f, input_frame, ok in zip(frames,case['frames'],mask):
        if not ok:
            lengths.append([np.nan,np.nan]); normalized.append(None); continue
        xy = selected(f,mode,side)[:,:2]*[input_frame['width'],input_frame['height']]
        torso,thigh = np.linalg.norm(xy[0]-xy[1]),np.linalg.norm(xy[1]-xy[2])
        lengths.append([torso,thigh])
        normalized.append((xy-xy[1])/torso if torso>=10 else None)
    lengths = np.array(lengths)
    collapse = np.zeros(len(frames),dtype=bool)
    for limb in range(2):
        values = lengths[:,limb]
        if np.isfinite(values).any():
            q = np.nanquantile(values,.9)
            collapse |= np.isfinite(values)&(values<max(10,q*.35))
    triples = []
    for i in range(1,len(frames)-1):
        if any(normalized[j] is None for j in (i-1,i,i+1)):
            continue
        if case['reference_bottom'] is not None and abs(frames[i]['seconds']-case['reference_bottom'])<=.4:
            triples.append(float(np.linalg.norm(normalized[i+1][2]-2*normalized[i][2]+normalized[i-1][2])))
    longest, current = 0,0
    for ok in mask:
        current=0 if ok else current+1;longest=max(longest,current)
    near = [i for i,f in enumerate(frames) if case['reference_bottom'] is not None and abs(f['seconds']-case['reference_bottom'])<=.4]
    return dict(valid_three=int(mask.sum()),valid_four=int(count_mask.sum()),total=len(frames),
                max_missing_seconds=round(longest*.1,3),collapsed_frames=int(collapse.sum()),
                near_bottom_valid=int(mask[near].sum()) if near else 0,near_bottom_total=len(near),
                bottom_knee_second_difference_median=float(np.median(triples)) if triples else None,
                bottom_knee_second_difference_n=len(triples))


def main():
    manifest = json.loads((OUT/'manifest.json').read_text())
    summary=[]; details=[]
    for mode in MODES:
        data=json.loads((OUT/f'{mode}.json').read_text())
        times=[];cold=[];per=[]
        for case, result in zip(manifest['cases'],data['cases']):
            assert case['case_id']==result['case_id'] and len(case['frames'])==len(result['frames'])
            assert [f['seconds'] for f in case['frames']]==[f['seconds'] for f in result['frames']]
            times.extend(f['ms'] for f in result['frames'][1:]);cold.append(result['frames'][0]['ms'])
            sides={side:stats(case,result['frames'],mode,side,.5) for side in ('left','right')}
            best=max(sides,key=lambda side:(sides[side]['valid_three'],sides[side]['valid_four']))
            row=dict(mode=mode,case_id=case['case_id'],reference_side=case['reference_side'],best_side=best,
                     common=sides[case['reference_side']],best=sides[best],strict=stats(case,result['frames'],mode,best,.65),
                     reference_bottom=case['reference_bottom'],multi_person_frames=sum(f['people']>1 for f in result['frames']))
            per.append(row);details.append(row)
        total=sum(r['common']['total'] for r in per)
        summary.append(dict(mode=mode,name=NAMES[mode],frames=total,clips=len(per),
            median_ms=float(np.median(times)),p95_ms=float(np.quantile(times,.95)),mean_ms=float(np.mean(times)),
            sequential_fps=1000/float(np.mean(times)),first_frame_median_ms=float(np.median(cold)),
            initialization_seconds=data['initialization_seconds'],package_version=data['package_version'],model_sha256=data['model_sha256'],
            common_three_pct=100*sum(r['common']['valid_three'] for r in per)/total,
            best_three_pct=100*sum(r['best']['valid_three'] for r in per)/total,
            best_four_pct=100*sum(r['best']['valid_four'] for r in per)/total,
            strict_best_three_pct=100*sum(r['strict']['valid_three'] for r in per)/total,
            bottom_pct=100*sum(r['common']['near_bottom_valid'] for r in per)/max(1,sum(r['common']['near_bottom_total'] for r in per)),
            bottom_frames=sum(r['common']['near_bottom_total'] for r in per),
            collapsed_frames=sum(r['common']['collapsed_frames'] for r in per),
            multi_person_frames=sum(r['multi_person_frames'] for r in per)))
    result=dict(scope='Operational confidence coverage and geometry proxies only. No manually annotated joint positions; no pose or depth accuracy claim.',
                caveats=['Confidence scores/visibility are not calibrated between model families.',
                         'Best side is retrospective per clip; common side was selected using pre-existing Holistic extractions.',
                         'Projected limb length changes and second differences may reflect actual motion/perspective, not detector error.',
                         'Seen local development intervals from eleven clips; identity groups are conservative, not verified people.',
                         'One sequential CPU pass per model; warm timings exclude first frame per clip, JPEG decode, HTTP and UI.',
                         'YOLO models select highest-confidence person; a visible person need not be the intended athlete.',
                         'No existing depth classifier was applied to YOLO coordinates and no application model was replaced.'],
                identity_groups=len({c['identity_group'] for c in manifest['cases']}),summary=summary,cases=details)
    (OUT/'summary.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    headers=['Detector','Mediana ms','p95 ms','Imágenes/s','3 articulaciones, lado común','3 articulaciones, mejor lado','Con tobillo','Fondo, lado común','Colapsos geométricos']
    rows=[]
    for r in summary:
        values=[r['name'],f"{r['median_ms']:.1f}",f"{r['p95_ms']:.1f}",f"{r['sequential_fps']:.1f}",f"{r['common_three_pct']:.1f}%",f"{r['best_three_pct']:.1f}%",f"{r['best_four_pct']:.1f}%",f"{r['bottom_pct']:.1f}%",str(r['collapsed_frames'])]
        rows.append('<tr>'+''.join('<td>'+html.escape(v)+'</td>' for v in values)+'</tr>')
    page='''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Comparación de detectores · 08/11/2026</title><style>body{font:16px/1.7 system-ui;background:#f5f7f4;color:#26372f;max-width:1450px;margin:auto;padding:35px}h1{line-height:1.2}table{border-collapse:collapse;background:white;font-size:13px}td,th{border:1px solid #d7dfd5;padding:12px;text-align:left}.scroll{overflow:auto}.note{background:#fff5da;padding:18px;border-left:4px solid #a58339}img{width:100%;height:auto}a{color:#245b48}</style><p>Atleta / Barra · Comparación local · 8 de noviembre de 2026</p><h1>MediaPipe frente a YOLO Pose</h1><p>11 clips, 342 imágenes idénticas, JPEG 75, lado máximo de 640 píxeles. Ejecución secuencial en CPU. Tres articulaciones: hombro, cadera y rodilla; el contador requiere además tobillo. Umbral operativo 0,5 para todas las familias.</p><p class="note"><strong>Estos porcentajes son cobertura, no precisión.</strong> Tener puntos visibles o confianza alta no demuestra que estén bien colocados. No disponemos de coordenadas articulares anotadas para calcular error. Esta comparación no mide precisión de profundidad; la integración posterior en la webcam se documenta en README.md.</p><div class="scroll"><table><thead><tr>'''+''.join('<th>'+h+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(rows)+'''</tbody></table></div><h2>Recomendación para este proyecto</h2><p><strong>Probar primero YOLOv8n Pose para la webcam.</strong> En esta muestra recupera muchas más posturas con un coste de inferencia cercano al MediaPipe actual. YOLO26n también mejora la cobertura, pero fue más lento y perdió al atleta en parte del caso de barra 08. MediaPipe temporal es la opción más rápida, aunque conserva más pérdidas de seguimiento. La comparación se realizó antes de la integración. Posteriormente se activó YOLOv8n en la webcam, manteniendo Holistic para el clasificador del fondo.</p><h2>Cómo interpretar la prueba</h2><ul><li>La mediana y p95 excluyen el primer fotograma de cada clip, la lectura JPEG y los costes de cámara y HTTP.</li><li>Las confianzas de YOLO y la visibilidad de MediaPipe no son probabilidades comparables. Se incluye también un análisis a 0,65 en summary.json.</li><li>El lado común procede de extracciones anteriores de Holistic. El mejor lado es el elegido a posteriori para cada detector y clip.</li><li>Un colapso geométrico es una longitud proyectada de torso o muslo inferior al 35% de su percentil 90, o menor de 10 píxeles. Puede deberse a perspectiva y no es una etiqueta humana de error.</li><li>Los intervalos son material de desarrollo ya visto. Las etiquetas de profundidad de Pedro no son anotaciones de articulaciones y no permiten medir precisión del detector.</li></ul><h2>Ejemplos visuales</h2><p>Esqueletos reales superpuestos a las mismas imágenes. Revise especialmente cadera y rodilla; una línea dibujada no demuestra exactitud.</p><img src="comparacion-1.jpg" alt="Comparación visual de tres casos"><img src="comparacion-2.jpg" alt="Comparación visual de otros tres casos"><h2>Datos reproducibles</h2><p><a href="summary.json">Resumen y métricas por caso</a> · <a href="manifest.json">Fuentes y huellas de las imágenes</a> · <a href="counter-comparison.json">Contador común</a></p><p>Fuentes de modelos: <a href="https://docs.ultralytics.com/tasks/pose/">Ultralytics Pose</a> y <a href="https://github.com/google-ai-edge/mediapipe/blob/master/docs/solutions/pose.md">MediaPipe Pose</a>. Se usaron los pesos YOLOv8n locales y YOLO26n del repositorio oficial de Ultralytics en Hugging Face, con revisión y SHA256 registradas. Imágenes locales de las fuentes documentadas del proyecto; no se ha ampliado su permiso de redistribución.</p></html>'''
    (OUT/'comparacion.html').write_text(page,encoding='utf-8')
    for row in summary:
        print(json.dumps(row),flush=True)


if __name__=='__main__':
    main()
