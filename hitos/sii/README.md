# Hitos S04, S05, S09 y S12 · Sistemas Interactivos Inteligentes

Versión 2 · 22/10/2026, actualizada el 04/12/2026 · Proyecto Atleta / Barra.

Este paquete reúne los entregables de diseño y demostración solicitados. Se ha preparado a partir de la implementación existente. Los wireframes son una reconstrucción del diseño actual: no se presentan como documentos históricos creados antes de programar. La evaluación con tres participantes se hizo el 4/12/2026 (véase S13).

Abra `index.html` en un navegador para recorrer el dossier. No necesita Internet, un servidor ni bibliotecas externas para leerlo. Los wireframes y los diagramas se pueden imprimir desde el navegador.

| Hito | Entregable | Estado y comprobación |
|---|---|---|
| S04 | [Wireframes de los casos principales](01-wireframes.html) | Ocho pantallas de baja fidelidad, con estados, errores y alternativas de interacción. Reconstrucción actual pendiente de revisión docente. |
| S05 | [Casos de uso](02-casos-de-uso.md), [diagramas](03-diagramas.html) y fuentes en `diagramas/` | Casos con precondiciones, recorrido normal, alternativas y resultado; diagramas de casos, flujo y secuencia. |
| S09 | [Esqueleto independiente](04-esqueleto.md) | Interfaz y API conectadas; módulos de IA explícitamente pendientes. Se ejecuta con dependencias básicas del proyecto. |
| S12 | [Demostración reproducible](05-demostracion.md) | Aplicación completa, vídeo sintético y datos aislados; comprobación automática API/motor y recorrido manual de interfaz. |
| S13 | [Protocolo de evaluación](07-evaluacion.md) y [sesiones con tres personas](evaluacion/sesiones-usuarios.md) | Tres sesiones hechas (U01 a U03) y tres cambios aplicados; falta repetir las tareas para comprobarlos. |
| S14 | [Preparación de memoria y entrega](09-entrega-revisiones.md) | Lista de comprobación; memoria, revisión y entrega pendientes. |

La [matriz de requisitos](06-requisitos.md) relaciona contrato y enunciado con 28 requisitos, evidencias y pendientes. La [política de interacción y datos](08-interaccion-datos.md) concreta fusión, conflicto, degradación y conservación. Se entrega una galería de nueve diagramas y una copia previa preservada en `versiones/v1-previa-revision/`.

Las secuencias largas tienen dos láminas con numeración continua para lectura e impresión. La verificación documental está en `evidencias/verificacion-documental-v2.json`; comprueba enlaces, anclas, idioma, texto alternativo, SVG y recuentos. Es una comprobación de integridad del dossier, no una auditoría de accesibilidad ni una evaluación de usuarios.

## Ejecución desde la raíz del proyecto

```powershell
# Esqueleto S09, independiente de la aplicación completa:
python hitos/sii/esqueleto/app.py
# Abra http://127.0.0.1:8002

# Aplicación completa S12 (compile primero si es necesario):
npm ci
npm run build
python demo_sii.py
# Abra http://127.0.0.1:8001 y active Modo demostración (ya viene activo con `python iniciar.py --demo`).

# Comprobación automática de la integración S12 (requiere requirements-dev.txt):
python demo_sii.py --check
```

Cada ejecución de `demo_sii.py` crea una carpeta distinta bajo `data/sii/runs/`, excluida de Git por la regla existente para `data/`. No sustituye `data/real.json` ni `data/demo.json` del usuario. El vídeo, el manifiesto y, cuando se usa `--check`, el informe y la exportación se conservan en esa carpeta. La verificación modifica únicamente el historial de esa ejecución de prueba.

## Trazabilidad

| Caso | Wireframe | Componentes reales | Evidencia prevista |
|---|---|---|---|
| CU01 Perfil y sesión | W01 | `Profile`, `NewSession`, `Store` | Sesión creada, seleccionada y persistida. |
| CU02 Instrucción por texto/voz | W02 | `Commands`, `parseCommand` | Borrador preparado sin guardar automáticamente. |
| CU03 Captura y profundidad opcional | W03 | `DepthReview`, `depth_service` | Clip revisado y sugerencia o abstención; requiere entorno/modelo local. |
| CU04 Vídeo y trayectoria | W04 | `VideoAnalysis`, `TrackingAssist`, `VideoFrames`, `track_bar` | Propuestas revisables, parada ante error y anotaciones conservadas. |
| CU05 Fases y velocidad | W05 | `VideoAnalysis`, `analyse` | Intervalos revisados y escala confirmada antes de registrar m/s. |
| CU06 Ritmo y percepción | W06 | `TempoReview`, `phaseTimings`, `tempoFeedback` | Comparación visible, conflicto explícito y texto disponible sin voz. |
| CU07 Decisión y siguiente serie | W07 | `Recommendation`, `DecisionForm`, `add_set` | Decisión humana enlazada a la siguiente serie de la misma sesión. |
| CU08 Historial y exportación | W07 | `History`, `validation`, exportación API | Exportación local y predicción previa conservada. |
| CU09 Preferencias y guía | W08 | `InteractionPreferences`, `ReviewGuide`, `reviewSteps` | Adaptación explícita y siguiente paso según borrador; no certifica datos. |

W07 muestra dos vistas sucesivas, no un nuevo panel único que no exista en la aplicación.

## Versiones y pendientes reales

Actualización de interacción del 22/10/2026: se incorpora guía contextual, preferencias explícitas de texto/contraste y comandos de revisión conectados al vídeo y al ritmo. Se actualiza CU02 y la conservación del objetivo/percepción; los wireframes mantienen su carácter de reconstrucción actual, sin aprobación docente acreditada.

Tras aquella actualización de interfaz (octubre; las cifras actuales están en el README principal) pasaban **37 pruebas React**, ESLint y la compilación. La descripción de 30 pruebas más abajo corresponde a la verificación inicial de este paquete, anterior a la ampliación guiada.

- Se entrega la v2 de este paquete; la v1 se conserva en `versiones/v1-previa-revision/`.
- Una revisión futura debe conservar esta versión y añadir los cambios con su motivo y evidencia. Solo se atribuyen a usuarios los tres cambios de `evaluacion/sesiones-usuarios.md`.
- La demostración usa una textura animada, referencias simuladas y registros sintéticos; muestra integración, no precisión deportiva.
- La comprobación automática no pulsa controles de navegador ni prueba micrófono, cámara, altavoces o comprensión humana. Esas verificaciones se describen por separado en S12.

## Verificación de este paquete

El 22/10/2026 se ejecutó `python demo_sii.py --check`: 27 comprobaciones aprobadas sobre un historial nuevo, incluidas propuestas no válidas por defecto, cálculo, decisión, resultado siguiente y separación del modo real. La suite completa de aquella fecha pasó con **163 pruebas Python**; Ruff y compilación Python correctos. El esqueleto se comprobó además en navegador, con conexión y respuesta visibles. La ampliación React conserva las 30 pruebas aprobadas en la revisión anterior; este paquete no cambia componentes React.

Evidencias guardadas: [respuesta del esqueleto](evidencias/s09-conexion.png) e [informe de integración sintética](evidencias/s12-verificacion.json). La observación de usuarios está en `evaluacion/sesiones-usuarios.md`.

## Edición de materiales

Las fuentes principales de texto son los archivos Markdown de esta carpeta. Los SVG se regeneran con `python hitos/sii/generar_diagramas.py`, sin paquetes adicionales. Las páginas de lectura derivadas de Markdown se regeneran con `node hitos/sii/generar_paginas.mjs`, que usa `marked` solo durante la edición. Si no está en la resolución de módulos, se puede pasar como segundo argumento la ruta a su módulo ESM instalado. Leer el HTML entregado no necesita `marked`, Node ni conexión a Internet.
