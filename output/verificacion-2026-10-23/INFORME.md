# Verificación del 23 de octubre de 2026

El software supera las comprobaciones ejecutadas. El clasificador de profundidad ejecuta inferencias, pero su fiabilidad no está validada para uso real ni arbitraje.

## Comprobaciones actuales

- `python -m pytest -q`: 163 pruebas aprobadas.
- `npm test`: 37 pruebas aprobadas en 7 archivos.
- `python -m ruff check .` y `npm run lint`: sin errores.
- `npm run build`: compilación correcta.
- `python demo_sii.py --check`: 27 comprobaciones aprobadas en un historial sintético aislado. Resultado en `data/sii/runs/20261023-003758-7ced8320/verificacion.json`.
- Recarga real con TensorFlow del artefacto v3 y reproducción de las puntuaciones sobre las 36 observaciones de prueba existentes: diferencia máxima 1,1920928955078125e-07. Se verificaron las huellas del artefacto y la caché mediante `verify_depth_model.py`.
- Ejecución real del adaptador `depth_service.evaluate_clip`, incluyendo extracción MediaPipe y clasificación TensorFlow en el entorno Python 3.12 disponible. No se añadieron registros al historial real.

## Dos vídeos existentes: regresión, no prueba nueva independiente

| Vídeo | Resultado actual | Evidencia |
| --- | --- | --- |
| mikeSquat.MOV, intervalo completo | Compatible con la clase válida del conjunto local; puntuación 0,9834327102 | inferencia-mike.json |
| rclowangle1.mov, 0–2,3 s | No concluyente; puntuación 0,9518095851; giro aplicado 90° | inferencia-rclow.json |

Ambas salidas reproducen los resultados anteriores. El umbral es 0,9699823260. Las puntuaciones no son probabilidades calibradas. `competition_valid` permanece sin decidir en ambos casos.

## Limitaciones que impiden afirmar que funciona perfecto

La evaluación binaria interna reproducida con el umbral actual obtiene 23/36 aciertos (63,9 %): 18/18 etiquetas inválidas no aceptadas y solo 5/18 etiquetas válidas aceptadas. No acepta 13 de las 18 válidas. En la interfaz, algunas no aceptaciones pueden aparecer como abstenciones, por lo que esta exactitud binaria no describe por sí sola la política completa de resultados.

La prueba local ya fue observada durante el desarrollo, no está separada por atleta y sus etiquetas carecen de revisión independiente. Cero falsas aceptaciones en estas 18 etiquetas inválidas no demuestra ausencia de falsas aceptaciones futuras. Los dos vídeos anteriores son casos de desarrollo conocidos.

Quedan pendientes vídeos y atletas nuevos, etiquetas independientes, comparación de velocidad con una referencia independiente, pruebas con usuarios y comprobación física de cámara y voz en el dispositivo de presentación. En esta revisión no se probaron cámara ni micrófono reales ni se realizó un recorrido manual nuevo en navegador. Las pruebas automáticas y la demo sintética no sustituyen esas comprobaciones.

No se modificaron pesos, umbrales ni código de aplicación para obtener resultados favorables.
