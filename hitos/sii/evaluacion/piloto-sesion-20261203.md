# Hoja completada · ensayo piloto de evaluación

**3 de diciembre de 2026 · Gemelo digital de sentadilla · Piloto técnico con asistencia de IA.** Hice el recorrido con el vídeo y el historial de demostración, mediante la API y la lógica que usa la interfaz. Tenía a mano los pasos y provoqué un error deliberadamente para comprobar la recuperación. Este ensayo sirve para preparar la prueba con personas. U01, U02 y U03 quedan reservados para las sesiones reales.

| Campo | Registro del piloto |
| --- | --- |
| Código | PILOTO-TÉCNICO |
| Dispositivo | Equipo local Windows |
| Entorno | FastAPI y lógica de interfaz ejecutada con Vite. El ensayo no mide navegación o facilidad de uso en un navegador |
| Material | `movimiento-sintetico.mp4` e historial de demostración aislado |
| Participación y grabación | Ensayo del asistente, sin participantes ni grabación |
| Inicio, fin y duración por tarea | Sin cronometraje de usabilidad. Los 10–15 minutos son el tiempo previsto para cada sesión con una persona |

## Qué pasó en cada tarea

| Tarea | Resultado del ensayo | Qué pasó y qué anotaría |
| --- | --- | --- |
| **T1 · Seguir la barra** | Completada con los datos preparados del clip | Primero marqué a propósito una zona sin textura. La aplicación rechazó el intento. Después usé el punto de referencia y obtuve **61 propuestas**. Seguían pendientes de revisión. Para continuar en el ensayo apliqué la confirmación simulada. Me fijaría en si una persona entiende la diferencia entre tener puntos propuestos y haberlos revisado. |
| **T2 · Revisar el ritmo** | Completada con una percepción de ejemplo | Delimité el movimiento con los fotogramas 0, 30 y 60. La subida duró **1,50 s**. Puse un objetivo de 1 s e introduje «rápida» para probar qué ocurría cuando las dos fuentes discrepaban. El sistema mostró que la subida medida era más lenta que el objetivo y conservó la percepción introducida. |
| **T3 · Registrar serie y decidir** | Completada en el historial sintético | Guardé **60 kg × 3 sin medición de velocidad**, como una serie separada de la repetición del vídeo. Registré una decisión para mantener 60 kg y descansar 180 s como valores del ejemplo. La decisión quedó vinculada a esa serie. |
| **T4 · Preparar otra serie y consultar** | Completada mediante el gestor de diálogo | Pedí 70 kg × 5 y confirmé. El asistente devolvió esos valores para el borrador. Al preguntar por la recomendación, explicó que faltaban datos para proponer una carga concreta y que la decisión seguía siendo mía. Comprobé que se guardó únicamente la serie de T3. |

No asigné «autónomo» o «asistido» ni puntuaciones de 1 a 5. Esos campos describen cómo le fue a cada participante. Aquí pude comprobar el resultado técnico de las cuatro tareas siguiendo un recorrido preparado.

## Respuestas del piloto

| Pregunta | Mi respuesta después del ensayo |
| --- | --- |
| ¿Qué fue lo más confuso? | El cambio entre revisar una repetición del vídeo y registrar la serie de tres repeticiones. Son dos ejemplos distintos. Si la consigna mezcla ambos, es fácil pensar que hay que usar la medición del vídeo para justificar la serie. |
| ¿Hubo algún momento de incertidumbre? | El momento que comprobaría con más cuidado es el seguimiento. Obtener los puntos es un paso y confirmar que sirven es otro. También revisaría si se entiende cuándo el diálogo deja algo preparado y cuándo queda guardado. |
| ¿Qué entendiste por «experimental» o «la decisión es tuya»? | Que la aplicación entrega una estimación o una sugerencia. En T4 me dijo por qué no sugería un peso concreto. La decisión de la siguiente serie era mía y podía registrarla igualmente. |
| ¿Te fiarías de lo que propone? | Me valdría para revisar un intento y entender qué datos se han usado. Para tomar una decisión basándome en el vídeo, querría poder comprobar los puntos y el encuadre. En el ejemplo sin velocidad, me sirve que explique por qué no da una carga. |
| ¿Qué cambiarías primero? | Separaría visualmente los estados «Propuesta», «Revisada» y «Guardada» en el punto donde la persona tiene que decidir si sigue. En el asistente mostraría también a qué serie se refiere cuando se le pregunta por una recomendación. |
| ¿Qué tal el tamaño, el contraste y la voz? | Este ensayo ejecutó la lógica de la aplicación. La comodidad visual, la accesibilidad con teclado y la voz física quedan por probar con personas y en el dispositivo de la presentación. |

## Hallazgos a contrastar

| Tarea | Observación técnica | Qué comprobaría en la sesión real |
| --- | --- | --- |
| T1 | El intento sobre una zona sin textura fue rechazado y una semilla válida permitió recuperarlo. | Si la persona entiende qué corregir y puede reintentar sin indicarle el control. |
| T2 y T3 | El vídeo aporta una única repetición. La serie de 60 kg × 3 requiere un registro aparte. | Si la consigna diferenciada evita que la persona intente reutilizar la medición del clip para tres repeticiones. |
| T4 | El diálogo devolvió el borrador y respondió con la recomendación asociada al contexto de la última serie realizada. | Si la persona sabe qué se ha guardado, qué queda en el borrador y por qué recibe una respuesta sin carga. |

Con este piloto queda comprobado que las tareas se pueden ejecutar con datos sintéticos. Lo que quiero observar en las sesiones reales es cómo encuentra la persona cada paso por su cuenta y si entiende qué está revisando, decidiendo o guardando. Los registros de participantes, observaciones y hallazgos de usuarios siguen separados de este ejemplo.

Evidencia local del ensayo. [Salida del diálogo y del cálculo de ritmo](piloto-evidencia/dialogo.json) e [historial sintético con la serie y decisión](piloto-evidencia/historial-demo.json).

## Cambios aplicados tras el ensayo

Los dos cambios propuestos arriba están hechos en la aplicación. Proceden de este ensayo técnico y no cuentan como cambios derivados de la evaluación con usuarios.

| Propuesta del ensayo | Cambio aplicado | Dónde |
| --- | --- | --- |
| Separar «Propuesta», «Revisada» y «Guardada» donde la persona decide si sigue | Indicador de tres pasos con el estado actual y lo que falta para avanzar, en el seguimiento visual, en los resultados calculados y en el registro de la serie. Tras guardar muestra «Guardada» y avisa de que el formulario es un borrador nuevo | `frontend/ReviewState.jsx`, `TrackingAssist.jsx`, `App.jsx` |
| Mostrar a qué serie se refiere la recomendación | El asistente y el panel de recomendación nombran la última serie realizada, con carga, repeticiones y si tiene medición de velocidad | `frontend/dialogue.js`, `App.jsx` |
