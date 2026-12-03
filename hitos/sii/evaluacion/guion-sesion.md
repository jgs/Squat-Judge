# Guion de sesión de evaluación con usuarios

Hoja de trabajo para **una sesión de 10–15 minutos con una persona**. Duplique una copia para U01, U02 y U03. Desarrolla el [protocolo de evaluación](../07-evaluacion.md). Los datos fijos del proyecto y los criterios están preparados. Complete cada ficha durante la sesión real.

| Datos de preparación | Valor |
| --- | --- |
| Proyecto | Gemelo digital del sistema atleta–barra en sentadilla |
| Objetivo | Observar si la persona puede revisar una trayectoria, interpretar el ritmo, registrar una serie y preparar otra mediante comandos |
| Escenario | Modo demostración local, historial nuevo por persona y `movimiento-sintetico.mp4` |
| Participantes previstos | U01, U02 y U03, ajenos al grupo y distintos del profesor |
| Datos de la sesión | Código ______ · Fecha ______ · Dispositivo ______ · Navegador ______ · Versión comprobada ______ |
| Participación | Aceptación voluntaria ______ · Grabación prevista: ninguna |

**Reparto orientativo de los 15 minutos.** Presentación y consentimiento, 1 minuto. T1, 3 minutos. T2, 3 minutos. T3, 3 minutos. T4, 2 minutos. Preguntas finales, 3 minutos. Registre los tiempos observados en la ficha. Si hay que parar por tiempo, anote dónde se quedó la persona y si llegó a intentar la tarea.

## Antes de que llegue la persona (5 minutos)

1. Ejecute `python demo_sii.py` para generar un historial sintético nuevo por participante. Abra la dirección que muestra y active **Modo demostración**. Compruebe que hay una sesión de demostración seleccionada.
2. Tenga a mano el vídeo sintético que indica la consola (`movimiento-sintetico.mp4`). Déjelo en el escritorio con ese nombre.
3. Deje la aplicación en **Resumen**, sin ningún panel abierto. No complete ningún paso de las tareas.
4. Prepare un cronómetro y esta hoja. Anote fecha, dispositivo y navegador en `participantes.csv`.

## Qué decirle al empezar

> «Gracias por ayudarme. Quiero comprobar si esta aplicación para registrar y revisar entrenamientos se entiende y se puede usar. Los datos son de demostración. Puedes hacer la sesión sentado y el vídeo ya está preparado. Te voy a pedir cuatro cosas. Mientras las haces, cuéntame qué piensas y qué esperas que ocurra. Puedes dejar cualquier tarea cuando quieras. Anotaré lo que ocurra usando el código [U01, U02 o U03]. ¿Te parece bien participar?»

Si acepta, marque `participacion_voluntaria`. No grabe imagen ni audio salvo que lo autorice de forma expresa y aparte.

## Tareas (lea solo el texto entre comillas)

No señale botones ni secciones. Si pregunta «¿dónde está…?», responda «¿dónde lo buscarías tú?».

| Tarea | Lo que se le dice | Se da por conseguida si… |
|---|---|---|
| T1 | «En el escritorio hay un vídeo de una barra que baja y sube. Quiero que la aplicación siga la barra en ese vídeo y que compruebes si el seguimiento te convence.» | Carga el vídeo, obtiene puntos y revisa o corrige el resultado. Anote si lo consiguió con seguimiento, marcado manual o ambos. |
| T2 | «Ahora averigua cuánto tardó la subida y dile a la aplicación si te pareció lenta, normal o rápida respecto al ritmo previsto.» | Delimita la repetición, localiza la duración de la subida y declara su percepción respecto al objetivo. «Normal» corresponde a «Dentro del objetivo» en la interfaz. |
| T3 | «Imagina que, aparte de ese vídeo, has hecho una serie de 60 kilos con 3 repeticiones. Apúntala y decide qué harás en la siguiente.» | Guarda una serie sintética de 60 kg × 3 y una decisión vinculada. Puede usar «Sin medición» para registrar esta serie, separada del vídeo de una sola repetición. |
| T4 | «Pídele a la aplicación por escrito o por voz que prepare una serie de 70 kilos y 5 repeticiones. Cuando la tengas preparada, pregúntale qué te recomienda.» | Usa los comandos, deja 70 kg × 5 en el borrador y recibe una respuesta a su consulta. Cuenta también una respuesta que explique que faltan datos para proponer carga. La recomendación se refiere al contexto de la última serie realizada. |

Si la sesión se alarga, priorice T1, T3 y T4 y anote qué tareas se hicieron de verdad.

**Referencia para quien observa.** Lea al participante únicamente las consignas. Con los límites de referencia del clip sintético, la subida esperada dura 1,50 s. Si el participante elige otros límites, anote qué vio y qué marcó. Si T1 impide realizar T2, registre esa dependencia. Si T3 queda a medias, T4 aún se puede intentar desde la sesión sintética inicial. Si la voz local falla y la persona continúa por escrito por iniciativa propia, registre el cambio de modalidad y si completó la tarea.

## Hoja de observación (una fila por tarea, también en `observaciones.csv`)

| Tarea | Inicio | Fin | Resultado: autónomo / asistido / no completado / no intentado | Errores e intentos fallidos | ¿Tuve que intervenir? ¿Por qué? | Qué dijo o esperaba |
|---|---|---|---|---|---|---|
| T1 | | | | | | |
| T2 | | | | | | |
| T3 | | | | | | |
| T4 | | | | | | |

Fíjese sobre todo en: dónde busca primero, qué mensaje ignora o no entiende, qué palabra de la interfaz le confunde, si lee los avisos de «experimental» y «no se ha guardado», y si cambia de teclado a voz o al revés.

Use **autónomo** cuando cumpla el criterio sin ayuda, **asistido** cuando lo cumpla después de una intervención, **no completado** cuando lo intente y no alcance el criterio, y **no intentado** cuando no llegue a empezar. Diferencie un fallo técnico de una dificultad para encontrar o entender un control. En T4 registre por separado si quedó el borrador preparado y si obtuvo respuesta.

## Preguntas al terminar

Valoración de dificultad por tarea, de 1 (muy fácil) a 5 (muy difícil). Es una escala exploratoria propia, no un cuestionario validado.

| | T1 | T2 | T3 | T4 |
|---|---|---|---|---|
| Dificultad (1–5) | | | | |

| Pregunta | Respuesta o nota real |
| --- | --- |
| ¿Qué fue lo más confuso? | |
| ¿Hubo algún momento en que no supieras si la aplicación había hecho lo que querías? | |
| Si apareció «experimental» o «la decisión es tuya», ¿qué entendiste? | |
| ¿Te fiarías de lo que te propone? ¿Por qué? | |
| ¿Qué cambiarías primero? | |
| ¿El tamaño del texto, el contraste y los botones te resultaron cómodos? ¿Probaste alguna opción de lectura o la voz? | |

## Después de la sesión

1. Pase la hoja a `observaciones.csv` sin datos que identifiquen a la persona.
2. Por cada problema observado, añada una fila en `hallazgos.csv`: qué pasó, en qué tarea, gravedad descriptiva y cambio propuesto.
3. Cuando el cambio esté hecho, anote la versión de antes y de después. Si puede, repita esa tarea con otra persona y anote el resultado.
4. En la memoria: quién participó (sin identificar), qué hizo cada persona, qué falló, **qué cambió en la aplicación a raíz de ello** y qué limitaciones quedan. Con tres personas los resultados son descriptivos; no calcule porcentajes de éxito generales ni significación estadística.
