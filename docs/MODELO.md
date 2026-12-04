# Modelos de profundidad: estado, resultados y entrenamiento

Estado activo: **v4** como modelo principal; la comparación opcional sigue usando la **mixta anterior**. Ambas son experimentales. La candidata v6 se ejecuta mediante CLI y no sustituye esos modelos.

Se preparó y entrenó una candidata **Holistic v6 con ejes de imagen en unidades isotrópicas**. Corrige la dependencia geométrica de añadir márgenes al lienzo. Mejora frente al control entrenado con los mismos datos y recupera lecturas estándar en CFRep, que quedó completamente fuera del entrenamiento. **Sigue aceptando una referencia superficial de REHAB26 y no se activa como modelo principal.**

## Evaluación externa adicional: 20 participantes nuevos en la colección

Se localizaron y descargaron los vídeos laterales de los **20 identificadores de participante** del [Dual-View Squat Movement Dataset](https://github.com/nihar787airobotics/squat_dataset_publication), con cinco ciclos publicados por persona. Son personas sin entrenamiento de gimnasio según sus autores, **no atletas de competición**. Esta fuente no se había usado en el entrenamiento ni en la selección de los tres modelos. No hay copias binarias de estos vídeos en la colección anterior; los rostros difuminados impiden verificar identidades globales entre fuentes.

Se congelaron pesos, umbrales y selección de la muestra antes de inferir. Las 100 repeticiones se evalúan reutilizando el seguimiento del vídeo completo. Además, se reinicia Holistic en la tercera repetición de cada persona para comprobar el comportamiento que usa la aplicación: **20 extracciones nuevas**, con las mismas reglas de preparación y movimiento. No se relajan los filtros para aumentar la cobertura.

| Los 100 ciclos, con seguimiento del vídeo completo | Clase estándar | Clase superficial | No concluyente | No evaluable |
| --- | ---: | ---: | ---: | ---: |
| Principal v4 | 26 | 18 | 1 | 55 |
| Mixta anterior | 14 | 31 | 0 | 55 |
| Candidata v6 | 37 | 6 | 2 | 55 |

Son distribuciones de salida, no recuentos de aciertos. Los 55 rechazos son 43 por seguimiento insuficiente y 12 por ciclo no reconocido como completo. Los límites se construyeron, según el plan previo, entre puntos medios de fondos consecutivos publicados; no son segmentaciones manuales certificadas.

La fuente no publica referencias expertas de profundidad. Antes de ver las predicciones se hizo una **revisión visual provisional del asistente**, sobre la tercera repetición de cada persona y fotogramas vecinos: 12 aparentemente superficiales, una profunda y siete sin puntuar por proximidad al límite o referencias cubiertas. No son etiquetas humanas independientes ni validación IPF; no se usan para entrenar.

En la muestra con detector reiniciado:

| Modelo | Decisión sobre 20 | No concluyente | No evaluable por calidad/movimiento |
| --- | ---: | ---: | ---: |
| Principal v4 | 10 | 1 | 9 |
| Mixta anterior | 11 | 0 | 9 |
| Candidata v6 | 11 | 0 | 9 |

Los nueve rechazos proceden de ocho seguimientos insuficientes y un ciclo no reconocido como completo. **No son aciertos de profundidad.**

| Comparación con las 13 referencias visuales provisionales | Acuerdos | Posibles aceptaciones superficiales | No concluyente | No evaluable |
| --- | ---: | ---: | ---: | ---: |
| Principal v4 | 3 | 2 | 1 | 7 |
| Mixta anterior | 5 | 1 | 0 | 7 |
| Candidata v6 | 1 | 5 | 0 | 7 |

Los siete casos visualmente ambiguos quedan fuera de esta segunda tabla, pero permanecen en la muestra completa de 20. La única referencia visual profunda no supera el control de seguimiento: esta muestra no permite estimar sensibilidad a sentadillas profundas. Las puntuaciones altas de los errores aparentes —incluidas dos próximas a 0,9998 en v4— **no son probabilidades calibradas de acierto**. La revisión independiente puede corregir estas referencias provisionales, por lo que no se publica un porcentaje de precisión.

También se ejecutó el adaptador real con dos ciclos laterales con barra de [squatcheck-v2](https://github.com/shong/squatcheck-v2), agrupados conservadoramente como una misma persona/sesión. En uno, v4 y v6 sugieren clase válida; el otro no se evalúa por seguimiento insuficiente. No tienen etiqueta experta de profundidad y no se convierten en dos aciertos ni dos atletas. El recorte `first-rep` se solapa con `five-squats` y no se cuenta dos veces.

El resultado o estado cambia entre seguimiento completo y detector reiniciado en tres de las 20 repeticiones de v4, tres de la mixta y cuatro de v6. Incluye cambios entre evaluación y rechazo, no solo cambios de clase. Las dos modalidades se presentan por separado y no se suman como ejemplos independientes.

**Decisión:** mantener los modelos actuales y v6 experimental. La mixta coincide con más referencias visuales superficiales de esta muestra, pero ya había fallado en las referencias válidas de CFRep; tampoco justifica sustituir el modelo principal. Esta prueba aporta fallos de transferencia y límites de cobertura, no una certificación de fiabilidad. No se ha reentrenado con las etiquetas provisionales ni se han modificado los umbrales después de observar los resultados.

Evidencias: [plan previo](../output/atletas-nuevos-20261023/plan-previo.json), [referencias visuales previas](../output/atletas-nuevos-20261023/revision-visual-previa.json), [100 ciclos con seguimiento completo](../output/atletas-nuevos-20261023/resultados.json), [20 ciclos con detector reiniciado](../output/atletas-nuevos-20261023/comprobacion-aplicacion.json), [adaptador con barra](../output/atletas-nuevos-20261023/comprobacion-barra.json) y [170 comprobaciones de integridad](../output/atletas-nuevos-20261023/auditoria-final.json). Estas comprobaciones no miden precisión deportiva. Se conservan originales, límites publicados, versiones y hashes. La comprobación del adaptador se repitió fuera del aislamiento después de que este impidiese limpiar un directorio temporal.

## Revisión posterior del seguimiento · 26 de octubre de 2026

Se reprodujeron individualmente **los 55 rechazos originales**, conservando los filtros y resultados anteriores. De los 43 fallos de calidad, el lado con más fotogramas utilizables presenta exceso de pérdidas en 36 casos y huecos internos demasiado largos en 25; ambas causas pueden coincidir. En 31 se pierde visibilidad suficiente del hombro, en 31 de la cadera y en 36 de la rodilla. No faltan necesariamente 30 fotogramas utilizables: el problema también es la continuidad. En los 55 rechazos hay algún fotograma sin postura detectada; esto no demuestra por sí solo la causa del fallo.

Los otros 12 fallan en el control de movimiento. Se inspeccionaron temporalmente los vídeos de los casos `nihar-10` y `nihar-17`: en los fotogramas RGB muestreados sí se aprecia un ciclo de pie a pie, mientras algunos puntos estimados se desplazan o colapsan. No se deben presentar automáticamente estos rechazos como repeticiones incompletas del participante. El [diagnóstico por intervalo](../output/atletas-nuevos-20261023/diagnostico-rechazos-20261026.json) registra los motivos numéricos; la [revisión temporal](../output/atletas-nuevos-20261023/revision-temporal-20261026.json) conserva las observaciones visuales separadas.

También se revisaron las dos aceptaciones aparentemente superficiales de v4 (`nihar-15` y `nihar-16`) mediante 20 instantes por ciclo, alternando RGB y superposición de puntos. Se observan desviaciones de articulaciones cerca del fondo pese a visibilidades nominalmente suficientes. **Esto confirma un problema de seguimiento en los fotogramas inspeccionados, no una etiqueta experta de profundidad.** Las etiquetas provisionales del 23 de octubre se conservan intactas; ninguna se ha convertido en referencia independiente ni en dato de entrenamiento.

Se preparó un diagnóstico experimental de acortamiento de segmentos: torso o muslo por debajo del 35 % de su longitud visible de referencia durante al menos 0,08 s. Señala `nihar-15` y `nihar-07` en los 11 ciclos con salida de la muestra reiniciada; no señala `nihar-16`. Es una heurística explorada después de ver estos casos y puede confundir perspectiva y movimiento con errores. En esa primera comprobación todavía no se activó. Su posterior integración como control de seguimiento se documenta más abajo; no acredita precisión independiente. Los [resultados iniciales](../output/atletas-nuevos-20261023/coherencia-experimental-20261026.json) se conservan sin reescribir.

### Revisión independiente preparada

La [cola de 25 casos](../output/atletas-nuevos-20261023/revision-independiente.html) contiene las 20 terceras repeticiones y cinco clips reales con barra de tres procedencias conservadoramente agrupadas. No equivale a cinco atletas nuevos. Reutiliza los originales locales, no incorpora vídeos al entrenamiento y no muestra predicciones ni etiquetas sugeridas. Guarda en un espacio local separado del banco anterior y exporta el esquema admitido por el validador.

Cada revisor debe trabajar por separado, mantener una identificación consistente y documentar las referencias anatómicas y las dudas. Si el clip con barra incluye más de una repetición, seleccionar una y entregar exactamente esa selección al otro revisor; límites distintos no se fusionan automáticamente. Dos alias distintos no prueban independencia ni experiencia. Los casos próximos al límite o con anatomía oculta pueden quedar sin evaluar.

Tras obtener los JSON reales de ambos revisores, desde la raíz del proyecto:

```powershell
python entrenamiento/manual_depth_review.py --catalog output/atletas-nuevos-20261023/catalogo-revision-independiente.json --observations revisor-a.json revisor-b.json --output output/atletas-nuevos-20261023/auditoria-observaciones.json
```

El comando anterior ilustra una comparación posible entre dos revisores. Se recibió una exportación real y el usuario cerró la recogida con lo aportado por Pedro; no se solicita un segundo archivo para seguir trabajando en desarrollo. El validador conserva las restricciones de derechos e identidad del catálogo incluso con etiquetas coincidentes; nunca aprueba entrenamiento o independencia por sí solo. Se verificaron **22 pruebas del validador** y siete comprobaciones del formulario mediante DOM. Estas últimas verifican selección, confirmación, aislamiento del almacenamiento y exportación disponible; no acreditan reproducción de vídeo en un navegador real.

Para una prueba posterior realmente nueva, el [protocolo con barra](../output/atletas-nuevos-20261023/protocolo-barra-20261026.json) prepara **24 repeticiones de seis atletas**, con ejecuciones profundas, superficiales y próximas al límite. Es un objetivo de recogida, no una colección ya grabada. Deben etiquetarse por la ejecución observada, conservar las abstenciones y quedar fuera de ajustes o entrenamiento. La cola actual sirve para investigar problemas ya vistos, no para estimar precisión poblacional.

### Primera revisión humana recibida · 26 de octubre de 2026

El usuario entregó una exportación real del revisor **Pedro**: 12 observaciones, con una repetida del mismo revisor y etiqueta. Son **11 intervalos distintos**, no 12 muestras independientes: siete sin barra y cuatro con barra. En total calificó seis como suficientes y cinco como insuficientes. Los **14 casos del 12 al 25 quedan sin etiqueta**; el usuario ha cerrado la recogida y no se piden más anotaciones. La experiencia del revisor procede de lo comunicado por el usuario; no se ha acreditado un consenso entre revisores.

Las 12 observaciones pasan el validador: archivo del catálogo, hash y tiempos dentro del vídeo. Se conservó una copia binariamente idéntica en `data/reviews/revision-independiente-20261026/observaciones-c136fa923b1f2567.json`, con SHA-256 `c136fa923b1f25674bdafb07f0212dd38df8d769aa29227f685743d2dfb0a69b`. El original de Descargas permanece intacto. Las notas libres se tratan como datos de revisión, no como instrucciones.

Se reinició Holistic para los **11 intervalos exactos** de la exportación. El revisor cambió inicio/final en los casos 08 y 11, por lo que no se reutilizaron como si coincidieran con los intervalos anteriores. Se usaron los tres modelos y umbrales fijos, sin entrenar ni ajustar a estas etiquetas:

| Modelo | Coincide con Pedro | Acepta un caso que Pedro marca insuficiente | Rechaza un caso que Pedro marca suficiente | No evaluable |
| --- | ---: | ---: | ---: | ---: |
| Principal v4 | 4 | 3 | 0 | 4 |
| Mixta anterior | 7 | 0 | 0 | 4 |
| Candidata v6 | 4 | 3 | 0 | 4 |

V4 y v6 aceptan los casos **01, 04 y 10**, marcados insuficientes por Pedro. Los cuatro casos sin evaluación son 02, 03, 07 y 11. Las coincidencias y discrepancias son respecto a **este revisor y esta selección de desarrollo ya observada**, no una tasa de precisión poblacional ni una certificación IPF. El duplicado del caso 05 cuenta una sola vez. Los cuatro rechazos se mantienen en el denominador completo de 11.

La mixta coincide en las siete decisiones que emite aquí, pero su rechazo previo de las 74 referencias `rep` de CFRep impide recomendarla como sustituta a partir de este lote. V4 sigue predeterminada; no se han modificado pesos, umbrales ni las referencias visuales anteriores. Las valoraciones humanas se guardan por separado. La segunda posible falsa aceptación identificada en la muestra anterior (`nihar-16`) aún no tiene valoración en esta exportación.

Evidencias: [auditoría de la exportación](../output/atletas-nuevos-20261023/auditoria-pedro-20261026.json), [comparación por intervalo](../output/atletas-nuevos-20261023/comparacion-pedro-20261026.json), [casos pendientes](../output/atletas-nuevos-20261023/pendientes-pedro-20261026.json) y [61 comprobaciones de integridad](../output/atletas-nuevos-20261023/auditoria-comparacion-pedro-20261026.json). Ninguna comprobación sustituye una segunda revisión o verifica la corrección anatómica de las etiquetas por sí sola.

Para reproducir esta comparación concreta con la exportación recibida y los originales locales:

```powershell
python output/atletas-nuevos-20261023/comparar_revision.py
python output/atletas-nuevos-20261023/auditar_comparacion_revision.py
```

### Uso de las 11 valoraciones y control aplicado

Se consolidaron las valoraciones disponibles en una [referencia de desarrollo de 11 casos](../output/atletas-nuevos-20261023/referencia-pedro-20261026.json). La recogida está cerrada por indicación del usuario; no se inventan etiquetas para los otros 14 ni se exige que Pedro continúe. Los 11 casos sirven para comparar ajustes y detectar regresiones. Al haber guiado decisiones de desarrollo, no constituyen una prueba independiente de esos mismos ajustes.

Se contrastaron dos políticas con los resultados y posturas guardados: descartar un colapso sostenido de segmentos, y abstenerse cuando v4 y la mixta discrepan. El segundo enfoque elimina las tres aceptaciones que contradicen a Pedro en este lote, pero también elimina las 37 lecturas positivas que v4 emitía sobre las 74 referencias `rep` de CFRep. **No se activa el veto por desacuerdo.**

El control de colapso mantiene las cuatro coincidencias de v4 con Pedro y descarta el caso 01, cuyo seguimiento estaba deformado. En el lote de 11:

| Flujo de evaluación v4 | Coincide con Pedro | Acepta una referencia insuficiente de Pedro | No evaluable |
| --- | ---: | ---: | ---: |
| Antes del control | 4 | 3 | 4 |
| Con el control de seguimiento | 4 | 2 | 5 |

No se ha corregido la etiqueta del caso rechazado: se evita inferir sobre una postura poco fiable. Se mantienen las dos discrepancias restantes. El control conserva las salidas anteriores de las 37 referencias locales REHAB26 y los 84 intervalos CFRep contrastados; son regresiones ya vistas, no muestras nuevas. Los diez `no-rep` combinados de CFRep no se convierten en etiquetas específicas de profundidad.

`depth_tracking_quality.py` comprueba en píxeles reales el lado ya seleccionado por la preparación: torso y muslo respecto a su percentil 90 de longitud proyectada visible. Un colapso por debajo de 0,35 durante al menos 0,08 s produce **«No evaluable»**, nunca una sentencia de profundidad insuficiente. El control ignora el lado oculto, no une fallos separados por huecos temporales y exige dimensiones reales. La perspectiva y el acortamiento proyectado también pueden provocar abstenciones; no reconstruye articulaciones ni mide superficies anatómicas.

El evaluador lo aplica antes de cargar la red en las ramas normalizada v4 e isotrópica v6; si se rechaza la postura, tampoco ejecuta la comparación opcional. La API devuelve un motivo de seguimiento inestable sin exponer detalles internos. Los pesos, los umbrales y los datos de entrenamiento permanecen intactos.

Verificación: **251 pruebas Python aprobadas**, Ruff sin errores, correspondencia con la política en los **132 intervalos** de desarrollo/regresión y dos ejecuciones nuevas del evaluador con vídeo real. El caso 01 devuelve seguimiento inestable y el caso 09 con barra conserva la lectura suficiente. La batería completa y el vídeo real se ejecutaron fuera del aislamiento de Windows por sus restricciones de procesos/temporales; se detuvo únicamente la ejecución aislada que había quedado bloqueada.

Evidencias: [comparación de ajustes](../output/atletas-nuevos-20261023/ajustes-con-pedro-20261026.json) y [verificación del control aplicado](../output/atletas-nuevos-20261023/control-seguimiento-aplicado-20261026.json). `comparar_revision.py` conserva la reproducción de la comparación original de redes sin este control añadido; para verificar el flujo actual se utiliza:

```powershell
py -3.12 output/atletas-nuevos-20261023/verificar_control_pedro.py
```

### Valoración centrada en el punto más bajo · candidata estática v1

La interfaz ofrece **«Método de valoración → Punto más bajo · experimental»**. El modo anterior continúa seleccionado por defecto para mantener la compatibilidad. Ambos métodos muestran, cuando puede localizarse, el instante del fondo observado y permiten saltar allí con **«Ir al punto más bajo»**. La aplicación distingue la base de decisión de cada resultado. Junto al instante del punto más bajo se muestra una **captura de ese fotograma**, tanto en el vídeo como tras cada repetición con la webcam, con un enlace «Guardar captura». La imagen se genera en el navegador y no se envía ni se guarda en el historial; sirve para revisar el fondo con calma y no acredita por sí sola la profundidad.

El nuevo modo separa dos tareas. El clip completo se utiliza para confirmar movimiento, seleccionar un lado visible y comprobar el seguimiento. `depth_bottom.py` localiza el máximo descenso observado de la cadera en píxeles orientados, suavizado mediante cinco observaciones consecutivas fiables. El tiempo corresponde a un fotograma real; no se repite una fotografía para fabricar una secuencia. Si falta seguimiento en el interior del clip se indica que podría no haberse observado el fondo real.

La clasificación estática utiliza únicamente las posiciones medianas de hombro, cadera y rodilla en esos cinco fotogramas vecinos al fondo: seis coordenadas centradas en la cadera y normalizadas por el torso. No recibe la trayectoria anterior o posterior. Se entrenó una **regresión logística independiente**, con pesos y contrato propios en `data/models/depth-bottom-v1-20261026/`; no se reutilizan los pesos LSTM para una entrada incompatible. La comparación de alturas de centros articulares queda como diagnóstico y no se emplea como regla arbitral.

Datos: 108 repeticiones de entrenamiento y 35 de validación de REHAB26 admitidas por los controles, con personas separadas entre entrenamiento, validación y las 37 referencias de desarrollo posteriores. El equilibrio de clases y el espejo horizontal se aplican solo al entrenamiento. Se seleccionó la regularización entre cuatro valores mediante pérdida balanceada de validación; umbrales 0,6/0,4. **Las etiquetas de Pedro no se usaron para entrenar ni seleccionar la regularización.** Las fuentes ya observadas siguen siendo desarrollo, no una nueva evaluación ciega.

En las 37 referencias REHAB26: 34 coincidencias, dos no concluyentes y una aceptación superficial incorrecta. En los 11 casos de Pedro: cuatro coincidencias, dos discrepancias —casos 04 y 10— y cinco no evaluables, los mismos recuentos que v4 con el control de seguimiento añadido. Por eso la candidata no sustituye automáticamente a v4 ni se presenta como más fiable. Sus etiquetas siguen siendo referencias académicas y no certifican las superficies anatómicas IPF.

Se comprobó el modo estático mediante el evaluador y la API reales con el caso 09: fondo observado en 2,583 s y respuesta `decision_basis=bottom_features`. El resto del recorrido mantiene su papel de localización/calidad. El hash del modelo es `4c4cc52822a65faf6ef6ad074b57b468fa22991fb2c5fbb556b5f74a0d26134a`. Verificación de software: **261 pruebas Python, 40 de interfaz, compilación y lint aprobados**.

Evidencias: [entrenamiento y contraste de la candidata](../output/atletas-nuevos-20261023/modelo-fondo-20261026.json), [localización y diagnóstico geométrico](../output/atletas-nuevos-20261023/punto-mas-bajo-pedro-20261026.json), [vídeo real mediante CLI](../output/atletas-nuevos-20261023/video-real-modelo-fondo-20261026.json) y [ejecución desde la API](../output/atletas-nuevos-20261023/api-real-modelo-fondo-20261026.json).

Desde la raíz del proyecto:

```powershell
py -3.12 evaluate_depth_video.py "mi-sentadilla.mp4" --start 0 --end 4 --target-confirmed --side-view --bottom-visible --decision-mode bottom
```

### Comprobación cruzada visible · 3 de diciembre de 2026

Cada evaluación devuelve ahora `cross_check`: la lectura del otro modelo local sobre la misma postura (el del punto más bajo cuando decide el recorrido completo, y al revés) y la relación entre los centros articulares de cadera y rodilla en el fondo observado. La interfaz lo muestra como «Comprobación cruzada» junto a la referencia del criterio IPF.

**No es un veto.** El veto por desacuerdo entre v4 y la mixta se contrastó el 26 de octubre y se descartó porque eliminaba las 37 lecturas positivas de CFRep. Aquí la etiqueta principal no cambia: si las dos lecturas se contradicen, la tarjeta deja de mostrarse como resultado favorable y pide revisar el punto más bajo. Si la segunda lectura falla, se omite sin afectar a la principal.

Comprobación con vídeos públicos sin etiqueta (prueba de humo, no validación): en una sentadilla lateral limpia las dos lecturas coinciden en las dos repeticiones probadas; en un plano oblicuo cercano al corte y en una pantalla partida con dos personas, que la aplicación no detecta por sí sola, las dos lecturas se contradicen y la interfaz lo señala. Son cuatro clips: indican que el aviso aparece donde conviene dudar, no cuánto acierta.

### Press banca y peso muerto frente a la referencia IPF · 3 de diciembre de 2026

Se añaden dos lecturas experimentales para los otros dos levantamientos. Ninguna usa un modelo entrenado: son reglas geométricas con cortes propios del prototipo, que no figuran en el reglamento. No certifican el levantamiento (`competition_valid` siempre vacío).

**Trayectoria revisada de la barra** (`frontend/ipfChecks.js`, en «Análisis de series»). Con los puntos que la persona ya ha revisado y los tiempos originales del vídeo:

| Ejercicio | Qué pide la IPF | Qué se comprueba |
| --- | --- | --- |
| Press banca | Barra inmóvil en el pecho antes de «Press» | Tiempo que la barra permanece quieta en el pecho: 0,30 s o más se da por pausa, menos de 0,15 s se señala como «toca y sube» |
| Press banca y peso muerto | La barra no baja durante la subida | Mayor bajada de la barra en la fase de subida; se señala si supera el 5 % del recorrido |
| Press banca | Brazos bloqueados e inmóviles hasta «Rack» | Tiempo que la barra queda quieta tras el final de la subida, si hay puntos posteriores |
| Peso muerto | Mantener el bloqueo hasta «Tierra» | Tiempo que la barra permanece quieta en lo alto |

**Postura** (`lift_rules.py`, en «Evaluar sentadilla → Press banca y peso muerto», con MediaPipe Holistic):

- Peso muerto: ángulos de rodilla y de cadera del perfil visible, leídos en el mismo fotograma, en lo alto de la primera subida grande que sigue a agacharse a por la barra; un gesto corto al colocarse no cuenta. Estar de pie antes del despegue o después de dejar la barra no cuenta. 165° o más en ambos, mantenidos al menos 0,15 s, se lee como bloqueo observado; menos de 155° en alguno como bloqueo incompleto y el resto como no concluyente. Informa también del tiempo que ambos se mantienen extendidos.
- Press banca: elevación de la cadera respecto al hombro, en longitudes de tronco, entre la postura apoyada que domina el clip y su nivel alto sostenido. Hasta 0,07 se lee como sin elevación apreciable, desde 0,10 como cadera que se eleva y el resto como no concluyente. Mide el centro articular de la cadera, no el contacto del glúteo con el banco, y no detecta una cadera que ya estaba despegada desde el principio del tramo. La elevación se mide solo durante la repetición, desde un segundo antes de que la barra empiece a bajar hasta que vuelve arriba (según la muñeca visible); el puente que se hace al colocarse antes de bajar la barra no cuenta. Si no se localiza la repetición se usa el tramo entero. Los fotogramas en que el seguimiento coloca la cadera al otro lado del hombro o cambia el tronco más de un 12 % se descartan.

Se abstiene si la persona no está tumbada (banca) o de pie (peso muerto), si el plano es frontal, si las articulaciones no se siguen en al menos el 80 % (banca) o el 70 % (peso muerto) de los fotogramas, si el tronco mide menos de 60 píxeles (en los dos ejercicios) o si su longitud varía demasiado. En banca se abstiene también cuando el plano está tomado desde los pies o la cabeza del banco (anchura de hombros mayor que 0,65 longitudes de tronco) y avisa de que la medida es menos fiable cuando el plano es oblicuo (más de 0,45).

**Varias personas en el plano** (`person_select.py`). MediaPipe sigue a una sola persona y en una sala con público puede seguir a otra. Antes de extraer la postura, YOLOv8n-pose recorre el tramo, cuenta las personas y, en banca, localiza a quien está tumbado y recorta la imagen a su alrededor. El resultado indica cuántas personas se vieron y si se pudo centrar en quien levanta; si no, lo avisa y la lectura deja de mostrarse como favorable.

**Órdenes del juez** (`judge_commands.py`, opcional). Si el vídeo tiene audio y existe el entorno de voz, Whisper small (faster-whisper, en local) transcribe el tramo y se buscan las órdenes en inglés: «Start», «Press» y «Rack» en banca y «Down» en peso muerto. Solo cuenta una orden dicha de forma aislada, con confianza de 0,5 o más; una frase que contenga la palabra no cuenta. Cada orden se compara con el instante en que empieza el movimiento que autoriza, leído en la postura: la bajada y el empuje con la muñeca en banca, y la bajada de la cadera en peso muerto. Si el movimiento empieza antes de la orden se señala; si la diferencia es menor de 0,25 s se declara que no se distingue. La precisión temporal es de unas décimas de segundo. No identifica quién habla.

Prueba de humo con vídeos públicos sin etiqueta experta, que no se redistribuyen. Peso muerto, seis clips: tres dan bloqueo observado, dos quedan no concluyentes y uno no es evaluable por oclusión. **No hay ningún peso muerto real con bloqueo incompleto etiquetado**: ese caso solo está cubierto con posturas sintéticas.

Press banca, once clips. De los cuatro iniciales, uno se lee sin elevación apreciable (0,06), uno no es evaluable por tamaño y dos por oclusión. Después se añadieron siete tramos de cuatro vídeos en los que el título o la imagen muestran la cadera despegada: seis se leen como cadera que se eleva (entre 0,12 y 0,20) y uno queda no concluyente (0,10). Un quinto vídeo, grabado desde los pies con la cadera apoyada, se leía por error como elevación (0,14) y motivó la abstención por plano; otro tomado de frente se rechaza porque no encuentra a nadie tumbado de lado. Los cortes 0,07 y 0,10 se fijaron mirando estos mismos clips: **hay un solo caso limpio sin elevación y el margen entre ese 0,06 y el 0,10 es estrecho**, así que no son una validación y pueden fallar en otro encuadre. Una tercera tanda de cuatro vídeos laterales de entrenamiento mostró dos fallos: el puente de colocación previo a la bajada se leía como elevación (0,39 en un vídeo con la cadera apoyada durante la repetición) y un salto del seguimiento también. Tras limitar la medida a la repetición, ese vídeo y otro oblicuo se leen sin elevación (0,04 y 0,05) y los seis tramos con la cadera despegada siguen leyéndose como elevación (entre 0,10 y 0,23). Quedan dos lecturas dudosas: un tramo cuyo título anuncia cadera despegada pasa de no concluyente a sin elevación (0,04), y un vídeo de varias repeticiones seguidas, sin referencia fiable, se lee como elevación (0,42) porque la repetición no se localiza bien. El criterio sigue ajustado sobre los mismos vídeos con que se comprueba.

Las órdenes del juez solo se han comprobado con voz sintética mezclada sobre un clip real: orden a tiempo, «Press» tardío señalado y vídeo sin audio declarado como tal. En el único clip de competición real probado, con ruido de sala, Whisper small no reconoció las órdenes. **No hay validación con jueces reales.**

Segunda pasada con metraje real de entrenamiento y competición (3 de diciembre, una veintena de vídeos públicos más, sin etiqueta experta y sin redistribuir). Sentadilla con barra, dieciséis tramos de trece vídeos: en los cuatro tramos evaluables, de tres vídeos, los dos modelos de profundidad se contradicen siempre (el del recorrido completo dice insuficiente y el del punto más bajo dice suficiente) y los doce restantes no son evaluables por plano frontal u oblicuo, ayudantes delante o seguimiento insuficiente. **No se obtuvo ninguna lectura coincidente en una sentadilla real con barra**: la coincidencia solo aparece en las grabaciones de laboratorio sin barra. Peso muerto, ocho tramos de siete vídeos: uno con bloqueo observado, uno no concluyente, cuatro rechazados por plano frontal u oblicuo con público, uno rechazado por tamaño y uno con cámara en mano que da una lectura dudosa. Dos vídeos sacaron fallos que se corrigieron: un clip de 192×144 píxeles se leía como bloqueo incompleto en lugar de abstenerse, y el gesto de colocarse antes del despegue se tomaba como el levantamiento.

## Representación e integración

MediaPipe entrega X dividida por el ancho e Y dividida por el alto. Compararlas directamente deforma la geometría cuando cambia la proporción de la imagen. La nueva preparación utiliza las dimensiones reales y orientadas del extractor para expresar ambos ejes en la misma unidad de píxel, centra la cadera y normaliza la escala con el torso.

Esto corrige la proporción del lienzo, **no la perspectiva ni la reconstrucción tridimensional**, y no mide directamente las superficies anatómicas de la regla IPF. Conserva las comprobaciones originales de visibilidad antes de escalar, para que un punto fuera de imagen no se vuelva admisible por la transformación.

Se reutilizó el cálculo geométrico ya verificado para la rama REHAB26 v5. La novedad es un contrato independiente, versión 6, entrenado y ejecutado con **Holistic 0.10.21**, el detector de la aplicación. No se cambian los contratos de v4 o v5 ni se aplican las coordenadas nuevas a sus pesos.

`isotropic_side.py` define la preparación y el contrato. El evaluador `evaluate_depth_video.py` reconoce v6, exige detector y dimensiones compatibles, y permite probar sus pesos con `--model`. Si faltan dimensiones, no infiere. Los pesos predeterminados y la comparación opcional de la web permanecen intactos.

## Datos y controles del experimento

Se usó REHAB26 con referencias de ejecución correcta o explícitamente superficial. Se extrajeron de nuevo con Holistic las **144 repeticiones de entrenamiento y validación**, reiniciando el detector por repetición. Las 37 de comparación reutilizan las extracciones locales existentes, hechas con el mismo detector y procedimiento de recorte. Las 181 extracciones terminaron sin errores del proceso.

Se prepararon dos versiones de cada secuencia: representación anterior y representación isotrópica. Para comparar entrenamientos sobre los mismos ejemplos se exigió que ambas superasen los controles de movimiento. **173 se admitieron y ocho quedaron excluidas; las ocho eran superficiales**. Son cuatro de entrenamiento, tres de validación y una de comparación. La exclusión afecta al alcance del experimento: los controles de intervalo también pueden abstenerse ante movimientos superficiales. No se presentan las exclusiones como aciertos.

| Partición pareada | Secuencias | Superficiales | Grupos de participante |
| --- | ---: | ---: | ---: |
| Entrenamiento | 104 | 14 | 3 |
| Validación | 33 | 3 | 1 |
| Comparación | 36 | 5 | 1 |

Los participantes de REHAB26 no se comparten entre particiones. También se comprobaron hashes exactos de las secuencias normalizadas. Los identificadores reales entre fuentes anónimas siguen sin verificarse.

**SQUAT35 queda fuera**: no hay dimensiones originales fiables para convertir sus coordenadas. **CFRep queda íntegramente fuera del entrenamiento y la selección de modelos.** DepthCaptcha se conserva como referencia estática separada; no se repiten fotografías para fabricar secuencias temporales.

Se entrenó un control con coordenadas anteriores y una candidata isotrópica, ambos con el mismo conjunto pareado, semilla, equilibrio por clase y participante y espejo horizontal. Para cada representación se compararon LSTM de 16 y 32 unidades; época, arquitectura y umbral se eligieron con validación. El control seleccionado tiene 16 unidades y v6 tiene 32, ambos con umbral 0,6. El efecto final no se atribuye exclusivamente a una única operación: cada representación pasó por la misma búsqueda de arquitectura. La invariancia geométrica se comprueba por separado.

La comparación de validación solo contiene tres ejemplos superficiales de una persona. La selección no constituye una calibración amplia. Las fuentes de comparación **ya se habían observado anteriormente**, incluida CFRep al detectar el problema: es desarrollo y transferencia a una fuente no entrenada, no una nueva prueba ciega.

## Resultado sobre las 37 repeticiones disponibles de comparación REHAB26

Se conserva el denominador completo, incluida la repetición que v6 no puede evaluar:

| Modelo | Correctas según la fuente | Incorrectas | Sin conclusión del clasificador | No evaluables por calidad | Superficiales aceptadas |
| --- | ---: | ---: | ---: | ---: | ---: |
| Principal v4 | 30 | 5 | 2 | 0 | 0 de 6 |
| Mixta anterior | 36 | 1 | 0 | 0 | 0 de 6 |
| Control nuevo | 27 | 8 | 2 | 0 | 1 de 6 |
| Isotrópica v6 | 31 | 4 | 1 | 1 | 1 de 6 |

En las **36 secuencias pareadas** usadas para comparar las dos recetas, el control da 26 correctas, ocho incorrectas y dos sin conclusión; v6 da 31 correctas, cuatro incorrectas y una sin conclusión. La mejora es pequeña frente al principal y no elimina las falsas aceptaciones. Estas referencias son académicas de rehabilitación sin barra, no etiquetas arbitrales IPF. El conjunto corresponde a una sola persona.

## Transferencia a CFRep sin utilizarla para entrenar

Se evaluaron los mismos 84 intervalos de los siete vídeos laterales previamente revisados. El vídeo con anotaciones solapadas sigue excluido.

| Modelo | Estándar en las 74 `rep` | Superficial en las 74 `rep` | Sin conclusión en las 74 `rep` | Estándar en los diez `no-rep` |
| --- | ---: | ---: | ---: | ---: |
| Principal v4 | 37 | 33 | 4 | 6 |
| Mixta anterior | 0 | 74 | 0 | 0 |
| Control nuevo | 0 | 74 | 0 | 0 |
| Isotrópica v6 | 74 | 0 | 0 | 10 |

La geometría nueva elimina el rechazo sistemático de las repeticiones `rep` de esta fuente, pero **también responde estándar en todos los `no-rep`**. Como la etiqueta inválida combina profundidad y extensión, no se conoce la verdad de profundidad específica de esos diez casos. No se afirma que v6 tenga un 100 % de precisión ni que distinga los fallos de CFRep. Se necesita una referencia negativa de profundidad independiente para decidir si mejora de forma general.

## Invariancia geométrica y vídeo real

Se simularon dos cambios de lienzo por cada una de las 36 secuencias pareadas de comparación: margen horizontal y margen vertical, sin cambiar la geometría observada del cuerpo. Se conservaron las visibilidades y se anularon los puntos originalmente fuera de imagen antes de transformar.

| Modelo | Cambios de clasificación en 72 transformaciones |
| --- | ---: |
| Principal v4 | 31 |
| Mixta anterior | 32 |
| Control nuevo | 38 |
| Isotrópica v6 | 0 |

En v6 la diferencia máxima entre secuencias equivalentes fue aproximadamente 2,4 × 10⁻⁷ y entre puntuaciones 4,2 × 10⁻⁷. Es una comprobación de representación y predicción sobre coordenadas, no 72 repeticiones nuevas ni una garantía de invariancia del detector.

También se generaron seis clips reales: tres controles y sus tres versiones con margen horizontal, conservando fotogramas y FPS. Se ejecutaron v4 y v6 con **extracción nueva por cada evaluación**, doce ejecuciones en total:

- Referencia correcta REHAB26: v6 mantiene lectura estándar en ambos lienzos. V4 pasa de estándar a superficial.
- Referencia superficial REHAB26: v6 mantiene lectura superficial. V4 pasa de no concluyente a superficial.
- Referencia `rep` CFRep: ambos dan lectura estándar en el clip control recodificado. En el clip con margen, ambos se abstienen por seguimiento insuficiente.

Los clips control y con margen se recodifican con el mismo procedimiento. No son binariamente idénticos al original y no se comparan como si lo fueran. La última pareja muestra que el tamaño relativo del objetivo, los ayudantes y el detector siguen limitando el resultado aunque las coordenadas se corrijan.

## Artefactos y reproducción

La candidata y su contrato ejecutable se generaron en `data/models/depth-holistic-isotropic-v6-20261023/` y el control en `data/models/depth-holistic-aspect-control-20261023/`. No se sobrescribieron modelos anteriores.

> **Estos pesos no se distribuyen.** Ni el repositorio ni el ZIP de entrega incluyen la candidata v6, el control ni la candidata mixta (`data/models/depth-mixed-research-20261023/`): solo viajan los tres clasificadores que usa la aplicación. Por eso la interfaz ofrece «Comparar con candidata nueva» únicamente cuando esos pesos están en el equipo, y el comando siguiente solo funciona después de regenerarlos con los guiones de [`entrenamiento/`](../entrenamiento/README.md) y los datos descritos en [Datos](DATOS.md).

Para probar la candidata con un vídeo propio una vez regenerados sus pesos, desde la raíz del proyecto, sustituir el nombre y los tiempos por una repetición completa lateral con referencias visibles:

```powershell
py -3.12 evaluate_depth_video.py "mi-sentadilla.mp4" --model data/models/depth-holistic-isotropic-v6-20261023/classifier.npz --start 0 --end 3 --target-confirmed --side-view --bottom-visible
```

Evidencias:

- [Plan previo](../output/isotropico-20261023/plan-previo.json).
- [Preparación, particiones y exclusiones](../output/isotropico-20261023/preparacion.json).
- [Entrenamiento isotrópico](../output/isotropico-20261023/training-isotropic.json) y [control](../output/isotropico-20261023/training-control.json).
- [Comparación completa por intervalo](../output/isotropico-20261023/comparacion-final.json).
- [Comprobación con vídeo real](../output/isotropico-20261023/integracion-video.json).
- [Auditoría final](../output/isotropico-20261023/auditoria-final.json).

Verificación: **235 pruebas Python aprobadas**, Ruff y compilación sin errores, diferencia cero al recargar los pesos y 44 comprobaciones de integridad del experimento. La batería completa se ejecutó fuera del aislamiento tras bloqueos de las pruebas de Streamlit dentro de él; la ejecución aislada bloqueada se detuvo después de completar la batería. El modelo principal y la comparación opcional conservan sus hashes. La auditoría verifica procedencia y ejecución, no precisión IPF.

La candidata queda disponible para investigación: la corrección del lienzo está verificada, pero la falsa aceptación observada y la falta de negativos independientes impiden justificar su activación por defecto.

## Entornos opcionales

TensorFlow y MediaPipe se ejecutan en procesos separados por sus requisitos de protobuf. La forma corta, con Python 3.12 instalado, es `python iniciar.py --profundidad`: crea `.venv-training`, instala MediaPipe aislado en `data/runtime/mediapipe/` (los procesos de extracción añaden esa carpeta a su ruta de importación) y el detector de la webcam en el entorno principal, sin variables de entorno. La alternativa manual, con dos entornos, en Windows:

```powershell
py -3.12 -m venv .venv-training
.\.venv-training\Scripts\python.exe -m pip install -r requirements-training.txt
py -3.12 -m venv .venv-pose
.\.venv-pose\Scripts\python.exe -m pip install -r requirements-pose.txt
```

En Linux o macOS los mismos pasos usan `python3.12 -m venv` y `.venv-training/bin/python`; y hay que definir `SQUAT_POSE_PYTHON` con la ruta del intérprete de `.venv-pose` en la terminal desde la que se arranca. `requirements-training.txt` incluye OpenCV porque el evaluador lo importa para leer el vídeo.

`SQUAT_DEPTH_PYTHON` selecciona el intérprete del clasificador y `SQUAT_POSE_PYTHON` el de extracción; si la segunda no está definida, la extracción se intenta con el intérprete del clasificador. El runtime local aislado está en `data/runtime/mediapipe/`. El servidor no descarga pesos automáticamente. Los artefactos incluyen pesos NPZ sin pickle, contrato con hash, manifiesto y resultados; se validan forma y finitud antes de inferir. Un contrato compatible no demuestra precisión científica.

## Evolución relevante y evidencias conservadas

| Etapa | Decisión que sigue vigente | Evidencia local |
| --- | --- | --- |
| H5 histórico y v2 | El H5 no acepta las entradas YOLO antiguas; permanece bloqueado. La prueba por clips de v2 no verificaba separación por atleta. | `data/models/depth-mediapipe-v2-final/`, `legacy/pose_classifier.py` |
| v3 y orientación | Se usa un solo lado visible y se controla explícitamente la rotación antes de extraer o mostrar. Los resultados anteriores afectados por orientación no son validación limpia. | `visible_side.py`, `video_orientation.py`, `output/verificacion-2026-10-23/` |
| v4 | Normaliza escala, pero no proporción de imagen. Sigue predeterminada; 30 correctas, cinco errores y dos abstenciones en las 37 referencias locales. | `data/models/depth-mediapipe-v4-normalized-20261023/` |
| v5 | Corrige proporción con el Pose 0.10.20 de REHAB26; no se mezcla con contratos Holistic. | `rehab26_dataset.py`, `data/models/depth-rehab26-v5-20261023/` |
| Mixta y variantes | El 101/108 de desarrollo no se generaliza: la mixta rechazó las 74 referencias `rep` de CFRep. Se conserva solo para comparación experimental. | [Mezcla](../output/ampliacion-datos-20261023/research-mixed-report.json), [variantes](../output/reentrenamiento-robusto-20261023/comparacion-final.json), [fuente nueva](../output/pruebas-atletas-20261023/resultados.json) |
| v6 | Representación isotrópica y detector coherente; no se promueve por la falsa aceptación y los negativos independientes pendientes. | [Experimento actual](../output/isotropico-20261023/comparacion-final.json) |

Los resultados anteriores que ya se observaron son desarrollo o regresión para diseños posteriores. La concordancia entre modelos, los sintéticos y las etiquetas generales de técnica no se convierten en aciertos de profundidad. Los casos estáticos de DepthCaptcha se documentan en [Datos](DATOS.md).

## Preparar un entrenamiento nuevo

1. Verificar fuente, condiciones, etiqueta específica, vídeo, atleta y sesión. Registrar las oclusiones y casos no evaluables.
2. Separar personas y sesiones antes de ventanas, espejos u otros aumentos; agrupar copias y contenido relacionado. Reservar una fuente nueva cuando sea posible.
3. Usar exactamente el mismo detector y preprocesado en entrenamiento e inferencia. Excluir coordenadas sin dimensiones verificables cuando el contrato las requiera.
4. Seleccionar arquitectura, época y umbral con validación. No retocar el modelo a partir de una prueba y volver a presentarla como ciega.
5. Conservar pesos nuevos sin sobrescribir los anteriores; verificar recarga, falsas aceptaciones, cobertura y fallos por persona, cámara y fuente. Las puntuaciones softmax no son probabilidades calibradas de validez.

La auditoría de observaciones manuales y el banco de vídeos están descritos en [Datos y revisión](DATOS.md). La regla IPF compara superficies anatómicas; los centros articulares estimados no la miden directamente. Sigue pendiente una evaluación independiente con atletas, sentadillas con barra y etiquetas específicas revisadas.
