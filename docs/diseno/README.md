# Diseño de interacción: diagramas y mockups, versión inicial y final

Esta carpeta reúne lo que pide la entrega en el punto «mockups y diagramas en su versión inicial y, si han cambiado durante el desarrollo, también en su versión final, con una justificación de los cambios». Todo está en PNG para pegarlo en la memoria; los diagramas tienen además SVG y su fuente editable.

> **Lo que esta carpeta no acredita.** El enunciado dice que los mockups y diagramas deben haber sido revisados por el profesor en clase. En el repositorio no consta ninguna revisión (`hitos/sii/evaluacion/revisiones-docentes.csv` solo tiene la cabecera). Si se enseñaron en clase, hay que anotar ahí la fecha, la versión y los comentarios, y contarlo en la memoria. Además, la versión «inicial» se conservó el 22/10/2026, cuando la aplicación ya estaba empezada: es la primera versión guardada del diseño, no un boceto anterior a programar.

## Qué hay y dónde

| Carpeta | Contenido | Fecha |
| --- | --- | --- |
| [`inicial/wireframes/`](inicial/wireframes) | Siete wireframes de baja fidelidad, W01 a W07 | 22/10/2026 |
| [`inicial/diagramas/`](inicial/diagramas) | Cuatro diagramas: casos de uso, flujo y dos secuencias | 22/10/2026 |
| [`final/diagramas/`](final/diagramas) | Seis diagramas de la aplicación entregada, F01 a F06 (PNG, SVG y fuente `.mmd`) | 04/12/2026 |
| [`final/mockups/`](final/mockups) | Trece capturas de la aplicación funcionando, M01 a M13 | 04/12/2026 |

Las imágenes iniciales son una copia en PNG de `hitos/sii/versiones/v1-previa-revision/`, donde siguen las páginas originales y sus fuentes. Entre la inicial y la final hubo una versión intermedia del mismo 22/10/2026 (nueve diagramas y un octavo wireframe), que se conserva en `hitos/sii/01-wireframes.html` y `hitos/sii/03-diagramas.html`. Los casos de uso CU01 a CU09 están descritos con detalle en `hitos/sii/02-casos-de-uso.md`.

## Versión inicial

| Figura | Qué muestra |
| --- | --- |
| [W01](inicial/wireframes/W01-inicial.png) | Preparar al atleta y la sesión |
| [W02](inicial/wireframes/W02-inicial.png) | Preparar una acción por texto o voz |
| [W03](inicial/wireframes/W03-inicial.png) | Capturar una repetición y revisar la profundidad |
| [W04](inicial/wireframes/W04-inicial.png) | Seguimiento visual de la barra con revisión humana |
| [W05](inicial/wireframes/W05-inicial.png) | Fases, referencia de escala y medición revisada |
| [W06](inicial/wireframes/W06-inicial.png) | Comparar ritmo, objetivo y percepción |
| [W07](inicial/wireframes/W07-inicial.png) | Decisión humana y comprobación posterior |
| [Casos de uso](inicial/diagramas/D-casos-de-uso-inicial.png) | Actores y casos de la primera versión |
| [Flujo](inicial/diagramas/D-flujo-inicial.png) | Del vídeo a la decisión, con las vueltas atrás |
| [Secuencia de vídeo](inicial/diagramas/D-secuencia-vision-inicial.png) | Mensajes entre persona, navegador, servidor y visión |
| [Secuencia de decisión](inicial/diagramas/D-secuencia-decision-inicial.png) | Recomendación, decisión y resultado de la siguiente serie |

## Versión final

En los diagramas finales, lo que aparece **en amarillo es lo que no existía en la versión inicial**, y lo que aparece en rojo son fallos o límites.

| Figura | Qué muestra |
| --- | --- |
| [F01 · Casos de uso](final/diagramas/F01-casos-de-uso.png) | Doce casos: los nueve anteriores más webcam en directo (CU10), postura en press banca y peso muerto (CU11) y asistente conversacional (CU12) |
| [F02 · Arquitectura](final/diagramas/F02-arquitectura.png) | Navegador, servidor local y procesos opcionales, con los archivos de cada pieza. Nada sale del equipo |
| [F03 · Flujo de interacción](final/diagramas/F03-flujo-interaccion.png) | Recorrido principal con las tres formas de apuntar una serie y qué pasa cuando algo falla |
| [F04 · Modelos](final/diagramas/F04-modelos.png) | Qué entra y qué sale de cada modelo o regla, y el límite conocido de la profundidad |
| [F05 · Asistente](final/diagramas/F05-asistente.png) | Estados del diálogo: pregunta lo que falta, pide confirmación y nunca guarda |
| [F06 · Secuencia del bucle](final/diagramas/F06-secuencia-decision.png) | Observa, asimila, predice y actúa, con el conflicto entre pestañas |

| Captura | Pantalla |
| --- | --- |
| [M01](final/mockups/M01-resumen-primeros-pasos.png) | Resumen al abrir por primera vez, con «Primeros pasos» |
| [M02](final/mockups/M02-resumen-demostracion.png) | Resumen con los datos de ejemplo |
| [M03](final/mockups/M03-evaluar-sentadilla-video.png) | Evaluar sentadilla: vídeo o grabación |
| [M04](final/mockups/M04-evaluar-webcam-en-directo.png) | Evaluar sentadilla: webcam en directo |
| [M05](final/mockups/M05-evaluar-press-banca-peso-muerto.png) | Evaluar: press banca y peso muerto |
| [M06](final/mockups/M06-sesion-actual-recomendacion.png) | Sesión actual: registro de la serie, recomendación y decisión |
| [M07](final/mockups/M07-asistente-conversacional.png) | Asistente: confirma, deja el borrador sin guardar y dice cuándo no entiende |
| [M08](final/mockups/M08-analisis-video-seguimiento.png) | Análisis de series: vídeo cargado y 61 puntos en estado «Propuesta» |
| [M09](final/mockups/M09-gemelo-digital.png) | Gemelo digital: modelo carga–velocidad |
| [M10](final/mockups/M10-simulacion-escenarios.png) | Simulación de escenarios |
| [M11](final/mockups/M11-historial-validacion.png) | Historial y validación |
| [M12](final/mockups/M12-texto-grande-contraste-alto.png) | Texto más grande y contraste alto activados |
| [M13](final/mockups/M13-movil-resumen.png) | Resumen en un móvil de 390 píxeles de ancho |

Las capturas se tomaron el 04/12/2026 en una instalación nueva, en modo demostración, con el vídeo sintético `movimiento-sintetico.mp4` que genera `python iniciar.py --demo`. Los datos que se ven son inventados. La webcam (M04) aparece sin imagen porque el equipo donde se capturó no tiene cámara.

## Qué cambió entre la versión inicial y la final, y por qué

| Cambio | Antes | Ahora | Motivo | De dónde sale |
| --- | --- | --- | --- | --- |
| Tres ejercicios | Solo sentadilla | Sentadilla, press banca y peso muerto, cada uno con su modelo | Un cuaderno de entrenamiento con un solo ejercicio no cubre una sesión real. En peso muerto la barra sube primero, así que cambió qué fases se marcan | Decisión de desarrollo (03/12/2026) |
| Asistente conversacional (CU12, F05, M07) | Una orden suelta por texto o voz (W02) | Diálogo que pregunta el dato que falta, pide confirmación y admite correcciones | Una orden incompleta se rechazaba sin más. Se eligió un diálogo por reglas y no un modelo de lenguaje porque toca el registro y tiene que ser predecible | Decisión de desarrollo (03/12/2026) |
| Estados «Propuesta», «Revisada» y «Guardada» (M08) | Avisos de texto distintos en cada pantalla | El mismo indicador de tres pasos en el seguimiento, el cálculo y el registro | No se distinguía bien lo que propone la aplicación de lo que ya está guardado | Ensayo técnico del 03/12/2026 (`hitos/sii/evaluacion/piloto-sesion-20261203.md`), no usuarios |
| La recomendación dice de qué serie parte (M06) | «Recomendación» sin referencia | «Se refiere a tu última serie realizada: 80 kg × 3…» | Tras guardar no quedaba claro a qué serie se refería | Mismo ensayo técnico |
| Evaluar sentadilla en tres pestañas (M03 a M05) | Una pantalla de captura y profundidad (W03) | Vídeo y grabación, webcam en directo, y press banca y peso muerto | Se añadieron la webcam con conteo de repeticiones (CU10) y la postura en los otros dos ejercicios (CU11) | Decisión de desarrollo |
| Segundo clasificador de profundidad y comprobación cruzada (F04) | Un clasificador que da una sugerencia o se abstiene | Dos clasificadores; si se contradicen, el resultado deja de mostrarse como favorable | Las pruebas con vídeos reales mostraron que un solo modelo daba lecturas que no se sostenían | Pruebas con vídeos públicos (`docs/MODELO.md`) |
| Primeros pasos, glosario y datos de ejemplo (M01) | El Resumen daba por hecho que ya había una sesión | Tarjeta de primeros pasos, glosario y botón «Probar con datos de ejemplo» | Quien abría la aplicación sin contexto no sabía por dónde empezar | Revisión del 03/12/2026 pensando en un atleta sin contexto |
| Navegación (M02) | Cuatro entradas en una lista | Siete secciones en tres grupos | Al crecer la aplicación, una lista plana ya no se leía | Decisión de desarrollo |
| Arquitectura (F02) | Navegador, FastAPI, OpenCV e historial | Se añaden el asistente en el navegador, el detector de la webcam y los procesos opcionales separados | Los modelos de postura necesitan otra versión de Python; separarlos permite que el resto arranque sin ellos | Decisión técnica |
| Arranque | Varios comandos a mano | `python iniciar.py` | La rúbrica valora que arranque en otra máquina siguiendo el README | Requisito de la entrega |

Lo que **no** cambió: el recorrido central (vídeo, propuesta de trayectoria, revisión humana, fases, velocidad, decisión y siguiente serie), que la persona siempre decide, y que todo se ejecuta en el propio equipo. W04 a W07 siguen describiendo bien las pantallas actuales.

Ningún cambio de la tabla anterior viene de sesiones con usuarios. Los que sí vienen de ellas son posteriores a las capturas y están en la tabla siguiente.

### Cambios derivados de las sesiones con usuarios (04/12/2026)

| Sesión | Qué pasó | Cambio aplicado |
| --- | --- | --- |
| U01 | Tras la parada del seguimiento volvió a marcar el mismo borde liso del disco | El aviso dice que se pruebe con otro detalle y enseña un ejemplo de borde liso y otro de detalle con contraste |
| U02 | Atribuyó a la subida el tiempo de la bajada y la subida juntas | Bajo la tabla de ritmo se indica de qué fotograma a cuál se mide la subida |
| U03 | No consiguió colocar la primera marca solo con teclado | Vista ampliada ×4 del punto elegido, que se actualiza con las coordenadas y las flechas |

Las capturas M08 no muestran todavía estos tres cambios. Están aplicados en el código, pero no se han vuelto a probar con participantes. El detalle de cada sesión está en [`hitos/sii/evaluacion/sesiones-usuarios.md`](../../hitos/sii/evaluacion/sesiones-usuarios.md).

## Un límite que los diagramas no deben esconder

La lectura de profundidad **no es fiable en sentadillas reales con barra**. En la prueba del 03/12/2026 con vídeos públicos, doce de dieciséis tramos no fueron evaluables y en los cuatro restantes los dos clasificadores se contradijeron. Por eso F04 lo marca en rojo y la aplicación lo presenta como experimental. Los detalles están en `docs/MODELO.md`.

## Cómo regenerar las figuras

Los diagramas finales se escriben en Mermaid (`final/diagramas/*.mmd`). Para volver a generar los SVG y PNG después de editar una fuente hacen falta los paquetes `mermaid` y `playwright` de Node, que no son dependencias de la aplicación:

```bash
node docs/diseno/render.mjs
```

También se pueden pegar los `.mmd` en [mermaid.live](https://mermaid.live) y exportar desde ahí. Los diagramas iniciales se regeneran con `python hitos/sii/versiones/v1-previa-revision/generar_diagramas.py`.
