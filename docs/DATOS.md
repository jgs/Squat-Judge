# Datos, procedencia y revisión

Los medios y pesos están en `data/`, excluidos de Git. Los manifiestos, resultados originales y scripts reproducibles se mantienen en `output/`. Los comandos de esta guía se ejecutan desde la raíz del proyecto. La documentación se consolida aquí; no se han eliminado los datos ni los resultados de los experimentos.

## Colecciones disponibles y condiciones publicadas

| Fuente | Material local | Condiciones y uso actual |
| --- | --- | --- |
| [REHAB26](https://zenodo.org/records/23018128) | Diez vídeos y poses; 181 intervalos seleccionados de cinco personas, correcta frente a `ERR_SHALLOW_SQUAT` | CC BY-NC 4.0 según el registro. Referencia académica, no IPF. Es la fuente del entrenamiento v6 con Holistic local. |
| [SQUAT35](https://zenodo.org/records/19550070) | 334 secuencias elegibles, 28 identificadores reales en los CSV; vídeos originales no publicados | CC BY 4.0. Se excluyeron diez ejemplos de otro error y copias entre ZIP. Sus dimensiones originales desconocidas impiden usarlo en el entrenamiento isotrópico v6. |
| [Mendeley multivista v3](https://data.mendeley.com/datasets/kgbb3yn47p/3) | 150 MP4: 50 laterales, 50 frontales y 50 diagonales; 25 identificadores | CC BY 4.0. `good/bad` es técnica general, no profundidad. Cribado, duplicados y reservas documentados abajo. |
| [REHAB24](https://zenodo.org/records/13305826) | 18 vídeos Ex6: nueve grabaciones con dos cámaras; 195 repeticiones publicadas | CC BY-NC 4.0 según el registro oficial, aunque fuentes secundarias indiquen CC0. Sus etiquetas generales no entrenan profundidad. |
| [MM-Fit](https://zenodo.org/records/7672767) y [anotaciones](https://mmfit.github.io/) | Cuatro sesiones completas y 64 series derivadas de las 21 sesiones enumeradas; 639 repeticiones indicadas en CSV | CC BY 4.0. Aporta límites y conteo, sin calificar profundidad; sesiones no equivalen a personas. |
| [Agregado de ejercicio de RickyRiccio](https://huggingface.co/datasets/RickyRiccio/Real_Time_Exercise_Recognition_Dataset) | 147 vídeos de sentadillas: 47 reales y 100 sintéticos, con sus 100 JSON | Declara CC BY-NC-SA 4.0, pero hay medios de terceros y marcas de agua sin derechos individuales verificados. Fuera de entrenamiento de profundidad. |
| [Muestras de luz y oclusiones](https://github.com/mabdullah1010/real-time-squat-correction-cv) | Diez MOV y JSON con 55 repeticiones; el README anuncia 53 | Sin licencia explícita de medios. Inspección local; planos frontales/oblicuos y razones de invalidez no equivalen a etiquetas IPF. |
| [CFRep](https://github.com/lc-leonardo/CFRep) | 22 vídeos, 270 etiquetas de repetición; ocho JSON laterales y CSV | Sin licencia explícita de medios localizada. Evaluación local, no entrenamiento. `no-rep` combina profundidad y extensión: no se transforma automáticamente en superficial. |
| [DepthCaptcha](https://gitlab.com/openpowerlifting/depthcaptcha) | 41 fotografías, 20 `good`, 13 `bad` y ocho `borderline` | El código es AGPLv3+; las imágenes conservan copyright y el autor declara uso educativo bajo fair use, no licencia abierta de fotos. Solo referencia y percepción estática; no se fabrican secuencias con ellas. |
| [DepthCheck, vídeos](https://github.com/rishic3/DepthCheck) y [03y, powerlifting](https://github.com/03y/pose-estimation-for-powerlifting) | 13 y siete clips de ejemplo, respectivamente | Sin licencia explícita de medios localizada ni etiqueta independiente de profundidad. Evaluación local, sin entrenamiento ni redistribución de vídeos. |
| [Dual-View Squat Movement Dataset](https://github.com/nihar787airobotics/squat_dataset_publication) | 20 vídeos laterales y 20 CSV de límites: 100 ciclos, 20 identificadores de participante | README: personas sin entrenamiento de gimnasio; no atletas de competición. El archivo de licencia está vacío y el README indica condiciones pendientes. Solo evaluación local; sin entrenamiento ni redistribución. No aporta verdad experta de profundidad. |
| [squatcheck-v2](https://github.com/shong/squatcheck-v2), [DepthChecker](https://github.com/mmnasser2000/DepthChecker) y [SquatMlDetection](https://github.com/okupacolossal/SquatMlDetection) | Tres, uno y cinco vídeos de muestra, respectivamente; dos JSON de cámara en squatcheck-v2 | Sin permiso explícito verificado para medios; evaluación local. Los recortes relacionados se agrupan y no se suman como personas nuevas. Vistas traseras, tutoriales editados y orientación lateral incorrecta se excluyen de inferencia de profundidad. |
| [BIOM9541](https://github.com/Hantuch/BIOM9541-final) | Un vídeo de documentación caminando y dos animaciones OpenSim | Descargados para inspeccionar: no son tres vídeos reales de sentadillas y se excluyen de la prueba de profundidad. |
| Colección local inicial | 240 secuencias MediaPipe `Invalid/Valid` | No documenta identidad, FPS ni licencia original. Experimentos históricos, no prueba independiente por atleta ni referencia IPF. |

Los nombres de las fuentes no garantizan el número de personas. SQUAT35 anuncia 35 y Mendeley 26, pero se informa el contenido real descargado. Tampoco se asume que una licencia de código cubra imágenes o vídeos.

Créditos: Duddela Sai Prashanth, Priya Kamath, Rakshith Bhandary, S Ashlesh Pai, Pratham PN, Advith P y Abhishek Mashetty (Mendeley); Andrej Černek, Jan Sedmidubsky, Petra Budikova, Miriama Jánošová, Lukáš Katzer y Michal Procházka (REHAB24); David Strömbäck, Sangxia Huang y Valentin Radu (MM-Fit, DOI 10.1145/3432701); Yao, Dai y Xiong (SQUAT35); Lucas Alves y colaboradores (CFRep/RepVal). REHAB26 debe citarse junto a su [trabajo asociado](https://arxiv.org/abs/2609.35726). Se conserva la atribución de RickyRiccio al agregado e Infinity AI a sus sintéticos, con las comprobaciones individuales pendientes.

## Ubicación en disco

Todas las rutas siguientes son relativas a `data/datasets/`:

- `rehab26/`: vídeos, anotaciones y poses originales. `isotropic-local/` contiene las extracciones de entrenamiento/validación y sus clips; `local-holistic-holdout/` conserva las 37 referencias locales de comparación.
- `squat35/`: CSV y cachés de las mezclas anteriores.
- `mendeley-multiview-v3-20261023/videos/`: 150 MP4 y archivo fuente. `mendeley-multiview-20261023/` conserva las siete muestras de la versión 1.
- `rehab24/Ex6/`: 18 vídeos.
- `mmfit-20261023/`: cuatro sesiones completas, CSV oficiales y `squat-clips/` con las 64 series.
- `hf-exercise-20261023/`: 47 vídeos reales, 100 sintéticos y metadatos.
- `github-squat-stress-20261023/`: diez MOV y referencia original del autor.
- `athlete-tests-20261023/`: lote posterior de 42 archivos de vídeo, anotaciones y poses de CFRep y los dos repositorios de ejemplos.
- `depthcaptcha-20261023/`: copia del repositorio fijada y `static-poses.npz`.
- `atletas-nuevos-20261023/`: 32 archivos de vídeo inspeccionados de cinco repositorios, 20 CSV de límites y dos JSON; 122.661.987 bytes en total. Incluye los descartes, que no se cuentan como sentadillas ni atletas nuevos. `poses/` conserva seguimiento completo y `fresh-third-reps/` las 20 extracciones con detector reiniciado. Versiones, hashes, exclusiones y resultados están en `output/atletas-nuevos-20261023/`.
- `video-previews-20261023/`: 127 derivados H.264 para reproducción; `expanded-poses-20261023/`: 119 extracciones del banco ampliado.

Las primeras exploraciones están en `data/video-review/`. El lote de 68 archivos de seis fuentes incluye 62 de OfficeSquat y ejemplos de ATG.AI, Motion Mentor, Pradnya1208, Exercise Correction y Squat Analysis Model. Se mantiene sin etiquetas nuevas de profundidad. La [evidencia original](../output/verificacion-2026-10-23/INFORME_EXTERNO.md) distingue pruebas protegidas de inspecciones de estrés.

## Recuentos, integridad y solapamientos

El lote ampliado contiene **329 archivos publicados**, de los cuales 100 son sintéticos; hay 324 contenidos SHA-256 distintos. Las **64 series MM-Fit son derivados**, no 64 fuentes humanas nuevas. El banco contiene 393 entradas. Las previsualizaciones no aumentan el número de muestras.

El lote posterior tiene **42 vídeos**, 606.867.796 bytes; cinco son copias exactas de medios ya locales. Son 37 archivos nuevos, no 37 personas. Las imágenes DepthCaptcha son otro tipo de material y no se suman como repeticiones temporales. No se anuncia un total acumulado que ignore solapamientos entre versiones o repositorios.

Se verificaron tamaños, CRC de miembros ZIP cuando corresponde, hashes locales y objetos Git en los repositorios fijados. Los cuatro vídeos completos MM-Fit tienen MD5 oficial verificado. Para las demás sesiones solo se descargaron los fragmentos de sentadillas: el MD5 del vídeo completo figura como referencia, no como comprobación realizada. La huella del ZIP agregado de Hugging Face fue publicada por el alojamiento, no recalculada descargando el archivo entero.

### Duplicados y reservas de Mendeley

- Los laterales `good` de 005/006 son idénticos y sus `bad` también. Se agrupan ambos identificadores en todas sus vistas.
- El diagonal 003 aparece con etiquetas `good` y `bad` sobre el mismo archivo.
- El lateral `good` de 015 es el lateral `bad` de 026. Ambos identificadores se ponen en cuarentena; 015 ya se había observado.
- El lateral 023 aparece con ambas etiquetas. Una sola copia cuenta para predicciones.

Los 25 identificadores producen 23 grupos conservadores, sin verificar identidades reales. No existe el identificador 025 en este contenido. Los siete nombres ya presentes de la versión 1 tienen codificaciones distintas en v3 y no se cuentan como siete grabaciones independientes adicionales.

Mendeley **018–024** y REHAB24 **7, 8 y 9** permanecen reservados sin predicciones de profundidad en el diagnóstico original. Ni las cuarentenas ni las reservas se incorporan automáticamente al entrenamiento.

### CFRep y DepthCaptcha

CFRep `squat_side_m2_9_3` tiene intervalos que se solapan en los fotogramas 164–165; ese vídeo queda fuera de la referencia temporal. Los otros siete laterales aportan 84 intervalos: 74 `rep` y diez `no-rep`. `m32` no se certifica como una persona adicional a `m3`.

DepthCaptcha no tiene duplicados exactos o de píxeles; dHash tampoco detectó pares con distancia ≤ 6. La revisión visual identifica contenido relacionado por vestimenta y escenario en `bad/0009`–`good/0010` y `borderline/0006`–`good/0017`–`good/0019`. Mantener esos grupos juntos en cualquier futura partición. No se certifican identidades o intentos ni se presenta el agrupamiento como exhaustivo. Holistic detectó postura en 38 de las 41 fotos; eso no son 38 clasificaciones de profundidad correctas ni confirma al levantador objetivo.

## Banco de revisión y anotaciones

El [banco local](../output/busqueda-videos-20261023/banco-videos.html) permite filtrar fuentes y planos, revisar vídeo, seleccionar intervalos y exportar observaciones JSON. No muestra predicciones durante el etiquetado; los nombres originales pueden contener etiquetas generales, así que no se presenta como un estudio completamente ciego. La independencia de revisores debe organizarse por separado.

Las exportaciones llevan `training_approved: false` e `independent_review_validated: false`; no escriben el historial del atleta. Los sintéticos no se etiquetan como evidencia humana. Las 127 previsualizaciones son solo reproducción, no la entrada de inferencia. El visor integrado bloqueó la previsualización `file:`; se verificó la lógica con nueve pruebas DOM aisladas, sin eludir ese bloqueo ni afirmar una revisión visual del banco.

`entrenamiento/manual_depth_review.py` contrasta archivo, huella, tiempos y procedencia con el catálogo. Detecta desacuerdos, revisiones contradictorias y exportaciones repetidas: dos alias distintos no prueban independencia. Mantiene reservas, duplicados y cuarentenas aunque una exportación diga otra cosa. Solo agrupa intervalos con límites exactamente iguales; los demás requieren conciliación.

```powershell
python entrenamiento/manual_depth_review.py --catalog output/busqueda-videos-20261023/catalogo-videos.json --observations revision-ana.json revision-luis.json --output output/busqueda-videos-20261023/auditoria-anotaciones.json
```

Los JSON de revisores deben existir. No se han simulado anotaciones humanas. Las series MM-Fit derivadas requieren un catálogo con sus propios metadatos para esta auditoría. La [cola prioritaria](../output/busqueda-videos-20261023/revision-prioritaria.json) tiene 24 casos de desarrollo con discrepancia/abstención, sin predicciones ni etiquetas sugeridas; no es una muestra imparcial para estimar precisión.

## Evidencias originales que se conservan

| Carpeta | Evidencia |
| --- | --- |
| [Ampliación inicial](../output/ampliacion-datos-20261023/) | Planes, entrenamiento de mezcla, manifiestos y regresión |
| [Banco ampliado](../output/busqueda-videos-20261023/) | Catálogo, duplicados, identidades conservadoras, reservas, diagnósticos y auditorías |
| [Pruebas con atletas](../output/pruebas-atletas-20261023/) | 42 medios, extracciones, 90 intervalos/89 inferibles, fallo de transferencia y sensibilidad de aspecto |
| [DepthCaptcha](../output/depthcaptcha-20261023/) | Etiquetas, hashes, agrupación conservadora y detección estática |
| [Variantes anteriores](../output/reentrenamiento-robusto-20261023/) | Modelos de ritmo/participante y comparación de desarrollo |
| [Experimento isotrópico](../output/isotropico-20261023/) | Extracciones coherentes, exclusiones, entrenamiento, comparación y vídeo real |
| [Nueva fuente de 20 participantes](../output/atletas-nuevos-20261023/) | 100 ciclos, muestra visual provisional, 20 extracciones reiniciadas, adaptador con barra y auditoría de integridad |

La [revisión independiente de 25 casos](../output/atletas-nuevos-20261023/revision-independiente.html) añade una cola de desarrollo sin predicciones: 20 ciclos de la fuente nueva y cinco clips con barra ya descargados. Su [catálogo](../output/atletas-nuevos-20261023/catalogo-revision-independiente.json) mantiene los hashes y marca derechos e identidades sin verificar. No contiene observaciones humanas inventadas ni nuevos atletas grabados. Las exportaciones deben pasar por `entrenamiento/manual_depth_review.py`; el acuerdo no autoriza entrenamiento automáticamente.

Se recibió una exportación real de Pedro: 12 observaciones sobre 11 intervalos distintos, uno guardado dos veces. La copia original verificada está en `data/reviews/revision-independiente-20261026/`, junto con las extracciones para sus tiempos exactos. Se conserva separada de las referencias visuales provisionales del asistente. El usuario cerró la recogida con estas valoraciones: la [referencia de 11 casos](../output/atletas-nuevos-20261023/referencia-pedro-20261026.json) se utiliza para desarrollo y comparación; los [14 restantes](../output/atletas-nuevos-20261023/pendientes-pedro-20261026.json) quedan sin etiqueta y sin nuevas solicitudes de revisión. La [comparación original](../output/atletas-nuevos-20261023/comparacion-pedro-20261026.json) permanece intacta y no habilita entrenamiento automáticamente.

Los resultados del clasificador y las decisiones de activación se centralizan en [Modelos](MODELO.md). Por ejemplo, los 202 acuerdos sobre 226 intervalos del banco ampliado son concordancia, no 202 aciertos: no hay referencia independiente en esos intervalos.

## Mantenimiento de espacio · 08/11/2026

Se retiraron archivos de descarga redundantes tras verificar los datos extraídos: ZIP Mendeley completo (150 vídeos de sentadilla conservados, con SHA256 cotejado con el archivo) y ZIP OfficeSquat (62 archivos extraídos cotejados). Se conserva la procedencia para volver a obtener los paquetes completos. El resto de ejercicios no extraídos del ZIP Mendeley estaba fuera del alcance de sentadillas de este proyecto. También se eliminó un instalador descargado de MediaPipe conservando el entorno instalado y se limpiaron cachés regenerables.

El índice grande `data/datasets/discovery-expanded-20261023/hf-zip-inventory.json` se conserva sin pérdida en `.json.gz`; el descargador acepta ambos formatos. Se verificaron 212 archivos preservados y los pesos críticos de YOLO y del clasificador del fondo. La carpeta pasó aproximadamente de 15,11 GB a 11,64 GB lógicos, con un ahorro neto cercano a 3,47 GB. Los vídeos útiles, etiquetas, pesos, históricos, Git, dependencias instaladas y el proyecto NLP se conservaron. Los detalles están en el registro de limpieza (registro local de mantenimiento, que no se distribuye porque contiene rutas del equipo); las cachés pueden regenerarse al ejecutar pruebas.

## Fuentes revisadas pendientes de acceso o sin referencia adecuada

Fitness-AQA, ATG.AI, MyoMechanix, Fit3D, WAVd y partes de otros conjuntos requieren solicitud, cuenta o autorización de sus autores; no se enviaron formularios ni mensajes. MAREBox/MDL se inspeccionó en su carpeta pública, pero no se obtuvo un archivo local verificable. UI-PRMD distribuye esqueletos, Penn Action imágenes/articulaciones y Teng imágenes de técnica: no se contaron como vídeos nuevos con etiquetas de profundidad. El listado de enlaces y comprobaciones concretas se conserva en los scripts y metadatos originales.

Antes de incorporar nuevos medios: verificar procedencia y condiciones, etiquetar profundidad concreta por repetición, registrar grupos de atleta/sesión, resolver discrepancias y separar fuentes/personas antes de aumentos. Un intento nulo puede serlo por otros motivos. Los casos no evaluables deben conservarse para medir cobertura, y los materiales ya observados no vuelven a ser una prueba ciega al reentrenar.

## Prueba de humo con vídeos públicos · 03/12/2026

Comprobación de funcionamiento, no validación. Se descargaron de forma temporal 16 clips públicos de YouTube y se usaron 3 de Instagram aportados por el autor, todos fuera del repositorio y del paquete de entrega. No tienen etiquetas ni escala medida: el diámetro del disco (450 mm) se estimó sobre la imagen, así que las velocidades solo sirven para ver que el orden de magnitud y el número de repeticiones son coherentes con lo que se ve.

| Qué se probó | Clips | Resultado |
| --- | --- | --- |
| Seguimiento de barra y cálculo por la API, sentadilla | 2 | 3 y 4 repeticiones detectadas, las que se ven; recorridos de 0,69–0,73 m y 0,52–0,55 m |
| Seguimiento y cálculo, press banca | 2 | 8 y 7 repeticiones; recorridos de 0,25–0,30 m |
| Seguimiento y cálculo, peso muerto | 5 | Todas las repeticiones visibles; recorridos de 0,46–0,67 m. Uno se midió tras corregir una referencia de escala fuera del fotograma, que la API rechazó con un mensaje claro |
| Profundidad en sentadilla lateral limpia | 1 (2 repeticiones) | Los dos modelos coinciden en «compatible con válida» |
| Profundidad en planos oblicuos, frontales o de baja calidad | 5 | 4 abstenciones con motivo; en un oblicuo los dos modelos discrepan entre sí |
| Entradas que no son sentadilla | 2 | El peso muerto ya se rechazaba por movimiento incompleto. El press banca recibía una etiqueta: se añadió la abstención `not_upright` |

Cambios derivados: abstención cuando la persona no llega a estar de pie (el percentil 90 de la verticalidad del tronco fue ≥ 0,97 en nueve clips de pie y ≤ 0,19 en tres de press banca; corte en 0,6) y mensaje de modelo sin calibrar que nombra el requisito que falta. Límites observados que siguen abiertos: una pantalla partida con dos personas no se detecta y depende de la confirmación «un atleta» de quien revisa; en planos oblicuos cercanos al corte los dos modelos de profundidad pueden discrepar. A 720p el seguimiento agotaba el límite de 8 s por tramo hacia los 100–140 fotogramas porque el lector buscaba cada fotograma por separado; ahora los fotogramas consecutivos se leen seguidos, con la misma comprobación de marca temporal, y 200 fotogramas tardan menos de 1 s en los mismos clips (fotogramas idénticos a los de la búsqueda en 18 vídeos comprobados).

### Repetición en una instalación limpia · 03/12/2026

Se repitió la comprobación en un equipo Linux recién instalado siguiendo solo el README, con los entornos opcionales de Python 3.12. Se descargaron de forma temporal seis clips del repositorio público [03y, powerlifting](https://github.com/03y/pose-estimation-for-powerlifting) (tres de sentadilla, dos de peso muerto y uno de press banca), que no se añaden al repositorio ni al paquete de entrega.

| Qué se probó | Clips | Resultado |
| --- | --- | --- |
| Profundidad de sentadilla, por recorrido y por punto más bajo | 3 | Las seis evaluaciones se abstienen por plano oblicuo. Revisado un fotograma de `squat2_side.mp4`: la cámara está a unos 45°, así que la abstención es correcta |
| Bloqueo del peso muerto | 2 | Abstención por plano frontal u oblicuo |
| Cadera en press banca | 1 | Abstención por plano tomado desde los pies o la cabeza del banco |
| Seguimiento de barra por la API en `squat2_side.mp4` | 1 | Sigue la bajada y la subida durante 92–111 fotogramas y se detiene con «Textura perdida o ambigua» cuando deja de reconocer el detalle |

Confirma que la instalación descrita funciona de principio a fin y que el sistema prefiere abstenerse en planos no laterales. No añade ninguna lectura de profundidad: sigue sin haber una sentadilla real con barra con lectura fiable.

