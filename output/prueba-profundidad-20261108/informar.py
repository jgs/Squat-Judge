"""Generate an auditable report from actual API replay results."""
import json
from collections import Counter
from pathlib import Path

out=Path(__file__).resolve().parent
data=json.loads((out/'resultados.json').read_text(encoding='utf-8'))
names={'sufficient':'Suficiente','insufficient':'Insuficiente','uncertain':'No concluyente','not_evaluable':'No evaluable'}
lines=['# Prueba con vídeos locales — 8 de noviembre de 2026','',
'**Conclusión: el sistema todavía no es fiable como juez de profundidad en vídeos variados.** YOLO recupera articulaciones, pero la valoración sigue dependiendo de una segunda extracción con Holistic. Esta prueba no demuestra fiabilidad IPF ni valida una webcam física.','',
'## Material y procedimiento','',
'48 intervalos anotados de 13 archivos fuente, 936 fotogramas reales: 11 casos aportados con revisión de Pedro y 37 repeticiones de Vasil, en dos cámaras, de REHAB26. No son 48 atletas ni 48 vídeos independientes. Son fuentes ya vistas durante el desarrollo. Las etiquetas académicas de ejecución estándar y demasiado superficial no equivalen al criterio IPF.','',
'Se enviaron JPEG a 10 Hz, lado máximo de 640 px, a `/api/live/pose`, con YOLOv8n. El código JavaScript real del contador y del selector eligió ventanas de cinco imágenes distintas alrededor de la cadera más baja observada. `/api/live/depth` volvió a extraer Holistic y ejecutó el clasificador estático desplegado. No se cambiaron pesos, umbrales ni reglas para esta prueba. El muestreo controlado no reproduce las pérdidas y tiempos concurrentes de una webcam física.','',
'## Profundidad por intervalo','',
'Este diagnóstico permite seleccionar el fondo dentro de cada intervalo anotado sin exigir que el contador haya cerrado una repetición. Aísla la valoración de profundidad; no es el resultado del recorrido completo de webcam.','',
'| Referencia | Casos | Aciertos | Superficiales aceptadas | Suficientes rechazadas | No concluyentes | No evaluables |',
'|---|---:|---:|---:|---:|---:|---:|']
for title,key in [('Pedro, un solo revisor','pedro'),('REHAB26, un atleta / dos cámaras','rehab37')]:
    m=data['interval_depth'][key]
    lines.append(f"| {title} | {m['n']} | {m['correct']} | {m['false_acceptance']} | {m['false_rejection']} | {m['uncertain']} | {m['not_evaluable']} |")
lines+=['',
'REHAB26: de 31 repeticiones estándar, 26 se clasificaron correctamente y 5 no fueron evaluables. De 6 superficiales, se rechazaron 3, se aceptaron incorrectamente 2 y una quedó sin conclusión. Los 29 aciertos sobre 37 casos (78,4 %) incluyen esta muestra favorable y conocida; no son una precisión generalizable. Entre las 31 respuestas binarias hubo 29 coincidencias, pero ese porcentaje excluye seis abstenciones y no resume el comportamiento ante sentadillas superficiales.','',
'En Pedro, 2 intervalos no produjeron una ventana utilizable y los otros 9 perdieron seguimiento de articulaciones en la segunda extracción. No emitir una respuesta no cuenta como acierto, aunque tampoco sea una aceptación incorrecta. No se han descartado estos casos del denominador.','',
'## Contador y recorrido completo','',
'El contador real cerró 5 repeticiones en los 11 intervalos de Pedro; sus cinco solicitudes de profundidad quedaron no evaluables. No cerró ninguna en los 37 intervalos de REHAB26. Los recortes pueden omitir el inicio estable de pie y la vuelta completa; estos datos no permiten estimar la precisión del contador en series completas. No se introdujeron poses iniciales ficticias ni calibraciones inventadas para forzar conteos.','',
'## Calibración personal','',
'Antes de obtener los resultados se eligieron, por orden cronológico y etiqueta, una referencia suficiente y otra superficial para cada cámara de Vasil. Esas cuatro referencias se excluyeron de la comparación, dejando los mismos 33 casos para ambos criterios. No se sustituyeron referencias que fallaron.','',
'| Criterio, mismos 33 casos | Aciertos | Superficiales aceptadas | Suficientes rechazadas | No concluyentes | No evaluables |',
'|---|---:|---:|---:|---:|---:|']
for title,key in [('General','baseline_same_evaluation_cases'),('Con referencias personales','calibrated_evaluation_cases')]:
    m=data['personalized'][key]
    lines.append(f"| {title} | {m['correct']} | {m['false_acceptance']} | {m['false_rejection']} | {m['uncertain']} | {m['not_evaluable']} |")
lines+=['',
'Solo se pudo completar la calibración de la cámara 1. La referencia suficiente de la cámara 3 no fue evaluable y en ese grupo permaneció el criterio general. El ajuste no corrigió las dos falsas aceptaciones y añadió un rechazo y una duda. Dos referencias no garantizan una calibración mejor; no hay evidencia aquí para activarla automáticamente.','',
'## Decisión','',
'Mantener pesos y umbrales actuales sin anunciar mejora de precisión. No convertir abstenciones en veredictos seguros. El siguiente desarrollo justificado es eliminar la dependencia de Holistic mediante un clasificador entrenado y validado con características de YOLO compatibles, usando una separación de atletas y etiquetas de profundidad adecuadas. Cambiar directamente las coordenadas de entrada del clasificador actual no es válido. Para medir el conteo hacen falta series completas, que pueden ser vídeos grabados: no hace falta activar la cámara del usuario esta noche.','',
'## Resultados por caso','',
'| Caso | Etiqueta | Resultado | Índice del modelo | Repeticiones contadas |',
'|---|---|---|---:|---:|']
for row in data['rows']:
    score=row['result'].get('score_valid_reference')
    score='—' if score is None else f'{score:.3f}'
    lines.append(f"| {row['case_id']} | {names[row['label']]} | {names[row['result']['verdict']]} | {score} | {row['counter_count']} |")
lines+=['','El índice del modelo no es una probabilidad calibrada ni una certificación IPF.','',
'## Evidencia y reproducción','',
'`manifest.json`: intervalos, etiquetas, fuentes y hashes de cada imagen. `pose-api.json`: las 936 respuestas reales. `windows.json`: ventanas seleccionadas y eventos del contador. `depth-api.json`: resultados de 53 solicitudes lógicas (algunas reutilizan exactamente la misma ventana y otras carecen de ventana). `resultados.json`: métricas, calibraciones y respuestas completas.','',
'Ejecutar desde la raíz, con la aplicación local activa:','',
'```powershell',
'python output/prueba-profundidad-20261108/preparar.py',
'python output/prueba-profundidad-20261108/reproducir_pose.py',
'node output/prueba-profundidad-20261108/seleccionar.mjs',
'python output/prueba-profundidad-20261108/reproducir_fondo.py',
'node output/prueba-profundidad-20261108/resumir.mjs',
'python output/prueba-profundidad-20261108/verificar.py',
'python output/prueba-profundidad-20261108/informar.py',
'```','',
'Verificación superada: hashes de los 13 archivos fuente y 936 JPEG, cinco imágenes distintas y tiempos crecientes por ventana, cuatro referencias fuera de los 33 casos comparados y pesos sin cambios. Las imágenes de repetición son una caché local de esta prueba; las API no conservaron los fotogramas enviados.']
(out/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('README.md generado')
