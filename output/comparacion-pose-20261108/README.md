# Comparación MediaPipe / YOLO Pose · 08/11/2026

Recomendación: **probar YOLOv8n Pose como sustituto del detector de la webcam**, conservando MediaPipe como referencia durante la integración. En estos datos recupera muchas más posturas con una latencia de inferencia parecida a la del detector actual. YOLO26n también mejora la cobertura, pero aquí fue más lento y perdió más observaciones del caso de barra `Caso 08`. Durante esta comparación no se sustituyó ningún componente de la aplicación; la integración posterior se describe al final.

| Detector | Mediana de inferencia CPU | Imágenes con hombro, cadera y rodilla utilizables, lado común |
| --- | ---: | ---: |
| MediaPipe Pose actual, imágenes independientes | 42,4 ms | 48,5 % |
| MediaPipe Holistic actual del fondo | 50,1 ms | 48,5 % |
| MediaPipe Pose con seguimiento temporal | 24,6 ms | 58,8 % |
| YOLOv8n Pose | 47,0 ms | 93,9 % |
| YOLO26n Pose | 56,3 ms | 93,6 % |

**Cobertura no significa precisión.** Son puntos dentro del encuadre con visibilidad/confianza de al menos 0,5. Esas puntuaciones no están calibradas entre modelos. Con umbral 0,65 y mejor lado por detector, la cobertura es 48,0 % para MediaPipe actual, 58,8 % para temporal, 87,1 % para YOLOv8n y 92,7 % para YOLO26n. No existen coordenadas articulares anotadas para medir error. Las etiquetas de profundidad de Pedro no son anotaciones de articulaciones.

Se procesaron **342 JPEG idénticos de 11 intervalos**, procedentes de diez grupos conservadores de identidad, sin acreditar diez personas nuevas. Son datos de desarrollo ya vistos. Imágenes orientadas explícitamente, JPEG 75, lado máximo 640, muestreo a 10 Hz. Ejecución CPU con cinco procesos secuenciales, una pasada por modelo. MediaPipe 0.10.21 en Python 3.12; Ultralytics 8.4.50 y PyTorch 2.12.0+cpu en Python 3.11; YOLO con ocho hilos de PyTorch. Se excluyen el primer fotograma de cada clip, la decodificación JPEG, HTTP y la interfaz del resumen de velocidad. Esto no reproduce todos los costes de la webcam ni un benchmark repetido bajo carga controlada.

El lado común se seleccionó con las extracciones anteriores de Holistic; también se conserva el resultado con el mejor lado de cada detector. MediaPipe utiliza el umbral de detección de persona 0,6 de la aplicación; YOLO utiliza confianza de persona 0,25, y se selecciona la persona de mayor confianza. Son configuraciones operativas distintas, no umbrales de probabilidad equivalentes. La disponibilidad de los puntos se calcula a 0,5 y se contrasta a 0,65. En las 85 imágenes próximas al fondo de referencia disponible, la cobertura del lado común fue 50,6 % para MediaPipe actual, 64,7 % para temporal, 92,9 % para YOLOv8n y 89,4 % para YOLO26n. Ese fondo procede de observaciones anteriores del detector, no de una anotación humana del instante exacto.

La revisión visual de seis imágenes pareadas muestra pérdidas de postura de MediaPipe en los casos 05, 08 y 02; en el caso 04 sus puntos del torso están colocados de forma poco plausible. El seguimiento temporal recupera algunos de ellos. YOLOv8n y YOLO26n recuperan las piernas de los ejemplos de barra, aunque YOLO26n tampoco detecta al atleta en la imagen seleccionada del caso 08. Son observaciones cualitativas de una muestra elegida; no una medición exhaustiva ni una anotación de referencia.

El mismo contador sin modificar devuelve en estos intervalos 2 repeticiones con MediaPipe actual, 3 con MediaPipe temporal, 5 con YOLOv8n y 7 con YOLO26n. **Esos totales tampoco son aciertos:** algunos recortes no incluyen suficiente posición inicial/final y no hay una anotación independiente de los ciclos. Se guardan como comprobación de integración de los puntos comunes, no para elegir ganador por precisión de conteo.

Para integrar YOLO hay que adaptar el esquema de 17 puntos al contador. El clasificador de profundidad actual usa características extraídas con Holistic: no debe recibir puntos YOLO como si fueran intercambiables. La mejora del detector no demuestra una mejora del veredicto. La siguiente evaluación debe separar esos dos efectos y medir falsos positivos y negativos con etiquetas independientes.

## Artefactos

- [Informe visual](comparacion.html), [resumen completo](summary.json) y [métricas del contador](counter-comparison.json).
- Lámina 1 y lámina 2 (`comparacion-1.jpg`, `comparacion-2.jpg`): puntos reales sobre las mismas imágenes. No se distribuyen porque muestran a personas.
- `manifest.json`: intervalos, orientación de trabajo, lado, tiempos y SHA256 de cada JPEG y vídeo fuente.
- Un JSON por detector: puntos, tiempos y metadatos reales de ejecución.
- `verification.json`: 5.048 comprobaciones de integridad; no son pruebas de precisión.
- Pesos YOLO26n locales en `data/models/pose-comparison-20261108/`, revisión oficial de Hugging Face `070ac3c51435984d992ba92eb3f234daf4e4500d`. SHA256 `eb3bb8268828aeaf515cec23a4bfafd793944a86fe9af94ba7823609c14522a9`. El YOLOv8n existente tiene SHA256 `c6fa93dd1ee4a2c18c900a45c1d864a1c6f7aba75d84f91648a30b7fb641d212`.

## Reproducción

Desde la raíz del proyecto, ejecutar **secuencialmente**, sin mezclar los procesos de MediaPipe con TensorFlow:

```powershell
python output/comparacion-pose-20261108/benchmark_pose.py prepare
py -3.12 output/comparacion-pose-20261108/benchmark_pose.py mp_pose_static
python output/comparacion-pose-20261108/benchmark_pose.py yolo26n
py -3.12 output/comparacion-pose-20261108/benchmark_pose.py mp_pose_video
python output/comparacion-pose-20261108/benchmark_pose.py yolo8n
py -3.12 output/comparacion-pose-20261108/benchmark_pose.py mp_holistic_static
python output/comparacion-pose-20261108/resumir.py
node output/comparacion-pose-20261108/contadores.mjs
python output/comparacion-pose-20261108/visuales.py
python output/comparacion-pose-20261108/verificar.py
```

Los JPEG intermedios se conservan bajo `data/runtime/pose-compare-20261108/`. Se utiliza la licencia/condiciones originales de las fuentes del proyecto; generar este informe no concede permiso de redistribuir sus imágenes. Documentación primaria de los detectores: [Ultralytics Pose](https://docs.ultralytics.com/tasks/pose/) y [MediaPipe Pose](https://github.com/google-ai-edge/mediapipe/blob/master/docs/solutions/pose.md).

## Integración posterior en la aplicación

Por petición del usuario, la webcam utiliza ahora YOLOv8n Pose mediante `live_pose.py`. Sus puntos COCO se adaptan al contador y al visor; los puntos no estimados permanecen invisibles. Se agrupan cajas duplicadas cuando también coinciden las posiciones de cadera/rodilla; varias personas distintas pausan el contador. La selección y clasificación del fondo siguen separadas: las cinco imágenes reales se vuelven a extraer con Holistic, manteniendo el contrato del clasificador. No se han aplicado los pesos entrenados con Holistic directamente a los puntos YOLO.

`verificar_integracion.py` comprueba ambas rutas reales de la API y conserva `api-integrada-yolo-holistic-20261108.json`. El informe `integracion-yolo-20261108.json` contiene otra ejecución con 32 fotogramas reales, sin prueba de webcam física. La comprobación reutilizó inicialmente el nombre de un informe derivado de MediaPipe; se archivó la ejecución YOLO por separado y se volvió a ejecutar el control MediaPipe, cuyo JSON registra expresamente la regeneración del 08/11/2026 y no reproduce los tiempos históricos.
