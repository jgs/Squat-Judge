# Prueba con vídeos nuevos de Internet — 23/10/2026

**Conclusión: el modelo ejecuta inferencias en vídeos nuevos, pero esta prueba no demuestra una valoración fiable de profundidad. Las dos repeticiones laterales nuevas produjeron «No concluyente», aun con seguimiento suficiente. No se puede calcular una precisión externa con las etiquetas disponibles.**

## Qué se descargó y revisó

Se descargaron **68 vídeos de seis fuentes**, con 68 huellas SHA-256 distintas y sin duplicados exactos de los cinco vídeos externos anteriores. Los archivos de vídeo suman aproximadamente 222 MB; también se conserva el ZIP original de OfficeSquat. Todos se decodificaron con tiempos crecientes y se generaron montajes conservando la proporción original. La ausencia de duplicados binarios no prueba que no haya contenido visual compartido, ni que los atletas sean distintos de los del entrenamiento: ese conjunto no incluye identidades verificables.

| Fuente primaria | Archivos encontrados y descargados | Cribado para nuestro flujo |
| --- | ---: | --- |
| [OfficeSquat, descarga ofrecida por sus autores](https://www2.informatik.uni-hamburg.de/WTM/corpora/OfficeSquat.zip), descrito en el [artículo académico](https://www.frontiersin.org/journals/robotics-and-ai/articles/10.3389/frobt.2022.669719/full) | 62 AVI en el archivo descargado | Frontales; no cumplen el perfil lateral. El artículo describe 60 secuencias; se conserva la discrepancia con los 62 archivos efectivamente encontrados. |
| [ATG.AI — IMG_0441.mov](https://github.com/RanGlad12/ATG.AI/blob/main/IMG_0441.mov) | 1 | Plano oblicuo desde abajo; lateral no confirmado. |
| [Motion Mentor — vídeos de demostración](https://github.com/Piras2024/Motion-Mentor_Master-Thesis-Project/tree/main/demo/test_videos) | 2 | Uno frontal oblicuo; el otro termina en el fondo y no contiene una subida completa. |
| [Ejemplo de Pradnya1208](https://github.com/Pradnya1208/Squats-angle-detection-using-OpenCV-and-mediapipe_v1/blob/main/youTube_video.mp4) | 1 | Vista posterior oblicua. |
| [Exercise Correction — squat_demo.mp4](https://github.com/NgoQuocBao1010/Exercise-Correction/blob/main/demo/squat_demo.mp4) | 1 | Vista frontal. |
| [Squat Analysis Model — squat.mp4](https://github.com/rohanx01/Squat-Analysis-Model/blob/main/squat.mp4) | 1 | Perfil lateral con barra: dos repeticiones completas seleccionadas. Hay espejos y reflejos al fondo; el atleta principal es el visible en primer plano. |

Los medios se mantienen en `data/video-review/external-2026-10-23/`, excluido de Git. No se entrenó con ellos ni se añadieron al historial real. Las licencias MIT observadas en los repositorios son licencias de proyecto y no se interpretan como garantía independiente de todos los derechos sobre las personas o vídeos. No se redistribuyen vídeos ni se incluyen en el dossier de entrega. Los montajes y las poses extraídas son material local de revisión, también excluido mediante el `.gitignore` de la carpeta de evidencia.

## Modelo e intervalos fijados antes de ver resultados

Se mantuvieron el artefacto `depth-mediapipe-v3-visible-final`, el preprocesado de lado visible y el umbral **0,9699823260**. Huella de los pesos: `fafa3cbb693a454fc3921b0830a18c8e2ec51a36654e7b13fccba018421582ff`. Los protocolos conservan los casos y tiempos previos a la ejecución; los registros guardan sus huellas. No hubo reentrenamiento, cambio de umbral ni selección de un resultado favorable entre ejecuciones repetidas.

Se ejecutó la extracción real MediaPipe 0.10.21 y la inferencia TensorFlow en el entorno Python 3.12 disponible. Se emplearon las marcas temporales del decodificador, con la corrección de orientación existente. Las puntuaciones no son probabilidades calibradas.

## Resultado del flujo protegido: dos repeticiones de un vídeo nuevo

| Intervalo del vídeo de Squat Analysis Model | Seguimiento utilizable | Puntuación de clase válida | Resultado | Tiempo de ejecución local |
| --- | ---: | ---: | --- | ---: |
| 8,5–12,1 s | 108/108 fotogramas | 0,414662 | No concluyente | 23,6 s |
| 15,0–18,5 s | 105/105 fotogramas | 0,475669 | No concluyente | 25,3 s |

Son dos observaciones del mismo vídeo y atleta, no dos personas independientes. No disponemos de etiquetas de profundidad revisadas por evaluadores independientes. Por tanto, no se presentan como aciertos, fallos, precisión del 0 % ni validación arbitral. El seguimiento funciona en estos dos intervalos, pero no basta para obtener un juicio concluyente.

Los otros **67 archivos** quedaron fuera del flujo protegido por encuadre o integridad de la repetición. Se verificó la abstención temprana al dejar sin confirmar el plano lateral. **Esto no es detección automática de cámara frontal:** la comprobación depende de la revisión y declaración de quien usa la interfaz. No se ejecutó la red en esos 67 vídeos a través del flujo protegido.

## Prueba de estrés adicional: 14 intervalos fuera de condiciones

Para examinar qué puede pasar si se alimenta la red con entradas no aptas, se ejecutó un diagnóstico separado: nueve intervalos frontales de OfficeSquat, dos oblicuos de Pradnya1208, dos oblicuos de ATG.AI y uno frontal oblicuo de Motion Mentor. Este script llama al extractor, al preprocesado y a la red directamente; **no modifica ni desactiva las comprobaciones de la aplicación**, y sus salidas no son valoraciones admitidas por el flujo protegido.

| Resultado de la red en este diagnóstico | Intervalos |
| --- | ---: |
| Clase local inválida | 9 |
| No concluyente | 3 |
| Clase local válida | 2 |

Los tres intervalos OfficeSquat denominados `corr` reciben puntuaciones bajas (0,007–0,015) y la clase local inválida. Los dos intervalos oblicuos de Pradnya1208 reciben puntuaciones superiores a 0,998 y la clase local válida. Los dos ATG.AI quedan sin conclusión. El clip frontal oblicuo de Motion Mentor denominado `no_errors` recibe clase local inválida.

Estas diferencias advierten de respuestas potencialmente engañosas cuando no se cumplen las condiciones de entrada. **No permiten atribuir causalmente el resultado al ángulo**, porque también cambian sujeto, ejercicio, segmentación y dominio. Los intervalos de estrés no tienen confirmación de repetición completa ni etiquetas independientes de profundidad; algunos son recortes de secuencias más largas. `correct`, `high`, `low`, `butt_wink` o `no_errors` de las fuentes no se convirtieron en etiquetas IPF. No se calcula exactitud, falsas aceptaciones ni falsos rechazos externos sobre esos nombres.

## Qué se puede afirmar y qué falta

- El modelo y su cadena de extracción ejecutan análisis reales sobre vídeos nuevos. Se completaron **16 intervalos**: dos dentro del flujo protegido y catorce de estrés fuera de condiciones.
- El flujo protegido obtuvo dos abstenciones por incertidumbre, pese a un seguimiento completo; no se ha demostrado un juicio útil y fiable en estos ejemplos nuevos.
- Los controles de calidad de puntos no comprueban automáticamente el plano de cámara, la identidad de la persona, la integridad de una repetición ni la semántica correcta de las clases aprendidas.
- No hay precisión externa estimable: faltan etiquetas específicas de profundidad, revisión independiente e identidades para separar atletas. Tampoco se ha medido precisión de velocidad: estos vídeos no aportan una referencia espacial y temporal independiente.
- Para mejorar la fiabilidad hace falta un conjunto lateral con repeticiones completas, casos profundos/altos/al límite, etiquetas específicas revisadas y particiones por atleta. Cualquier ajuste posterior debe reservar una prueba nueva: los vídeos vistos en esta auditoría pasan a ser casos de desarrollo y regresión.

## Evidencia y reproducción

- [Resultados de los 16 intervalos en CSV](externa/resultados.csv).
- [Resumen verificable](externa/resumen.json), [inventario de vídeos y fuentes](externa/inventario.json) y [cribado de los 68 archivos](externa/cribado.json).
- [Protocolo lateral](externa/protocolo.json) y [protocolo de estrés](externa/protocolo-estres.json), fijados antes de cada ejecución.
- [Revisiones de los repositorios consultadas](externa/revisiones-fuentes.json). Los SHA-256 del inventario identifican los bytes realmente descargados; las ramas `main` pueden cambiar.
- Scripts de la auditoría en esta carpeta. `auditoria_externa.py prepare` reconstruye inventario y montajes con los vídeos locales. Los ejecutores de inferencia rechazan sobrescribir sus resultados: para repetir la evaluación hay que conservar esta ejecución y preparar una carpeta nueva.

No se modificó código de la aplicación, pesos, umbral ni historial real. Los JSON de resultado mantienen `competition_valid` sin decidir.
