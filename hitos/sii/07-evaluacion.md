# Protocolo y registro de evaluación con usuarios

Estado: **ejecutado el 4 de diciembre de 2026 con tres participantes (U01, U02 y U03)**. Las notas de cada sesión, la comparación y los cambios que salieron de ellas están en [evaluacion/sesiones-usuarios.md](evaluacion/sesiones-usuarios.md). Esos cambios se aplicaron después y no se han vuelto a probar con participantes. `participantes.csv` y `tareas.csv` solo indican que cada sesión y cada tarea se hicieron; `observaciones.csv` y `hallazgos.csv` se quedaron en la cabecera: el registro válido son esas notas.

Conviene no confundir dos cosas: las **sesiones con personas** son las tres anteriores; el **piloto técnico** del 3 de diciembre ([evaluacion/piloto-sesion-20261203.md](evaluacion/piloto-sesion-20261203.md)) lo recorrió el propio equipo, sin participantes, y solo comprueba que el recorrido funciona.

Referencia: enunciado del proyecto §7.2, página 11 del PDF. Se requieren al menos tres personas ajenas al grupo y distintas del profesor, en sesiones de 10–15 minutos. Ni los participantes ni los resultados son inventados. Lo que sigue es el protocolo que se preparó para esas sesiones.

## Preparación por el alumno

1. Elegir tres participantes y asignar códigos locales U01, U02 y U03; no publicar sus nombres, contacto o firma en el repositorio.
2. Registrar experiencia relevante de forma general y voluntaria, dispositivo, versión y fecha. No recopilar edad exacta ni otros datos innecesarios.
3. Explicar qué se observa y qué datos se anotarán; la participación es voluntaria. La autorización para participar y la autorización para grabar imagen/audio son distintas. Si se graba a alguien, aplicar la condición del enunciado de persona adulta y consentimiento explícito. La plantilla no sustituye los procedimientos del centro.
4. Usar por defecto el clip sintético de `demo_sii.py` y un historial de demostración nuevo. La evaluación de interfaz no requiere grabar al participante ni que haga sentadillas.
5. Abrir la aplicación y dejar preparada una sesión de demostración. No dejar completados los pasos que se van a evaluar. Preparar archivos e identificar la grabación sintética no debe revelar dónde están los botones.
6. Verificar servidor, archivo, pantalla y almacenamiento antes de la sesión. Tener anotación manual disponible si falla el seguimiento. Desactivar audio salvo que el participante quiera usarlo y sea compatible.

## Consigna y tareas

Las siguientes son propuestas de objetivos para que el alumno las adapte antes de la sesión. Durante la prueba no se proporcionan instrucciones de operación ni se señala el control que debe pulsarse. El recorrido de botones S12 sirve para preparar al observador, no como tutorial durante esta evaluación.

| Tarea | Objetivo presentado | Éxito observable | Tiempo que anotar |
|---|---|---|---|
| T1 | Revisar el movimiento del archivo de prueba y obtener una trayectoria que se considere revisable | Identifica el vídeo, encuentra seguimiento o marcas manuales, revisa y conserva/corrige propuestas | Inicio, fin o abandono; no imponer un tiempo ideal inventado |
| T2 | Comparar el ritmo del movimiento con un objetivo personal e indicar su percepción | Delimita una repetición y localiza la comparación; reconoce si las fuentes coinciden o difieren | Inicio, fin o abandono; anotar si necesita intervención |
| T3 | Dejar constancia de una serie de demostración y decidir cómo continuar | Guarda una serie sintética y una decisión; encuentra la forma de consultar el historial | Inicio, fin o abandono; distinguir fallo de aplicación y dificultad de interfaz |
| T4 | Preparar una serie y pedir la recomendación conversando con el asistente, por texto o voz | Encuentra los comandos, responde a las preguntas del asistente, confirma y la serie queda en el borrador | Inicio, fin o abandono; anotar si cambia de modalidad |

En sesiones cortas se priorizan T1, T3 y T4, como indica el guion; registrar qué tareas hizo realmente cada persona. Para que T3 no se convierta en una prueba de conocimientos biomecánicos, usar exclusivamente los parámetros sintéticos preparados y no pedir interpretar sus valores como prescripción deportiva. No incluir riesgos físicos como parte de la prueba de usabilidad.

## Observación y ayuda

Observar sin ayudar, tal como pide el enunciado. Registrar navegación equivocada, dudas, intentos, mensajes ignorados, controles no encontrados, interpretaciones de «válido» y cambios de modalidad. Si debe intervenir por un problema de datos o malestar, anotar la intervención y marcar la tarea como asistida/interrumpida. No convertir una tarea asistida en éxito autónomo.

Al terminar, preguntar por la dificultad de la tarea, qué esperaba que ocurriera y qué cambiaría. Una valoración simple de dificultad de 1 a 5 es exploratoria, no un cuestionario validado. No afirmar que se ha aplicado SUS u otra escala si no se ha utilizado su protocolo real.

## Métricas y análisis

- Éxito: autónomo, asistido, no completado o no intentado. Informar siempre denominador y tarea.
- Duración: tiempo observado en tareas comparables. No asignar cero al abandono ni mezclarlo con tiempos de éxito sin indicarlo.
- Errores: contar intentos fallidos y describir qué ocurrió. Un error de modelo no equivale automáticamente a un error de interacción.
- Conflicto: comprobar si distingue percepción, objetivo, medición y sugerencia del sistema. No evaluar si «siente bien» el esfuerzo.
- Accesibilidad: observar tamaño de texto, contraste, foco, teclado y alternativas de texto/voz. No diagnosticar una discapacidad ni concluir accesibilidad universal con tres personas.
- Comparación guiada/manual opcional: alternar el orden entre participantes, registrar experiencia previa y no atribuir causalidad fuerte a una muestra pequeña.

Con tres participantes, presentar hallazgos descriptivos y casos concretos. No inventar porcentajes de precisión de visión, significación estadística, mejoras de seguridad o resultados de entrenamiento.

## Archivos preparados

- `evaluacion/guion-sesion.md`: hoja lista para usar en cada sesión, con la consigna, las tareas tal como se leen, la hoja de observación y las preguntas finales.
- `evaluacion/participantes.csv`: códigos U01–U03 con la fecha de su sesión (4/12/2026).
- `evaluacion/tareas.csv`: objetivos de las cuatro tareas y su estado.
- `evaluacion/observaciones.csv`: solo cabecera, para anotaciones reales.
- `evaluacion/hallazgos.csv`: solo cabecera, para relacionar hallazgo, cambio y repetición de prueba.

Las evidencias de las sesiones son las notas de `evaluacion/sesiones-usuarios.md`; estos CSV solo remiten a ellas. Antes de compartirlos, revisar que no incluyan datos identificativos.

## Cierre del análisis por el alumno

Describir quién participó de forma no identificativa, qué hizo cada persona, qué falló, qué cambió después y qué limitaciones permanecen. Conservar versiones antes/después y la referencia a la observación que motivó cada cambio. Si una mejora se propuso por inspección técnica y no por usuarios, declararlo así.
