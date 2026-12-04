# S12 · Escenario de demostración de principio a fin

## Objetivo y límites

Demostrar que la persona puede pasar de un vídeo a una trayectoria revisada, delimitar una repetición, contrastar ritmo y percepción, registrar una serie, decidir y observar la siguiente. El caso usa una textura animada y registros sintéticos, no un atleta. Las magnitudes espaciales y las referencias de dispositivo son simuladas. No demuestra precisión en gimnasio ni una prueba con usuarios.

Se elige este escenario porque funciona sin descargar modelos ni depender de cámara, micrófono o voz local. El análisis de profundidad es una extensión opcional fuera de este recorrido. El sistema seguirá mostrando texto cuando el navegador no tenga voz española local.

## Preparación

Requisitos básicos: Python 3.11+, Node 22.12+, dependencias del proyecto. La primera instalación necesita acceso a los registros de paquetes; después el recorrido funciona localmente. La forma corta es `python iniciar.py --demo`, que instala lo que falte, compila la interfaz y arranca esta demostración; los pasos equivalentes a mano son:

```powershell
python -m pip install -r requirements.txt
npm ci
npm run build
python demo_sii.py
```

El lanzador imprime la carpeta nueva de esta ejecución y la ruta absoluta de `movimiento-sintetico.mp4`. Mantenga esa terminal abierta y visite `http://127.0.0.1:8001`. Cada lanzamiento utiliza otra carpeta: no borra ni sustituye historiales anteriores. Puede elegir otro puerto con `--port 8003`. Para generar solo los archivos: `python demo_sii.py --prepare-only`.

## Recorrido manual verificable

| Paso | Acción en la aplicación | Resultado que debe observarse |
|---|---|---|
| 1 | Active Modo demostración (ya activo si arrancó con `python iniciar.py --demo`). | Banner de datos sintéticos y sesión de demostración seleccionada con seis series de referencia. |
| 2 | Abra Comandos por voz o texto. Escriba «Prepara una serie de 60 kilos y 3 repeticiones» y aplique tras revisar. Cambie Repeticiones a 1 en el formulario para este clip. | Sesión actual, borrador con 60 kg y una repetición; no se guarda todavía. El texto exacto usa una gramática limitada. |
| 3 | Pulse Analizar el vídeo de esta serie y cargue el archivo impreso por el lanzador. | 61 fotogramas indexados; el archivo es una textura animada de prueba. |
| 4 | En el fotograma 0 introduzca X=120 e Y=60. En Seguir la barra desde la cruz, indique final 60 y solicite propuestas. | 61 puntos propuestos, motivo de fin y tiempo de cálculo. No son válidos automáticamente. |
| 5 | Recorra propuestas, al menos 0, 15, 30, 45 y 60, y revise la textura en el visor. Confirme revisión e incorpore. | Cruz en la textura, puntos incorporados y trayectoria de bajada y subida. La tabla larga queda plegada. |
| 6 | Seleccione inicio=0, fondo/inicio subida=30 y final=60; añada el intervalo. | Una repetición delimitada. |
| 7 | Para esta simulación, referencia Y superior=0, inferior=100, longitud=0,5 m, procedencia Medida directamente y detalle «SIMULACIÓN: 100 píxeles representan 0,5 m; no es una medida física». Confirme plano/longitud y tiempo original únicamente como parámetros del ejemplo sintético. | Campos completos para ejercitar el cálculo. Estos valores no son una medida real ni un protocolo válido con atletas. Nunca trasladarlos a una grabación real. |
| 8 | En Ritmo de las repeticiones use objetivo de subida=1 s y percepción rápida. | Bajada 1,50 s, subida 1,50 s y total 3,00 s. Se comunica la discrepancia respecto al objetivo, conservando ambas fuentes. |
| 9 | Si hay una voz local es-ES, pulse Escuchar revisión del ritmo. Si no, lea el texto. | Lectura o mensaje de voz no disponible; el resultado permanece visible. No es requisito de éxito de la demo básica. |
| 10 | Pulse Calcular y revisar resultados. Revise todas las repeticiones, confirme y vuelva al registro. | Velocidad sintética aproximada 0,267 m/s; borrador con una repetición y medición preparada. |
| 11 | Compruebe 60 kg, una repetición y descanso 180 s; guarde la serie. No conserve el vídeo si no lo necesita. | Serie guardada como sintética y recomendación con motivos; no se certifica profundidad. |
| 12 | Registre Modificar, carga 60 kg y descanso 180 s, con motivo «Decisión de demostración». | Decisión guardada y borrador siguiente preparado; versión/predicción previas conservadas. |
| 13 | Registre otra serie de 60 kg, una repetición y 180 s; procedencia Dispositivo independiente, nombre «Simulador de demostración, no medición real» y velocidad `0,27`. | La siguiente serie sintética se enlaza a la decisión de la anterior. |
| 14 | Abra Historial y validación y exporte JSON. | Dos series nuevas, decisión vinculada al resultado futuro, datos sintéticos identificados y predicción previa conservada. |

No recargue ni cierre la pestaña durante el análisis: las anotaciones y borradores no guardados viven en memoria. Si abandona una preparación, pulse Cambiar vídeo y liberar la caché antes de cargar otro. Para reiniciar la demo, detenga el lanzador con Ctrl+C y ejecútelo de nuevo; se crea otro historial aislado.

## Un fallo recuperable para mostrar

Como ampliación de interacción, active «Texto más grande» y «Contraste alto» en «Lectura y guía de uso». Compruebe que «Tu siguiente paso» cambia al cargar el vídeo y revisar puntos. Con el clip cargado, aplique «Ve al fotograma 30», «Pon el objetivo de subida en 1 segundo» y «He sentido la subida rápida» desde los comandos; deben preparar el visor y la comparación sin guardar una serie. Intente «Ve al fotograma 999»: debe rechazarse sin mover el visor y conservando el texto para corregirlo. Las preferencias de lectura pueden desactivarse al terminar.

Antes del paso 4, ponga X=10, Y=10 y solicite seguimiento hasta 60. Esa zona es uniforme o está próxima al borde y debe producir un mensaje sin crear anotaciones ni series. Corrija X=120, Y=60 y reintente. También puede descartar las propuestas y marcar puntos manualmente. Así se muestra la recuperación ante fallo sin editar código.

## Verificación automática reproducible

```powershell
python -m pip install -r requirements-dev.txt
python demo_sii.py --check
```

La verificación crea otra ejecución aislada, llama a la API y comprueba indexación, propuestas pendientes, fallo recuperable, rechazo antes de revisión, cálculo, persistencia, decisión, siguiente resultado y exportación. Genera `verificacion.json` y `exportacion-demo.json` junto al vídeo. La revisión de puntos se simula explícitamente en ese recorrido automático. La prueba de integración también está en `tests/test_sii_milestones.py`.

La comparación de ritmo y percepción vive en React y no tiene endpoint propio: se verifica con `npm test` y con los pasos 6–9 del recorrido manual. El esqueleto S09 tiene otra prueba específica. Las pruebas no sustituyen la observación de usuarios.

## Registro de ejecución

El estado de cada comprobación automática queda en el informe generado; no se incluye un informe de éxito ficticio en este documento. Para una prueba manual, anote fecha/dispositivo, versión ejecutada, pasos completados, latencias observadas, errores y evidencia visual. Indique si cámara, micrófono y síntesis local se probaron realmente o quedaron fuera. No invente participantes o mediciones.

Ejecución de integración del 22/10/2026: 27 comprobaciones aprobadas. Se conserva una copia del [informe real de esa ejecución](evidencias/s12-verificacion.json). Este informe verifica API/motor y simula la confirmación humana; no acredita una sesión con participantes ni una prueba de dispositivos sensoriales.
