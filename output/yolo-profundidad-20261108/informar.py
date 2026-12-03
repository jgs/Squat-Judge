import json
from pathlib import Path

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
data=json.loads((OUT/'resultados.json').read_text())
old=json.loads((ROOT/'output/prueba-profundidad-20261108/resultados.json').read_text())
counter=json.loads((OUT/'contador.json').read_text())
lines=['# Candidata de profundidad YOLO — 08/11/2026','',
'**Decisión: no sustituir el modelo activo. La candidata acepta cuatro de las cinco superficiales etiquetadas por Pedro; queda solo para investigación.** La mejora en rehabilitación no se traslada al criterio que se pretende juzgar. El modelo anterior también tiene limitaciones importantes: conservarlo no demuestra que sea fiable.','',
'Se entrenó un clasificador nuevo de geometría en el fondo, específico para YOLOv8n. No se reentrenaron los pesos del detector de articulaciones. La candidata elimina la segunda extracción con Holistic. La aplicación conserva su criterio habitual por defecto; la candidata está disponible mediante una opción explícita.','',
'## Datos y separación','',
'181 intervalos de REHAB26: 108 de entrenamiento (Honza, Mima, Petra), 36 de validación (Terka) y 37 de prueba (Vasil, dos cámaras). Las personas y los archivos fuente no se comparten entre esos grupos. Se reutilizaron los vídeos locales; no fue necesario descargar más. Los casos de Pedro no se usan para ajustar pesos ni umbrales. Todos estos medios ya habían sido vistos durante el desarrollo: separar personas en este entrenamiento no convierte esta evaluación en una validación prospectiva independiente. Las etiquetas estándar/superficial de rehabilitación no certifican profundidad IPF.','',
'## Modelo','',
'JPEG75, lado máximo 640, muestreo a 10 Hz. El mismo selector JavaScript de la aplicación busca la cadera más baja observada y toma cinco imágenes reales. Solo se clasifica ese fondo. Se requieren hombro, cadera y rodilla visibles y estables en las cinco observaciones; varias personas o una ventana incompleta producen abstención.','',
'Regresión logística balanceada sobre seis medidas geométricas normalizadas en píxeles, invariantes a escala, traslación y reflexión horizontal. La normalización se aprende solo con entrenamiento. La selección de regularización y umbrales usa exclusivamente validación, bajo el protocolo fijado en `protocolo.json`, priorizando las falsas aceptaciones con requisitos mínimos de cobertura. No se usa el ángulo del contador como decisión de profundidad.','',
f"Entrenamiento utilizable: {data['model']['training_rows']}/108. Umbrales de rechazo/aceptación: {data['model']['lower_threshold']}/{data['model']['threshold']}. Hash del clasificador: `{data['model']['model_sha256']}`.",'',
'## Comparación en los mismos intervalos','',
'Diagnóstico del fondo por intervalo, separado de que el contador cierre la repetición. No equivale al recorrido completo de webcam. Las abstenciones permanecen en los denominadores.','',
'| Referencia / modelo | Casos | Aciertos | Superficiales aceptadas | Suficientes rechazadas | Dudas | No evaluables |',
'|---|---:|---:|---:|---:|---:|---:|']
for title,m in [('REHAB37 / anterior',old['interval_depth']['rehab37']),('REHAB37 / YOLO',data['test']),('Pedro / anterior',old['interval_depth']['pedro']),('Pedro / YOLO',data['pedro'])]:
    lines.append(f"| {title} | {m['n']} | {m['correct']} | {m['false_acceptance']} | {m['false_rejection']} | {m['uncertain']} | {m['not_evaluable']} |")
lines+=['',
'Los resultados por etiqueta están en `resultados.json`; la muestra contiene 31 casos estándar y solo 6 superficiales de Vasil, no 37 atletas. El índice del modelo no es una probabilidad calibrada.','',
'## Contador en series completas','',
'Primero se probaron tres vídeos completos de un repositorio ya descargado. La inspección visual posterior (`series-contacto.jpg`) confirmó un encuadre frontal: son pruebas de estrés fuera del plano lateral recomendado, no una validación del contador lateral. Se conservaron sus anotaciones temporales originales, sin inventar revisión independiente ni utilizarlos para entrenar.','',
'Después se añadieron dos series laterales de REHAB26 (Vasil y Petra, cámara 3): las primeras tres repeticiones estándar por orden temporal de cada fuente, con dos segundos de contexto real antes y después. Esta selección se fijó después de ver el problema frontal y antes de calcular los resultados laterales. Son medios conocidos; Petra también forma parte del entrenamiento del clasificador de profundidad, que es una tarea separada. El contador no se ha entrenado ni ajustado con estas series.','',
'En las cinco series se ejecutó el contador actual sin modificar reglas ni añadir posturas de pie ficticias. Las coincidencias se asignan una a una cuando el fondo detectado cae dentro del intervalo anotado de una repetición. No se inventan instantes de fondo de referencia para REHAB26.','',
'| Serie | Referencia del autor | Contadas | Coincidencias temporales | Omitidas | Extras |',
'|---|---:|---:|---:|---:|---:|']
for row in counter['rows']:
    lines.append(f"| {Path(row['source']).name} | {row['expected']} | {row['count']} | {row['matched']} | {row['missed']} | {row['extra']} |")
lines+=['',
'Esta es una prueba reproducida a 10 Hz con tiempo del vídeo; no se ha activado la cámara ni medido el comportamiento concurrente en un dispositivo físico. Los recuentos no validan profundidad IPF.','',
'## Disponibilidad y decisión','',
'Verificación de software: **277 pruebas Python superadas**. Una primera ejecución concurrente con la extracción agotó el límite de 3 segundos de una prueba de Streamlit; la suite completa pasó al repetirse sin extracción. La ruta real se probó con dos ventanas JPEG: coincidió con los cálculos guardados, lo que verifica la integración y no la exactitud de sus veredictos.','',
'La candidata se integra en `/api/live/depth` cuando el servidor arranca con `SQUAT_LIVE_DEPTH_MODEL=yolo`. Usa un worker YOLO separado del seguimiento; valida los contratos y hashes y no conserva imágenes. Con `holistic` o sin esa variable sigue el modelo anterior. No se ha cambiado el servidor activo a la candidata ni se han sustituido los pesos anteriores. No se cambia automáticamente la versión de producción tras una única evaluación pequeña y conocida.','',
'La selección numérica se guarda en `seleccion.json`, las predicciones por intervalo en `resultados.json`, la reproducción de la ruta real en `api-candidata.json` y el conteo en `contador.json`. `verificar.py` comprueba separación, fuentes, reproducibilidad numérica y conservación del modelo anterior.','',
'## Reproducción','',
'Desde la raíz, con Python del entorno YOLO:','',
'```powershell',
'python output/yolo-profundidad-20261108/extraer.py',
'node output/yolo-profundidad-20261108/seleccionar.mjs',
'python output/yolo-profundidad-20261108/entrenar.py',
'python output/yolo-profundidad-20261108/series.py',
'python output/yolo-profundidad-20261108/series_laterales.py',
'node output/yolo-profundidad-20261108/contar.mjs',
'python output/yolo-profundidad-20261108/verificar.py',
'python output/yolo-profundidad-20261108/verificar_api.py',
'python output/yolo-profundidad-20261108/informar.py',
'```','',
'Para una prueba manual de la candidata, cierre primero el servidor del proyecto, establezca `$env:SQUAT_LIVE_DEPTH_MODEL="yolo"` y arranque `python app.py`. El proceso de `verificar_api.py` selecciona esa opción solo para su prueba; no cambia la configuración del servidor que está abierto.']
(OUT/'README.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('README.md generado')
