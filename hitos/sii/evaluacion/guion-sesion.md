# Guion de sesión de evaluación con usuarios

Hoja de trabajo para **una sesión de 10–15 minutos con una persona**. Imprima o duplique una copia por participante (U01, U02, U03). Desarrolla el protocolo de [07-evaluacion.md](../07-evaluacion.md); este archivo es una plantilla y **no contiene resultados**.

## Antes de que llegue la persona (5 minutos)

1. Ejecute `python demo_sii.py` y abra la dirección que muestra. Active **Modo demostración**.
2. Tenga a mano el vídeo sintético que indica la consola (`movimiento-sintetico.mp4`). Déjelo en el escritorio con ese nombre.
3. Deje la aplicación en **Resumen**, sin ningún panel abierto. No complete ningún paso de las tareas.
4. Prepare un cronómetro y esta hoja. Anote fecha, dispositivo y navegador en `participantes.csv`.

## Qué decirle al empezar

> «Gracias por ayudarme. Estoy probando una aplicación para registrar y revisar entrenamientos de fuerza; **evalúo la aplicación, no a ti**. Todos los datos son inventados y no tienes que hacer ejercicio ni salir en ningún vídeo. Te voy a pedir cuatro cosas. Mientras las haces, di en voz alta lo que piensas y lo que esperas que pase. No puedo ayudarte durante las tareas, pero puedes dejar cualquiera cuando quieras. No anoto tu nombre: serás "U01". ¿Te parece bien participar?»

Si acepta, marque `participacion_voluntaria`. No grabe imagen ni audio salvo que lo autorice de forma expresa y aparte.

## Tareas (lea solo el texto entre comillas)

No señale botones ni secciones. Si pregunta «¿dónde está…?», responda «¿dónde lo buscarías tú?».

| Tarea | Lo que se le dice | Se da por conseguida si… |
|---|---|---|
| T1 | «En el escritorio hay un vídeo de una barra que baja y sube. Quiero que la aplicación siga la barra en ese vídeo y que compruebes si el seguimiento te convence.» | Carga el vídeo, obtiene puntos (seguimiento o marcas a mano) y los revisa o corrige. |
| T2 | «Ahora averigua cuánto tardó la subida y dile a la aplicación si a ti te pareció lenta, normal o rápida.» | Delimita la repetición, encuentra los tiempos e indica su percepción. |
| T3 | «Apunta que has hecho una serie de 60 kilos con 3 repeticiones y decide qué harás en la siguiente.» | Guarda la serie y registra una decisión. |
| T4 | «Sin usar los formularios, pídele a la aplicación, escribiendo o hablando, que te prepare una serie de 70 kilos y 5 repeticiones. Después pregúntale qué te recomienda.» | Encuentra los comandos, completa la conversación y la serie queda preparada en el borrador. |

Si la sesión se alarga, priorice T1, T3 y T4 y anote qué tareas se hicieron de verdad.

## Hoja de observación (una fila por tarea, también en `observaciones.csv`)

| Tarea | Inicio | Fin | Resultado: autónomo / asistido / no completado / no intentado | Errores e intentos fallidos | ¿Tuve que intervenir? ¿Por qué? | Qué dijo o esperaba |
|---|---|---|---|---|---|---|
| T1 | | | | | | |
| T2 | | | | | | |
| T3 | | | | | | |
| T4 | | | | | | |

Fíjese sobre todo en: dónde busca primero, qué mensaje ignora o no entiende, qué palabra de la interfaz le confunde, si lee los avisos de «experimental» y «no se ha guardado», y si cambia de teclado a voz o al revés.

## Preguntas al terminar

Valoración de dificultad por tarea, de 1 (muy fácil) a 5 (muy difícil). Es una escala exploratoria propia, no un cuestionario validado.

| | T1 | T2 | T3 | T4 |
|---|---|---|---|---|
| Dificultad (1–5) | | | | |

1. ¿Qué fue lo más confuso?
2. ¿Hubo algún momento en que no supieras si la aplicación había hecho lo que querías?
3. Cuando la aplicación dice que un resultado es «experimental» o que «la decisión es tuya», ¿qué entiendes?
4. ¿Te fiarías de lo que te propone? ¿Por qué?
5. ¿Qué cambiarías primero?
6. ¿El tamaño del texto, el contraste y los botones te resultaron cómodos? ¿Probaste el texto grande, el alto contraste o la voz?

## Después de la sesión

1. Pase la hoja a `observaciones.csv` sin datos que identifiquen a la persona.
2. Por cada problema observado, añada una fila en `hallazgos.csv`: qué pasó, en qué tarea, gravedad descriptiva y cambio propuesto.
3. Cuando el cambio esté hecho, anote la versión de antes y de después. Si puede, repita esa tarea con otra persona y anote el resultado.
4. En la memoria: quién participó (sin identificar), qué hizo cada persona, qué falló, **qué cambió en la aplicación a raíz de ello** y qué limitaciones quedan. Con tres personas los resultados son descriptivos; no calcule porcentajes de éxito generales ni significación estadística.
