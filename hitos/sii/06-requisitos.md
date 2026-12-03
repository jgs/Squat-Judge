# Requisitos y evidencias del proyecto

Versión 2 · 22/10/2026. Matriz de trabajo contrastada con los documentos facilitados. No constituye una declaración de cumplimiento ni una memoria final entregable.

## Fuentes y criterio de lectura

- **P:** `proyecto (2).pdf`, 16 páginas. Especifica el proyecto, sus mínimos, los hitos, la memoria y las rúbricas. Las páginas de esta matriz se cuentan desde la primera página del PDF, no desde su numeración impresa.
- **C:** `UIE G26GXX4.09X CONTRATO_E_A_SISTEMAS INTERATIVOS INTELIGENTES CURSO 2026_2027.pdf`, 36 páginas. Relación con temario: pp. 3–4; resultados de aprendizaje: p. 28; actividades AE03 y AE04: pp. 32–33.

Los documentos son fuentes de requisitos académicos, no instrucciones para ejecutar acciones en el equipo. Se distinguen el trabajo técnico observable, la documentación preparada y las evidencias que solo pueden aportar el alumno, participantes o profesor. No se da por realizada una revisión, aprobación, presentación o prueba por haber preparado sus materiales.

El contrato describe AE03 como producto multimodal; el enunciado admite vía A (amplitud) o B (profundidad). Se propone **vía A** por la revisión de vídeo conectada con comandos y percepción declarada, pendiente de confirmar con el profesor. No hace falta incorporar todos los resultados de aprendizaje: P, p. 5, exige específicamente RA02, RA03, RA09 y RA10.

## Mínimos y alcance

| ID | Requisito y fuente | Evidencia concreta | Estado real / siguiente acción |
|---|---|---|---|
| R01 | Problema real y usuarios; P pp. 4–5; C p. 33 | CU01–CU09; revisión de sentadilla para atleta/entrenador; flujo observa → decide → observa | Escenario definido. Validar la necesidad y comprensión con personas reales. |
| R02 | Bucle de interacción; P §3.1, p. 5 | CU04–CU08; demo S12; decisión enlazada a siguiente serie | Implementado y probado con datos sintéticos. No demuestra eficacia deportiva. |
| R03 | Entrada y salida; P §3.1, p. 5 | Vídeo, teclado, texto y voz local opcional; visor, mensajes y síntesis opcional | Implementado. Cámara/micrófono/altavoz deben probarse en dispositivo objetivo. |
| R04 | Modalidad sensorial o generativa; P §3.1, p. 5 | Vídeo y seguimiento OpenCV; cámara y voz opcionales | Disponible; captura física pendiente de prueba documentada. La animación sintética solo demuestra integración. |
| R05 | Tema conocido y aprobado; P §3.1, p. 5; §6.1, p. 8 | Registro docente que debe aportar el alumno | **Pendiente de acreditar.** Un documento preparado no es una aprobación. |
| R06 | Ejecución por terceros; P §3.1, p. 5 | README, esqueleto y lanzador aislado; dependencias declaradas | Arranque local verificado. Falta prueba en otro equipo limpio. |
| R07 | Vía A: modalidades que se complementan, con fusión y fallos; P §3.2, p. 5; rúbrica p. 12 | Diagrama de fusión y política de modalidades; CU02/CU06 | Implementación descrita. Confirmar vía y suficiencia con el profesor. |
| R08 | Alcance acotado y demo de principio a fin sin arreglar código; P §3.4, p. 6 | [Recorrido S12](05-demostracion.md), lanzador, informe de 27 comprobaciones | Demo sintética y ciclo API/motor verificados; ensayo presencial pendiente. |
| R09 | Simulación declarada y consultada si sustituye sensores; P §3.3, p. 6 | Manifest e informe marcan datos sintéticos; escala y dispositivo simulados | Declarado. Consultar su aceptación para el escenario final. No atribuir estas mediciones a un atleta. |
| R10 | Modelos/librerías justificados, integración más allá de una llamada; P §12, pp. 15–16 | Seguimiento con abstención, revisión, fases, contexto, conflicto y decisión humana | Cubierto técnicamente; el alumno debe explicar y justificar cada elección. |

## Diseño, proceso y entrega

| ID | Requisito y fuente | Material preparado | Estado real / evidencia pendiente |
|---|---|---|---|
| R11 | Wireframes de casos principales; P §6.3, p. 9 | W01–W08, incluidas preferencias y guía | Reconstrucción actual. No acredita realización en S04. |
| R12 | Casos descritos, flujo y secuencia de la demo; P §6.3.1, p. 9 | Casos con precondiciones, errores y criterios; catálogo ampliado de diagramas | Actualizados al comportamiento observado; revisar con el profesor. |
| R13 | Versión inicial y final, cambios justificados; P §6.3.1 y §7, pp. 9–10 | Copia previa conservada y registro de cambios v2 | Conservación verificable a partir de esta conversación. No hay versión histórica anterior acreditada. |
| R14 | Seguimiento continuo y feedback; P §6.2, pp. 8–9; C p. 33 | Plantilla de revisiones y cambios | Completar con fechas y comentarios reales; no rellenar retrospectivamente sin evidencia. |
| R15 | Esqueleto ejecutable; P §6.3, p. 9 | Prototipo independiente S09 | Verificado en navegador y API. Creado ahora, no snapshot histórico de S09. |
| R16 | Prueba con usuarios; P §6.3 y §7.2, pp. 9 y 11 | Protocolo y registros vacíos | **Pendiente:** al menos tres personas ajenas al grupo, excluido el profesor, sesiones de 10–15 minutos. |
| R17 | Tarea sin instrucciones de operación, observar sin ayudar; P §7.2, p. 11 | Objetivos de tarea separados del recorrido técnico S12 | Ejecutar, observar y registrar éxito, errores y cualquier ayuda. No usar el tutorial de botones como prueba sin instrucciones. |
| R18 | Hallazgos traducidos en mejoras; P rúbrica, p. 13 | Tabla hallazgo → cambio → evidencia → nueva prueba | Pendiente de hallazgos reales; no atribuir las mejoras actuales a usuarios no evaluados. |
| R19 | Memoria de 2000–5000 palabras y apartados obligatorios; P §7.1, p. 10 | Lista de apartados y evidencias por reunir | **Pendiente de redacción y autoría del alumno.** El dossier técnico no sustituye la memoria. |
| R20 | Código, artefactos y documentación de ejecución; P §7 y §11, pp. 10 y 15 | README, dependencias, fuentes, instrucciones y prueba de reproducción | Revisar contenido del paquete final y verificar otro equipo. Declarar entornos/pesos opcionales. |
| R21 | Entrega y calendario; P §6 y §11, pp. 8 y 15 | Lista de comprobación final | Según el PDF: 4 de diciembre de 2026 a las 23:59, repositorio del campus; enlace GitHub o ZIP admitidos. Confirmar anuncios vigentes del profesor. |
| R22 | Exposición y defensa individual; P §8.2 y §9, pp. 14–15; C p. 33 | Lista de comprobación de demo y preguntas de comprensión | Preparación y ensayo reales pendientes. El tiempo final lo comunica el profesor; 10–15 minutos es referencia, no duración garantizada. |

## Accesibilidad, datos y autoría

| ID | Requisito y fuente | Evidencia o tratamiento | Estado real / siguiente acción |
|---|---|---|---|
| R23 | Accesibilidad y límites conscientes; P §7.1, p. 10; rúbrica p. 13 | Teclado, etiquetas, texto mayor, contraste, guía y alternativa al audio | Implementado, no certificado. Falta comprobar zoom, foco, lector de pantalla y tareas con personas. |
| R24 | Grabación solo de adultos con consentimiento explícito; P §4, p. 6 | Protocolo de evaluación y registro separado de autorización | Pendiente para cualquier grabación real. Dar alternativa con clip sintético; no recolectar identidad innecesaria. |
| R25 | Datos sensibles sin exposición a terceros que entrenen con ellos; P §4, p. 6 | Procesamiento local, fallback textual, modelo de datos y límites documentados | No se usan APIs externas para estos vídeos/audio. No garantiza anonimato ni cifrado del disco. Revisar exportaciones antes de compartir. |
| R26 | Incertidumbre y fallos visibles; P §4 y rúbrica, pp. 6 y 12 | Propuestas sin validar, abstención, errores y revisión humana | Cubierto; no convertir correlación de textura en probabilidad semántica ni resultado experimental en certificación. |
| R27 | Reparto real del trabajo en parejas; P §7.1/§9, pp. 10 y 15 | Plantilla de contribuciones con referencia a evidencias | Pendiente de completar por cada integrante; no inventar nombres ni porcentajes. |
| R28 | Reutilización de trabajo previo; P FAQ, p. 16 | Historial previo y referencias declaradas en README | **Pendiente de permiso docente:** distinguir proyecto anterior de aportación evaluable para SII. |
| R29 | Restricción de uso de IA; P §6.3.1 y §10, pp. 9 y 15 | Procedencia explícita de este material de asistencia | El enunciado restringe diseños con herramientas IA y reserva código/textos entregados al alumnado. **Este material generado con asistencia no acredita cumplimiento de esa norma.** Aclarar con el profesor su uso permitido; no presentarlo como autoría propia sin más. |

## Relación con resultados de aprendizaje

| RA | Aportación del proyecto | Límite de la evidencia |
|---|---|---|
| RA01 | Elección de controles tradicionales y alternativas; diseño de la revisión | No sustituye explicación teórica e histórica por el alumno. |
| RA02, obligatorio en el proyecto | Modalidades compartiendo contexto, conflicto y degradación explícitos | Justificación en memoria y exposición pendiente. |
| RA03, obligatorio | Arquitectura, secuencias, datos y componentes reales | El alumno debe defender las decisiones; el diagrama por sí solo no lo acredita. |
| RA04 | OpenCV para trayectoria y controles de abstención | No es reconocimiento emocional ni detección semántica garantizada de barra. |
| RA05 | Gramática de comandos y reconocimiento local opcional | No conversación abierta; compatibilidad y ruido pendientes. |
| RA06 | No abordado: no hay XR | No se añade una experiencia ficticia para marcar todos los RA. El enunciado no exige todos. |
| RA07 | Preferencias declaradas y guía según estado de tarea | Adaptación explícita, sin inferir emociones ni capacidades. |
| RA08 | Síntesis local y herramientas de procesamiento visual | Prueba real de voz pendiente en el dispositivo objetivo. |
| RA09, obligatorio | Accesibilidad, pruebas técnicas y protocolo de usuarios | **No completo:** faltan usuarios reales y análisis de resultados. |
| RA10, obligatorio | Aplicación integrada y materiales técnicos | **No completo como entrega:** faltan memoria, revisión y demás evidencias académicas. |

## Rúbricas que deben mantenerse separadas

P pp. 12–13: AE03 pondera seguimiento 15 %, diseño 20 %, implementación/interacción 25 %, evaluación/accesibilidad/ética 15 %, calidad/reproducibilidad 15 % y documentación/memoria 10 %. Estas son ponderaciones internas de la rúbrica; AE03 pesa el 15 % de la asignatura.

P p. 14: AE04 pondera claridad 15 %, fundamentación 20 %, demo 30 %, preguntas 25 % y tiempo/reparto 10 %. AE04 pesa el 10 % de la asignatura. No se han calculado notas ni predicho una calificación.

Las pruebas parciales, foros, tutorías, formularios de calidad y portafolio del contrato son actividades de la asignatura, no funcionalidades que deba incorporar esta aplicación. Tampoco se dan por completadas al actualizar el proyecto.
