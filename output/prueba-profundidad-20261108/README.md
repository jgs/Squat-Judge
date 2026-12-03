# Prueba con vídeos locales — 8 de noviembre de 2026

**Conclusión: el sistema todavía no es fiable como juez de profundidad en vídeos variados.** YOLO recupera articulaciones, pero la valoración sigue dependiendo de una segunda extracción con Holistic. Esta prueba no demuestra fiabilidad IPF ni valida una webcam física.

## Material y procedimiento

48 intervalos anotados de 13 archivos fuente, 936 fotogramas reales: 11 casos aportados con revisión de Pedro y 37 repeticiones de Vasil, en dos cámaras, de REHAB26. No son 48 atletas ni 48 vídeos independientes. Son fuentes ya vistas durante el desarrollo. Las etiquetas académicas de ejecución estándar y demasiado superficial no equivalen al criterio IPF.

Se enviaron JPEG a 10 Hz, lado máximo de 640 px, a `/api/live/pose`, con YOLOv8n. El código JavaScript real del contador y del selector eligió ventanas de cinco imágenes distintas alrededor de la cadera más baja observada. `/api/live/depth` volvió a extraer Holistic y ejecutó el clasificador estático desplegado. No se cambiaron pesos, umbrales ni reglas para esta prueba. El muestreo controlado no reproduce las pérdidas y tiempos concurrentes de una webcam física.

## Profundidad por intervalo

Este diagnóstico permite seleccionar el fondo dentro de cada intervalo anotado sin exigir que el contador haya cerrado una repetición. Aísla la valoración de profundidad; no es el resultado del recorrido completo de webcam.

| Referencia | Casos | Aciertos | Superficiales aceptadas | Suficientes rechazadas | No concluyentes | No evaluables |
|---|---:|---:|---:|---:|---:|---:|
| Pedro, un solo revisor | 11 | 0 | 0 | 0 | 0 | 11 |
| REHAB26, un atleta / dos cámaras | 37 | 29 | 2 | 0 | 1 | 5 |

REHAB26: de 31 repeticiones estándar, 26 se clasificaron correctamente y 5 no fueron evaluables. De 6 superficiales, se rechazaron 3, se aceptaron incorrectamente 2 y una quedó sin conclusión. Los 29 aciertos sobre 37 casos (78,4 %) incluyen esta muestra favorable y conocida; no son una precisión generalizable. Entre las 31 respuestas binarias hubo 29 coincidencias, pero ese porcentaje excluye seis abstenciones y no resume el comportamiento ante sentadillas superficiales.

En Pedro, 2 intervalos no produjeron una ventana utilizable y los otros 9 perdieron seguimiento de articulaciones en la segunda extracción. No emitir una respuesta no cuenta como acierto, aunque tampoco sea una aceptación incorrecta. No se han descartado estos casos del denominador.

## Contador y recorrido completo

El contador real cerró 5 repeticiones en los 11 intervalos de Pedro; sus cinco solicitudes de profundidad quedaron no evaluables. No cerró ninguna en los 37 intervalos de REHAB26. Los recortes pueden omitir el inicio estable de pie y la vuelta completa; estos datos no permiten estimar la precisión del contador en series completas. No se introdujeron poses iniciales ficticias ni calibraciones inventadas para forzar conteos.

## Calibración personal

Antes de obtener los resultados se eligieron, por orden cronológico y etiqueta, una referencia suficiente y otra superficial para cada cámara de Vasil. Esas cuatro referencias se excluyeron de la comparación, dejando los mismos 33 casos para ambos criterios. No se sustituyeron referencias que fallaron.

| Criterio, mismos 33 casos | Aciertos | Superficiales aceptadas | Suficientes rechazadas | No concluyentes | No evaluables |
|---|---:|---:|---:|---:|---:|
| General | 27 | 2 | 0 | 0 | 4 |
| Con referencias personales | 25 | 2 | 1 | 1 | 4 |

Solo se pudo completar la calibración de la cámara 1. La referencia suficiente de la cámara 3 no fue evaluable y en ese grupo permaneció el criterio general. El ajuste no corrigió las dos falsas aceptaciones y añadió un rechazo y una duda. Dos referencias no garantizan una calibración mejor; no hay evidencia aquí para activarla automáticamente.

## Decisión

Mantener pesos y umbrales actuales sin anunciar mejora de precisión. No convertir abstenciones en veredictos seguros. El siguiente desarrollo justificado es eliminar la dependencia de Holistic mediante un clasificador entrenado y validado con características de YOLO compatibles, usando una separación de atletas y etiquetas de profundidad adecuadas. Cambiar directamente las coordenadas de entrada del clasificador actual no es válido. Para medir el conteo hacen falta series completas, que pueden ser vídeos grabados: no hace falta activar la cámara del usuario esta noche.

## Resultados por caso

| Caso | Etiqueta | Resultado | Índice del modelo | Repeticiones contadas |
|---|---|---|---:|---:|
| pedro-Caso-08 | Suficiente | No evaluable | — | 0 |
| pedro-Caso-11 | Suficiente | No evaluable | — | 0 |
| pedro-Caso-09 | Suficiente | No evaluable | — | 0 |
| pedro-Caso-01 | Insuficiente | No evaluable | — | 1 |
| pedro-Caso-05 | Suficiente | No evaluable | — | 1 |
| pedro-Caso-03 | Suficiente | No evaluable | — | 0 |
| pedro-Caso-10 | Insuficiente | No evaluable | — | 1 |
| pedro-Caso-06 | Suficiente | No evaluable | — | 0 |
| pedro-Caso-04 | Insuficiente | No evaluable | — | 0 |
| pedro-Caso-07 | Insuficiente | No evaluable | — | 1 |
| pedro-Caso-02 | Insuficiente | No evaluable | — | 1 |
| rehab-00 | Suficiente | No evaluable | — | 0 |
| rehab-01 | Suficiente | No evaluable | — | 0 |
| rehab-02 | Suficiente | No evaluable | — | 0 |
| rehab-03 | Insuficiente | No concluyente | 0.475 | 0 |
| rehab-04 | Suficiente | No evaluable | — | 0 |
| rehab-05 | Suficiente | No evaluable | — | 0 |
| rehab-06 | Suficiente | Suficiente | 0.987 | 0 |
| rehab-07 | Suficiente | Suficiente | 0.988 | 0 |
| rehab-08 | Suficiente | Suficiente | 0.992 | 0 |
| rehab-09 | Suficiente | Suficiente | 0.958 | 0 |
| rehab-10 | Insuficiente | Suficiente | 0.864 | 0 |
| rehab-11 | Suficiente | Suficiente | 0.994 | 0 |
| rehab-12 | Suficiente | Suficiente | 0.989 | 0 |
| rehab-13 | Suficiente | Suficiente | 0.994 | 0 |
| rehab-14 | Suficiente | Suficiente | 0.990 | 0 |
| rehab-15 | Suficiente | Suficiente | 0.991 | 0 |
| rehab-16 | Insuficiente | Suficiente | 0.651 | 0 |
| rehab-17 | Suficiente | Suficiente | 0.987 | 0 |
| rehab-18 | Suficiente | Suficiente | 0.990 | 0 |
| rehab-19 | Suficiente | Suficiente | 0.896 | 0 |
| rehab-20 | Suficiente | Suficiente | 0.787 | 0 |
| rehab-21 | Suficiente | Suficiente | 0.823 | 0 |
| rehab-22 | Insuficiente | Insuficiente | 0.172 | 0 |
| rehab-23 | Suficiente | Suficiente | 0.875 | 0 |
| rehab-24 | Suficiente | Suficiente | 0.870 | 0 |
| rehab-25 | Suficiente | Suficiente | 0.938 | 0 |
| rehab-26 | Suficiente | Suficiente | 0.946 | 0 |
| rehab-27 | Suficiente | Suficiente | 0.937 | 0 |
| rehab-28 | Insuficiente | Insuficiente | 0.262 | 0 |
| rehab-29 | Suficiente | Suficiente | 0.912 | 0 |
| rehab-30 | Suficiente | Suficiente | 0.894 | 0 |
| rehab-31 | Suficiente | Suficiente | 0.942 | 0 |
| rehab-32 | Suficiente | Suficiente | 0.943 | 0 |
| rehab-33 | Suficiente | Suficiente | 0.929 | 0 |
| rehab-34 | Insuficiente | Insuficiente | 0.323 | 0 |
| rehab-35 | Suficiente | Suficiente | 0.908 | 0 |
| rehab-36 | Suficiente | Suficiente | 0.933 | 0 |

El índice del modelo no es una probabilidad calibrada ni una certificación IPF.

## Evidencia y reproducción

`manifest.json`: intervalos, etiquetas, fuentes y hashes de cada imagen. `pose-api.json`: las 936 respuestas reales. `windows.json`: ventanas seleccionadas y eventos del contador. `depth-api.json`: resultados de 53 solicitudes lógicas (algunas reutilizan exactamente la misma ventana y otras carecen de ventana). `resultados.json`: métricas, calibraciones y respuestas completas.

Ejecutar desde la raíz, con la aplicación local activa:

```powershell
python output/prueba-profundidad-20261108/preparar.py
python output/prueba-profundidad-20261108/reproducir_pose.py
node output/prueba-profundidad-20261108/seleccionar.mjs
python output/prueba-profundidad-20261108/reproducir_fondo.py
node output/prueba-profundidad-20261108/resumir.mjs
python output/prueba-profundidad-20261108/verificar.py
python output/prueba-profundidad-20261108/informar.py
```

Verificación superada: hashes de los 13 archivos fuente y 936 JPEG, cinco imágenes distintas y tiempos crecientes por ventana, cuatro referencias fuera de los 33 casos comparados y pesos sin cambios. Las imágenes de repetición son una caché local de esta prueba; las API no conservaron los fotogramas enviados.
