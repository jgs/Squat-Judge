# BORRADOR de memoria · Gemelo digital del sistema atleta–barra

> **Esto es un borrador de trabajo, no la memoria que se entrega.** Reúne, ordenados según los apartados que pide el enunciado (§7.1), los hechos que ya están documentados en este repositorio, para que el autor los reescriba con sus propias palabras, decisiones y resultados. No contiene sesiones con usuarios ni revisiones docentes, porque todavía no constan en el repositorio. Todo lo marcado como **[PENDIENTE: lo rellena el autor]** falta y no debe darse por hecho.
>
> Extensión que pide el enunciado: entre 2000 y 5000 palabras sin portada, índice, figuras ni referencias. Este borrador ronda las 3000; al reescribirlo conviene recortar lo que no se vaya a defender en la exposición.
>
> Cada apartado termina con la lista de documentos del repositorio de donde salen los datos, para poder comprobarlos.

---

## 1. Problema y usuarios

**Qué problema se aborda.** Quien entrena fuerza con barra (sentadilla, press banca, peso muerto) suele decidir la carga y el descanso de la siguiente serie a partir de sensaciones, y revisa su técnica mirando un vídeo del móvil sin medir nada. Los dispositivos que miden la velocidad de la barra existen, pero no forman parte del material habitual de un gimnasio. El proyecto propone una aplicación local que acompaña ese momento entre series: registrar lo que se ha hecho, revisar un vídeo lateral, medir la velocidad de la barra con una referencia de escala confirmada, ver qué propone un modelo sencillo para la siguiente serie y dejar constancia de la decisión que toma la persona.

**A quién va dirigido.** A un atleta o entrenador que usa un ordenador o un móvil junto a la zona de entrenamiento. El sistema está pensado para una sola persona en su propio equipo: no hay cuentas, ni varios usuarios, ni servidor remoto.

**Por qué «gemelo digital».** El sistema mantiene un modelo individual por ejercicio, variante y grupo de técnica y equipamiento comparable, y lo actualiza con cada serie medida. El ciclo que recorre es *observa → asimila → predice → actúa*: se registra una serie, se incorporan las mediciones válidas, el modelo predice la velocidad a una carga y la persona decide. La siguiente serie realizada se enlaza con esa decisión, de modo que la predicción queda comparada con lo que ocurrió después y no se reconstruye a posteriori.

**Qué queda fuera a propósito.** No es una herramienta médica ni arbitral. No certifica que un levantamiento sea válido en competición, no estima el riesgo de lesión y no decide por la persona: la decisión final se registra siempre como humana.

**[PENDIENTE: lo rellena el autor]** Cómo se detectó la necesidad (experiencia propia, conversaciones con otras personas que entrenan) y qué hace hoy esa persona sin el sistema. Tema y vía (A o B) confirmados con el profesor, y permiso para reutilizar el proyecto previo de clasificación de sentadillas, delimitando qué parte es la aportación para esta asignatura.

*Fuentes: `README.md`, `docs/USO.md` (flujo completo), `hitos/sii/02-casos-de-uso.md`, `hitos/sii/06-requisitos.md` (R01, R05, R28).*

## 2. Diseño de interacción

**Casos de uso.** El diseño parte de nueve casos (CU01–CU09): preparar perfil y sesión; preparar acciones con texto o voz; capturar una repetición y consultar la profundidad experimental; revisar un vídeo y proponer la trayectoria; delimitar fases y registrar la velocidad revisada; contrastar ritmo, objetivo y percepción; decidir y observar la siguiente serie; consultar el historial y exportar; y adaptar la lectura y la guía.

**Modalidades y por qué estas.**

| Modalidad | Para qué se usa | Qué pasa si falta o falla |
| --- | --- | --- |
| Vídeo lateral y selección de un detalle de la barra | Proponer la trayectoria con visión por computador y permitir inspeccionarla | El seguimiento se detiene si pierde el detalle o es ambiguo; se puede corregir o marcar a mano |
| Ratón, táctil y teclado | Marcar, corregir, navegar y confirmar | Los campos numéricos y las flechas sustituyen al clic |
| Texto o voz (reconocimiento local) | Preparar una serie, moverse por el vídeo o consultar al asistente | Siempre queda el texto; una instrucción no entendida se conserva para corregirla |
| Percepción declarada del ritmo | Aportar la impresión subjetiva a la comparación con lo medido | Si no se indica, se comparan solo los tiempos |
| Texto y síntesis de voz local | Comunicar resultados, errores y la comparación de ritmo | El texto permanece cuando no hay voz en castellano |

La voz y el texto son entradas alternativas al mismo intérprete; por sí solas no son fusión de información. La integración entre modalidades está en dos puntos: las órdenes escritas o habladas actúan sobre el mismo contexto de vídeo que los controles manuales («Ve al fotograma 30»), y la comparación de ritmo combina la duración medida en el vídeo con el objetivo que fija la persona y con la percepción que declara.

**Qué se hace cuando las fuentes no coinciden.** En el ritmo, un margen fijo de ±20 % distingue si la subida queda dentro, por encima o por debajo del objetivo. Si la percepción declarada difiere de lo medido, la aplicación muestra las dos fuentes y sugiere revisar las fases marcadas y que el vídeo conserve su tiempo original; ninguna fuente sustituye a la otra. Es una regla de interacción exploratoria, no una regla de entrenamiento validada.

**Asistente conversacional.** Es un gestor de diálogo por huecos, determinista y sin modelo de lenguaje, que se ejecuta entero en el navegador. Se eligió así porque sus acciones tocan el registro de entrenamiento y deben ser predecibles y comprobables con pruebas. Entiende frases completas o incompletas («100 por 5», «descanso de tres minutos»), pregunta el dato que falta, pide confirmación antes de cambiar el borrador y admite correcciones. Nunca guarda una serie: eso exige el botón habitual. Su gramática es cerrada y en castellano; lo que no entiende lo dice y propone ejemplos.

**Estados visibles de la revisión.** Un mismo indicador de tres pasos, «Propuesta», «Revisada» y «Guardada», aparece donde la persona decide si continúa: al recibir los puntos del seguimiento, al ver las velocidades calculadas y en el registro de la serie. Los puntos que propone el seguimiento no son válidos hasta que la persona los revisa e incorpora, y cualquier cambio posterior en puntos, fases o referencia invalida el cálculo anterior.

**La incertidumbre se enseña.** El sistema se abstiene en lugar de adivinar: «No evaluable», «No concluyente» y los avisos de «experimental» forman parte de la interfaz, y cuando dos lecturas automáticas se contradicen el resultado deja de mostrarse como favorable.

**Versión inicial y final del diseño.** Las figuras para este apartado están en `docs/diseno/`: wireframes y diagramas iniciales (22/10/2026), seis diagramas finales y trece capturas de la aplicación (04/12/2026), con una tabla que explica cada cambio y de dónde sale. Ningún cambio procede todavía de sesiones con usuarios.

**[PENDIENTE: lo rellena el autor]** Wireframes y diagramas mostrados en clase, con fecha, versión y comentarios recibidos. El repositorio no acredita revisiones docentes.

*Fuentes: `docs/diseno/README.md`, `docs/INTERACCION.md`, `hitos/sii/08-interaccion-datos.md`, `hitos/sii/02-casos-de-uso.md`, `hitos/sii/01-wireframes.html`, `hitos/sii/03-diagramas.html`.*

## 3. Arquitectura e implementación

**Visión general.** Una interfaz React (compilada con Vite) y una API FastAPI en Python, servidas por un único proceso en `127.0.0.1`. El servidor rechaza peticiones que no vengan del propio equipo. No hay base de datos: el historial se guarda en archivos JSON locales con escritura atómica y validación completa en cada lectura y escritura.

| Pieza | Archivos principales | Función |
| --- | --- | --- |
| Interfaz | `frontend/App.jsx` y componentes | Siete secciones: Resumen, Evaluar sentadilla, Sesión actual, Análisis de series, Gemelo digital, Simulación de escenarios e Historial y validación |
| API | `server.py` | Estado, sesiones, series, decisiones, vídeos de trabajo, seguimiento, análisis, importación y exportación |
| Modelo y almacenamiento | `twin.py`, `calibration.py` | Recta carga-velocidad, reglas de recomendación, validación del historial y comparación con una referencia independiente |
| Vídeo | `video_analysis.py`, `bar_tracking.py` | Lectura de fotogramas con las marcas de tiempo del decodificador y propuestas de trayectoria |
| Profundidad y postura | `depth_service.py`, `evaluate_depth_video.py`, `lift_rules.py`, `person_select.py`, `judge_commands.py` | Lecturas experimentales en procesos separados |
| Diálogo y ritmo | `frontend/dialogue.js`, `frontend/tempo.js`, `frontend/ipfChecks.js` | Asistente, duración de fases y señales leídas en la trayectoria revisada |

**Recorrido de un dato, de la cámara a la decisión.**

1. La persona carga un vídeo lateral. El servidor lo indexa una vez y guarda el tiempo real de cada fotograma tal como lo da el decodificador; nunca se deduce de los fotogramas por segundo nominales.
2. Marca un detalle contrastado de la barra y pide una propuesta. `bar_tracking.py` busca ese parche por correlación normalizada en una ventana local, en tramos de hasta 240 fotogramas y 10 segundos. Se detiene si la coincidencia baja de 0,85, si otra zona se le parece demasiado o si el desplazamiento es excesivo. No identifica que el parche sea una barra: sigue la textura que eligió la persona.
3. La persona recorre las propuestas, corrige las que no le convencen y las incorpora. Después delimita cada repetición con tres marcas (inicio, punto de giro y final).
4. Para pasar de píxeles a metros hace falta una referencia vertical medida en el plano de la barra, o la ficha del fabricante del modelo exacto del disco, y confirmar que el vídeo conserva su tiempo original. Una escala supuesta bloquea el cálculo en m/s.
5. El servidor calcula la velocidad media concéntrica de cada repetición. En sentadilla y press banca la barra baja primero y se mide del giro al final; en peso muerto sube primero y se mide del inicio al bloqueo.
6. Al guardar la serie, el modelo se reajusta. Es una recta de mínimos cuadrados sobre la velocidad media de cada serie; solo se considera calibrada con al menos seis series válidas, tres cargas distintas y pendiente negativa, y solo interpola dentro del rango de cargas observado.
7. La recomendación sale de reglas explícitas y configurables: reducir si la pérdida de velocidad supera el umbral (20 % por defecto) o el esfuerzo declarado es alto (RPE ≥ 9 o RIR = 0); aumentar solo con modelo calibrado, pérdida inferior al 10 %, RPE ≤ 7 y carga dentro del rango; en otro caso, mantener. El cambio máximo es de 5 kg. Con dolor o incidencia técnica no se propone ajuste y se pide revisión humana.
8. La persona acepta, modifica o rechaza. La decisión guarda la versión del modelo y su predicción, y la siguiente serie realizada queda enlazada como resultado.

**Recorrido de un fallo.** Si la persona marca una zona sin textura, el seguimiento responde «Zona sin textura suficiente» y no devuelve puntos; puede elegir otro detalle o marcar a mano. Si otra pestaña cambió el historial, el guardado se rechaza con un aviso y el borrador se conserva. Si el archivo del historial está dañado, la aplicación lo explica, no lo sobrescribe y el otro modo sigue funcionando.

**Modelos de profundidad de sentadilla.** La pantalla «Evaluar sentadilla» ofrece una lectura experimental a partir de la postura estimada con MediaPipe Holistic. El modelo principal (v4) clasifica el recorrido completo y un segundo modelo decide solo con la postura del punto más bajo; cada evaluación muestra además la lectura del otro como comprobación cruzada. Antes de clasificar se comprueba el seguimiento, que la persona llega a estar de pie y que el plano es lateral; si algo falla, el resultado es «No evaluable». En la webcam en directo, YOLOv8n-pose dibuja las articulaciones y cuenta repeticiones con reglas geométricas.

**La profundidad en una sentadilla real con barra no es fiable, y la memoria debe decirlo así.** En la prueba del 3 de diciembre de 2026 con vídeos públicos de entrenamiento y competición (dieciséis tramos de trece vídeos), doce tramos no fueron evaluables por plano frontal u oblicuo, ayudantes delante o seguimiento insuficiente, y en los cuatro evaluables los dos modelos se contradijeron siempre: el del recorrido completo dijo insuficiente y el del punto más bajo dijo suficiente. No se obtuvo ninguna lectura coincidente en una sentadilla real con barra; la coincidencia solo aparece en grabaciones de laboratorio sin barra. Los modelos se entrenaron con colecciones académicas de sentadilla sin barra y de personas que no son atletas de competición, y comparan centros articulares estimados, no las superficies anatómicas que mira un juez. Por eso la aplicación presenta el resultado como estimación experimental, pide revisar el punto más bajo en el vídeo y nunca rellena el campo de validez en competición.

**Press banca y peso muerto.** No usan un modelo entrenado, sino reglas geométricas con cortes propios del prototipo, que no figuran en el reglamento. En la trayectoria revisada se leen la pausa en el pecho, las bajadas de la barra durante la subida y el bloqueo mantenido. En la postura se mide la elevación de la cadera respecto al hombro (banca) y la extensión de rodilla y cadera en lo alto (peso muerto). Con más gente en el plano, un detector de varias personas localiza a quien está tumbado en el banco. De forma opcional, un modelo de voz local busca en el audio las órdenes del juez en inglés y las compara con el inicio del movimiento. Lo comprobado hasta ahora son pruebas de humo con vídeos públicos sin etiqueta experta: no hay ningún peso muerto real con bloqueo incompleto etiquetado, los cortes de la cadera en banca se fijaron mirando los mismos clips con los que se probaron, y en el único clip de competición real el modelo de voz no reconoció las órdenes por el ruido de sala.

**Pruebas automáticas.** El repositorio incluye pruebas de la API, del modelo y de la interfaz, además de una comprobación de principio a fin de la demostración con datos sintéticos (`python demo_sii.py --check`, 27 comprobaciones). Estas pruebas verifican que el software hace lo que dice; no acreditan precisión deportiva. **[PENDIENTE: lo rellena el autor]** Recuentos de la última ejecución en el equipo de entrega.

**[PENDIENTE: lo rellena el autor]** Justificación personal de cada elección técnica (por qué correlación de plantilla y no un detector entrenado de barras, por qué una recta y no un modelo más complejo, por qué reglas explícitas) y procedencia del código y de las herramientas de apoyo utilizadas, según pide el enunciado (§6.3.1 y §10).

*Fuentes: `docs/INTERACCION.md` (arquitectura), `docs/USO.md` (medición, modelo y reglas), `docs/MODELO.md` (resultados y límites), `twin.py`, `bar_tracking.py`, `lift_rules.py`, `hitos/sii/03-diagramas.html`.*

## 4. Evaluación con usuarios

> **Actualización del 4 de diciembre.** Las sesiones ya se hicieron con tres participantes (U01–U03); los resultados están en `hitos/sii/evaluacion/sesiones-usuarios.md` y la memoria final los recoge. Este borrador es anterior: lo que sigue describe el método previsto y conserva los huecos tal como se escribieron. El ensayo técnico del 3 de diciembre de 2026 (`hitos/sii/evaluacion/piloto-sesion-20261203.md`) no es una sesión con usuarios y no debe contarse como tal.

**Método previsto.** Al menos tres personas ajenas al grupo y distintas del profesor, en sesiones individuales de 10 a 15 minutos, con el modo demostración, un historial sintético nuevo por persona y el vídeo generado `movimiento-sintetico.mp4`. No hace falta grabar a nadie ni que nadie haga sentadillas. Se leen las consignas, se observa sin ayudar y se pide a la persona que piense en voz alta. El guion completo está en `hitos/sii/evaluacion/guion-sesion.md`.

**Tareas.**

| Tarea | Consigna resumida | Se da por conseguida si… |
| --- | --- | --- |
| T1 | Hacer que la aplicación siga la barra en el vídeo y comprobar si el seguimiento convence | Carga el vídeo, obtiene puntos y revisa o corrige el resultado |
| T2 | Averiguar cuánto tardó la subida y declarar si pareció lenta, normal o rápida | Delimita la repetición, localiza la duración y declara su percepción |
| T3 | Apuntar una serie de 60 kg × 3 y decidir la siguiente | Guarda la serie sintética y una decisión vinculada |
| T4 | Pedir por escrito o por voz una serie de 70 kg × 5 y preguntar qué se recomienda | Deja el borrador preparado y recibe una respuesta |

**Participantes.**

| Código | Perfil general (sin datos identificativos) | Fecha | Dispositivo y navegador | Participación voluntaria |
| --- | --- | --- | --- | --- |
| U01 | [PENDIENTE: lo rellena el autor] | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| U02 | [PENDIENTE: lo rellena el autor] | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |
| U03 | [PENDIENTE: lo rellena el autor] | [PENDIENTE] | [PENDIENTE] | [PENDIENTE] |

**Resultados por tarea.** Resultado: autónomo, asistido, no completado o no intentado. Dificultad de 1 (muy fácil) a 5 (muy difícil), escala exploratoria propia.

| Participante | Tarea | Resultado | Tiempo | Errores e intentos fallidos | ¿Hubo que intervenir? | Dificultad |
| --- | --- | --- | --- | --- | --- | --- |
| U01 | T1–T4 | [PENDIENTE: lo rellena el autor] | | | | |
| U02 | T1–T4 | [PENDIENTE: lo rellena el autor] | | | | |
| U03 | T1–T4 | [PENDIENTE: lo rellena el autor] | | | | |

**Qué dijeron.** [PENDIENTE: lo rellena el autor] Lo más confuso; momentos en que no sabían si la aplicación había hecho lo que querían; qué entendieron por «experimental» y por «la decisión es tuya»; si se fiarían de lo que propone; qué cambiarían primero; comodidad de texto, contraste, botones y voz.

**Hallazgos y cambios.**

| Hallazgo | Tarea | Qué pasó | Gravedad | Cambio aplicado | Versión antes y después | Resultado al repetir |
| --- | --- | --- | --- | --- | --- | --- |
| H1 | [PENDIENTE: lo rellena el autor] | | | | | |
| H2 | [PENDIENTE: lo rellena el autor] | | | | | |

**Qué no se puede concluir.** [PENDIENTE: lo rellena el autor] Con tres personas los resultados son descriptivos: no procede dar porcentajes generales de éxito ni significación estadística, y una tarea asistida no cuenta como éxito autónomo.

**Mejoras que no vienen de usuarios.** Hay cambios de interfaz ya hechos que proceden de la revisión técnica y no de sesiones: el indicador «Propuesta», «Revisada» y «Guardada» y la indicación de a qué serie se refiere la recomendación salen del ensayo técnico del 3 de diciembre. Deben presentarse así y no atribuirse a participantes.

*Fuentes: `hitos/sii/07-evaluacion.md`, `hitos/sii/evaluacion/guion-sesion.md`, `hitos/sii/evaluacion/*.csv`, `docs/INTERACCION.md`.*

## 5. Accesibilidad

**Decisiones tomadas.**

- Todos los campos y controles tienen etiqueta, la navegación indica la sección actual y hay un enlace para saltar al contenido principal.
- El visor de fotogramas se maneja con el teclado: flechas para mover la cruz un píxel, Mayús + flechas para diez e Intro para guardar el punto. Los campos numéricos son una alternativa al clic.
- El panel «Lectura y guía de uso» ofrece texto mayor, contraste alto y una guía paso a paso. Son elecciones explícitas de la persona: no se infiere su experiencia ni sus capacidades.
- Los estados y avisos no dependen solo del color: llevan texto, y los errores y confirmaciones se anuncian como alertas o mensajes de estado.
- La voz es siempre opcional y tiene alternativa escrita, tanto de entrada como de salida.
- Se respeta la preferencia del sistema de movimiento reducido.
- Tras una operación, el foco vuelve al control que se pulsó, y las tablas anchas se pueden recorrer con el teclado.
- En pantallas estrechas el menú pasa a la parte superior y las tablas se desplazan dentro de su marco, sin desbordar la página.

**Qué se ha comprobado y qué no.** Las pruebas automáticas cubren etiquetas, estados y recorridos con teclado simulados, y se ha revisado la interfaz a 1280 y 380 píxeles de ancho sin desplazamiento horizontal de la página. **[PENDIENTE: lo rellena el autor]** Comprobaciones reales con un lector de pantalla, con zoom del navegador y con personas; qué se deja conscientemente sin cubrir. Con tres participantes no puede concluirse accesibilidad universal.

*Fuentes: `docs/INTERACCION.md` (accesibilidad y recuperación), `hitos/sii/06-requisitos.md` (R23), `frontend/`.*

## 6. Limitaciones y trabajo futuro

**Lo que el sistema no debe prometer.**

- **Profundidad de sentadilla con barra real:** no es fiable (apartado 3). Los modelos se contradicen o se abstienen en metraje real, y no existe una evaluación independiente con atletas, barra y etiquetas expertas.
- **Validez en competición:** ninguna lectura la certifica. Los cortes de press banca y peso muerto son reglas del prototipo sin validar.
- **Velocidad de la barra:** depende de una referencia de escala confirmada por la persona, de una cámara fija y de que el vídeo conserve su tiempo original. El objetivo inicial de ±0,05 m/s está pendiente de validación frente a un dispositivo independiente; la aplicación permite registrar esa comparación, pero no hay mediciones reales en el repositorio.
- **Seguimiento de la barra:** sigue una textura, no reconoce una barra. Puede fallar con oclusiones, cambios de luz o giros del disco, y por eso sus puntos son propuestas.
- **Modelo carga-velocidad:** una recta por grupo comparable, que solo interpola. La recuperación entre series no está calibrada y la simulación de descansos es un supuesto visible, no una predicción.
- **Demostración:** usa una textura animada y registros sintéticos. Sirve para enseñar el recorrido, no para demostrar precisión.
- **Asistente:** gramática cerrada, sin comprensión de lenguaje libre ni memoria entre sesiones.
- **Órdenes del juez:** solo en inglés, dichas de forma aislada y sin ruido de sala.
- **Alcance técnico:** un solo usuario en su equipo; datos sin cifrar; sin sincronización entre dispositivos.

**Trabajo futuro.** Evaluación independiente de profundidad con atletas, barra y etiquetas revisadas por jueces; comparación de la velocidad medida con un transductor; validación prospectiva del modelo con varias sesiones reales; reconocimiento de la barra en lugar de una textura elegida a mano; casos reales etiquetados de bloqueo incompleto y de cadera despegada; órdenes del juez en castellano y con ruido de sala. **[PENDIENTE: lo rellena el autor]** Prioridades propias y qué haría distinto si empezara de nuevo.

*Fuentes: `docs/MODELO.md`, `docs/USO.md` (validación y limitaciones), `docs/DATOS.md`.*

## 7. Datos y ética

**Qué se guarda y dónde.** El perfil, las sesiones, las series, las decisiones y los modelos se guardan en `data/real.json`, en el equipo de la persona. El modo demostración usa un archivo aparte, `data/demo.json`, y sus registros se marcan como sintéticos y quedan excluidos de la calibración y de la validación reales. Los dos modos no se pueden mezclar ni al importar.

**Vídeo.** Los vídeos se procesan en archivos temporales que se borran al liberarlos o al cabo de media hora sin uso. Solo se conservan si la persona marca la casilla correspondiente al guardar la serie. La evaluación de profundidad no guarda el vídeo ni añade datos al historial. La cámara se abre sin audio.

**Sin terceros.** El procesamiento es local: no se envían vídeos, audio ni registros a servicios externos, y la interfaz compilada no carga fuentes, scripts ni analítica de terceros. Los modelos se ejecutan en el propio equipo y el servidor no descarga pesos por su cuenta. El único enlace externo es una consulta opcional a OpenPowerlifting que la persona abre si quiere.

**Control de la persona.** El historial se exporta a un JSON legible, que incluye datos personales y anotaciones pero no los vídeos, y la importación crea antes una copia automática. Para borrar los datos basta con eliminar la carpeta. Los archivos no están cifrados: la protección depende del equipo.

**Datos de terceros.** Los modelos de profundidad se entrenaron con colecciones académicas públicas, cuyas condiciones y procedencia se describen en `docs/DATOS.md`. Los vídeos públicos usados en las pruebas de humo no se redistribuyen con el proyecto. El detector de personas no identifica a nadie: usa la orientación del tronco y el tamaño.

**Evaluación con personas.** El protocolo prevé códigos U01–U03 sin nombres, participación voluntaria y ninguna grabación salvo autorización expresa y aparte, solo de personas adultas. **[PENDIENTE: lo rellena el autor]** Cómo se obtuvo el consentimiento en las sesiones reales y qué datos se anotaron.

*Fuentes: `docs/USO.md` (persistencia y privacidad), `docs/DATOS.md`, `hitos/sii/08-interaccion-datos.md`, `hitos/sii/07-evaluacion.md`.*

## 8. Reparto del trabajo

**[PENDIENTE: lo rellena el autor]** Si el trabajo se presenta en pareja, contribución real de cada integrante con evidencias verificables (archivos, tareas y fechas). La plantilla `hitos/sii/evaluacion/contribuciones.csv` está vacía. Cada persona debe poder defender su parte en la exposición.

## 9. Reflexión personal (opcional)

**[PENDIENTE: lo rellena el autor]** Qué se ha aprendido, qué resultó más difícil y qué cambiaría.

---

## Lista de comprobación antes de convertir este borrador en la memoria

- [ ] Reescrito con palabras propias y recortado a lo que se va a defender.
- [ ] Sustituidos todos los «[PENDIENTE: lo rellena el autor]».
- [ ] Apartado 4 completado solo con sesiones reales; ningún participante ni resultado inventado.
- [ ] Recuentos de pruebas actualizados con la última ejecución.
- [ ] Figuras añadidas: arquitectura, flujo de la demostración y capturas de las pantallas principales (los diagramas están en `hitos/sii/diagramas/`).
- [ ] Extensión entre 2000 y 5000 palabras sin portada, índice, figuras ni referencias.
- [ ] Fecha y canal de entrega confirmados en el campus.
