# Interacción, interfaz y Sistemas Interactivos Inteligentes

## Funciones implementadas

El escenario es revisar una serie de sentadillas: la persona marca un detalle de la barra, solicita una propuesta de trayectoria, la inspecciona y corrige, delimita repeticiones y contrasta su percepción del ritmo con los tiempos del vídeo. Puede repetir el proceso sin recargar la aplicación. El teclado, los campos numéricos y la anotación manual ofrecen alternativas al clic sobre la imagen.

La ampliación conecta con diseño centrado en el usuario (unidad I), integración y conflicto entre fuentes (unidad II), visión y representación de trayectorias (unidad IV) y síntesis de voz (unidad V). No incorpora una experiencia XR. Los comandos escritos y la captura local de voz ya existían antes de esta ampliación.

## Arquitectura real

```mermaid
flowchart TD
  A[Persona elige textura con clic o coordenadas] --> B[TrackingAssist React]
  B --> C[POST tracking: vídeo privado e intervalo limitado]
  C --> D[VideoFrames: orientación y tiempos originales]
  D --> E[OpenCV: correlación con plantilla fija]
  E --> F[Propuestas, parada y latencia]
  F --> G{Revisión humana}
  G -->|Descartar o corregir| A
  G -->|Incorporar| H[Conservar puntos previos e invalidar cálculo anterior]
  H --> I[Persona delimita inicio, fondo y final]
  I --> J[Tiempos de fases]
  K[Objetivo personal y percepción declarada] --> L[Comparación explícita entre fuentes]
  J --> L
  L --> M[Texto y síntesis de voz local opcional]
  M --> A
```

`bar_tracking.py` busca una plantilla fija de 21 × 21 píxeles en ventanas locales. Reduce la imagen de trabajo hasta un lado máximo de 640 píxeles y devuelve coordenadas originales. Exige contraste mínimo, correlación de al menos 0,85 y separación de 0,05 frente a máximos lejanos; rechaza saltos al borde de la ventana de búsqueda. Son umbrales de ingeniería, sin calibración estadística con atletas. No detecta que la textura sea realmente una barra ni garantiza que todos los seguimientos incorrectos provoquen abstención.

La petición limita el intervalo a 240 transiciones y 10 segundos de vídeo, con un presupuesto de cálculo comprobado entre fotogramas de 8 segundos. Una decodificación individual lenta puede superar ese presupuesto; no es un límite estricto de latencia. El procesamiento conserva el bloqueo compartido de los lectores de vídeo para evitar accesos simultáneos al decodificador. Conviene usar tramos cortos; durante el seguimiento otras peticiones de vídeo pueden esperar. El contador mostrado mide el trabajo del servidor, incluida la decodificación, y excluye la red y el renderizado.

La API devuelve puntos con `valid=false` y no escribe el historial ni modifica la revisión previa. React solo transforma las propuestas en anotaciones fiables después de una confirmación explícita. Los puntos existentes siempre prevalecen, incluidos los marcados como ocluidos. Incorporar puntos borra el cálculo y la confirmación anteriores del borrador. La calibración, procedencia de escala y revisión final siguen siendo necesarias para registrar velocidades.

## Asistente conversacional local

`frontend/dialogue.js` es un gestor de diálogo por huecos, determinista y sin modelo de lenguaje: todo se ejecuta en el navegador y no sale ningún texto ni audio del equipo. Se eligió frente a un modelo generativo porque las acciones tocan el registro de entrenamiento y deben ser predecibles, explicables y comprobables con pruebas.

- Entiende frases completas o incompletas («prepara una serie», «100 por 5», «descanso de tres minutos») y números dichos con palabras. Si falta un dato lo pregunta; si el valor es imposible lo dice y vuelve a preguntar ese dato.
- Antes de cambiar el borrador pide confirmación y admite correcciones («no, 4 repeticiones») o cancelar. Nunca guarda una serie: eso sigue exigiendo el botón habitual.
- Responde con datos del propio historial: última serie, recomendación de la siguiente (indica de qué serie parte, por ejemplo «Sobre tu última serie realizada (60 kg × 3, sin medición de velocidad)», y ofrece prepararla) y estado de calibración del modelo con lo que falta.
- La entrada puede ser texto o reconocimiento de voz local; la salida es texto en un registro accesible (`role="log"`) y, si se activa, síntesis de voz local.
- Límites: gramática cerrada en castellano, sin memoria entre sesiones ni comprensión de lenguaje libre. Lo que no entiende lo dice y propone ejemplos.

## Estados «Propuesta», «Revisada» y «Guardada»

`frontend/ReviewState.jsx` muestra el mismo indicador de tres pasos en los puntos donde la persona decide si sigue: al recibir los puntos del seguimiento visual, al ver las velocidades calculadas y en el registro de la serie. Cada estado dice qué significa y qué falta para avanzar. Tras guardar, el indicador pasa a «Guardada», resume la serie y avisa de que el formulario ya es un borrador nuevo; desaparece al empezar a editarlo. El panel de recomendación indica también a qué serie se refiere. Estos dos cambios salen del ensayo técnico del 3 de diciembre de 2026 (`hitos/sii/evaluacion/piloto-sesion-20261203.md`), no de sesiones con usuarios.

## Fusión y respuesta al conflicto

`tempo.js` calcula duraciones usando los tiempos originales del decodificador y los extremos marcados. Comprueba orden, límites, visibilidad y coherencia vertical. No emplea FPS nominales, escala espacial ni el clasificador de profundidad. No estima una pausa separada: el usuario marca fondo/inicio de subida y el tiempo anterior pertenece a la primera fase.

`TempoReview` combina la duración media de subida con el objetivo elegido por la persona y una percepción declarada respecto a ese mismo objetivo. Un margen fijo de ±20 % distingue dentro, por encima o por debajo del objetivo. Es una regla de interacción exploratoria, no una regla de entrenamiento validada. Si falta percepción, ofrece añadirla; si difiere, expone la discrepancia y sugiere revisar fases y tiempo original. Ninguna fuente sustituye a la otra. La comparación no genera prescripciones de carga, diagnósticos ni conclusiones sobre fatiga.

## Accesibilidad y recuperación

### Guía y preferencias de interacción

La interfaz añade «Lectura y guía de uso»: texto mayor, contraste alto y guía paso a paso, con elección explícita de la persona. Solo estos tres valores booleanos se recuerdan en el navegador. Si el almacenamiento no está disponible, las preferencias funcionan en memoria. No se infiere experiencia, emoción o capacidad del usuario. El movimiento reducido respeta la preferencia del sistema y hay un enlace de teclado para saltar al contenido principal.

La guía del análisis indica el primer paso pendiente según el borrador y enlaza sus controles: cargar vídeo, revisar puntos, delimitar repeticiones, confirmar referencia/tiempo y calcular/revisar. Sus marcas «Preparado» indican presencia de datos o declaraciones humanas, no exactitud científica. La validación definitiva sigue en el cálculo y la confirmación de revisión.

Los comandos revisados comparten ahora el mismo contexto de vídeo que los controles manuales. «Ve al fotograma 30» selecciona un fotograma disponible; «Pon el objetivo de subida en 1,5 segundos» y «He sentido la subida rápida» preparan las fuentes de la comparación de ritmo. Admiten texto y reconocimiento local de voz cuando es compatible. Requieren un vídeo cargado, no validan puntos ni guardan resultados, y conservan una instrucción fallida para corregirla. La percepción se declara: no se deduce del movimiento.

El objetivo y la percepción se guardan únicamente en el borrador en memoria de cada vídeo. Sobreviven a navegar entre secciones, pero se pierden al recargar o liberar/cambiar el vídeo. Las preferencias de lectura sí se recuerdan de forma separada; el historial de entrenamiento no se almacena en el navegador.

- Campos y controles etiquetados, recorrido por teclado, estado legible y mensajes que no dependen únicamente del color.
- Selección de un punto propuesto para inspeccionarlo en el mismo visor, descarte y vuelta a la anotación manual ante errores.
- Texto disponible cuando no hay voz local española. La voz solo se activa con el botón correspondiente y se cancela al salir del panel.
- Petición de seguimiento cancelada desde el navegador al desmontar su componente. El servidor puede terminar el tramo limitado aunque el cliente ya se haya desconectado.
- Las propuestas y los vídeos temporales no se envían a servicios de terceros. El objetivo y la percepción no se persisten. Las anotaciones incorporadas pueden guardarse con la serie mediante el flujo existente.

## Ideas de LinkedIn incorporadas el 08/11/2026

Se revisaron publicaciones públicas de proyectos y experiencias de visión aplicada al ejercicio. De [Aleksa Simic](https://www.linkedin.com/posts/aleksa-simic-10bba5182_ai-can-recognize-faces-easily-but-ask-it-activity-7370757818422951936-NnxD) se tomó la importancia de comunicar las limitaciones de captura y mantener el procesamiento local. [Mohab Tamer](https://www.linkedin.com/posts/mohab-tamer-negmelden_computervision-poseestimation-nti-activity-7491185935414489088-gJf_) refuerza la separación entre geometría, disponibilidad y clasificación. [Spotter, de Vishal S Patil](https://www.linkedin.com/posts/vishalpatil2004_computervision-deeplearning-machinelearning-activity-7465778544007241728-13N1) inspiró la revisión por repetición y el resumen de la captura.

La implementación propia añade una guía de articulaciones ausentes, disponibilidad de las últimas 30 lecturas y un resumen de hasta 50 resultados con tiempos observados. Permite descargar JSON sin imágenes. No se han copiado modelos, código, porcentajes de precisión ni recomendaciones médicas de esas publicaciones. El resumen distingue lecturas automáticas de etiquetas verificadas y conserva la política aplicada cuando llegó cada resultado. La procedencia y las decisiones se registran en la nota de esta intervención (registro local de mantenimiento, que no se distribuye porque contiene rutas del equipo).

## Referencia externa

Se consultaron el [README general](https://github.com/jeremyipark/vision-demos/blob/main/README.md) y la [demostración chin_ups](https://github.com/jeremyipark/vision-demos/tree/main/chin_ups) de Jeremy Park. La referencia aporta la idea de dividir el movimiento en fases temporales y presentar trayectoria y métricas para inspección. Ese proyecto usa estimación de postura mediante VLM Run; esta ampliación usa seguimiento de textura local con OpenCV, sin copiar su código ni integrar su API. No se atribuyen al seguimiento de textura capacidades de estimación de postura.

## Verificación y trabajo pendiente

La revisión posterior añade pruebas de preferencias corruptas/bloqueadas, persistencia exclusiva de ajustes de interfaz, guía sin vídeo, oclusiones pendientes, órdenes de revisión, rechazo de fotogramas ajenos y conservación del ritmo al navegar. No sustituye una auditoría de accesibilidad ni una prueba de reconocimiento con ruido real.

Las pruebas automatizadas cubren traslación conocida, oclusión, textura repetida, falta de contraste, bordes, escala de imagen, límites de tiempo y fotogramas, aislamiento entre navegadores y modos, ausencia de escrituras al pedir propuestas, conservación de oclusiones manuales, revisión obligatoria, descarte, recuperación y cancelación. Los tests de ritmo usan tiempos no uniformes y casos de discrepancia entre percepción y medición. Los vídeos de prueba son sintéticos; no constituyen validación de precisión en un gimnasio.

Queda pendiente probar clips reales con reflejos, discos girando, oclusiones, varias barras y cámaras móviles, además de compatibilidad y latencia en el dispositivo objetivo. La revisión humana es necesaria incluso si el seguimiento completa el tramo.

Para una evaluación con personas, se puede pedir revisar una repetición, corregir una propuesta y resolver una discrepancia de ritmo. Registrar tiempo de tarea, errores, ayudas solicitadas, facilidad percibida y observaciones anónimas. Repetir con la anotación manual para comparar y alternar el orden de las dos tareas. No se han realizado esas sesiones ni se han inventado participantes, medidas o conclusiones. Este documento describe la implementación; no sustituye una memoria del alumno ni las revisiones docentes.

## Organización de la interfaz

La aplicación usa una navegación agrupada en inicio y evaluación, entrenamiento y seguimiento del modelo. La sesión seleccionada y el espacio de demostración siguen disponibles en el menú. Las preferencias de lectura y los comandos ocupan una barra compacta; sus controles se despliegan cuando se necesitan.

La evaluación de profundidad se organiza en tres pasos: preparar el vídeo, revisar la repetición y consultar el resultado. El vídeo y los controles forman la zona principal. Una guía ilustrada de encuadre y la referencia oficial de la IPF aportan contexto. En móvil, los bloques pasan a una columna y los botones de captura ocupan el ancho disponible.

Los pasos reflejan el estado del flujo, no el avance de la inferencia. Durante el análisis se muestra una espera sin porcentaje estimado. Los resultados conservan la distinción entre estimación del modelo y validez arbitral; las limitaciones y la versión se consultan en los detalles. No se han cambiado pesos, umbrales, etiquetas ni reglas de clasificación.

El resumen, los formularios, tablas, avisos y demás secciones comparten colores, espaciado y controles. Cambiar de sección lleva al inicio del contenido. La vista de resumen reconoce una sesión existente en lugar de pedir siempre preparar la primera.


## Dossier y evidencias de la asignatura

El [dossier navegable](../hitos/sii/index.html) conserva wireframes S04, diagramas y casos de uso S05, esqueleto S09 y demostración S12. La [guía técnica](../hitos/sii/README.md) enlaza requisitos, evaluación, política de datos y preparación de entrega. Son materiales preparados; las revisiones docentes y sesiones con usuarios no se dan por realizadas.

La interfaz se revisó en escritorio y a 390 píxeles, incluidos texto grande y alto contraste. Las capturas están en `output/verificacion-2026-10-23/rediseno-*` y [la evidencia accesible](../hitos/sii/evidencias/guia-accesible.png). Las pruebas automatizadas no sustituyen una auditoría de accesibilidad ni pruebas reales de micrófono, cámara y ruido.

Para una demostración aislada: compilar React y ejecutar `python demo_sii.py` (puerto 8001). `python demo_sii.py --check` comprueba el ciclo API/motor con datos sintéticos. El esqueleto independiente se ejecuta con `python hitos/sii/esqueleto/app.py` (puerto 8002). Los comandos se lanzan desde la raíz del proyecto; consultar [uso y desarrollo](USO.md).
