# Atleta / Barra

**Gemelo digital del sistema atleta–barra para sentadilla, press banca y peso muerto.**

Aplicación local en castellano para registrar entrenamiento, revisar vídeos, medir velocidad con calibración y explorar recomendaciones de carga. Interfaz React y API FastAPI. La revisión y decisión final corresponden a la persona.

El registro, el modelo carga–velocidad y la medición de la barra admiten **sentadilla, press banca y peso muerto**, cada uno con sus variantes y su propio modelo. En peso muerto la barra sube primero y la velocidad se mide del inicio al bloqueo. La evaluación de profundidad y la webcam son específicas de sentadilla.

> **Sobre el nombre.** La aplicación se llama **Atleta / Barra** en todas partes: interfaz, paquete y ZIP de entrega. El repositorio conserva el nombre *Squat-Judge* del primer prototipo, que juzgaba la profundidad de la sentadilla con la webcam. El proyecto cambió de objetivo: hoy lo principal es el registro, la velocidad de la barra y la propuesta de carga, que funcionan con la instalación básica. La lectura de profundidad sigue disponible, pero es experimental y opcional porque necesita TensorFlow y MediaPipe (varios GB) y no es fiable con barra real.

## Arrancar en un minuto

Hay dos formas de conseguirla. Si solo quieres usarla, elige la primera.

| | Qué descargas | Qué necesitas |
| --- | --- | --- |
| **Descargar la aplicación** | El ZIP `atleta-barra-….zip` de la página [Releases](https://github.com/jgs/Squat-Judge/releases) del repositorio. Trae la interfaz ya compilada y los modelos | Solo [Python 3.11 o superior](https://www.python.org/downloads/) |
| **Trabajar con el código** | El repositorio: `git clone https://github.com/jgs/Squat-Judge.git` y `cd Squat-Judge`, o el botón verde **Code → Download ZIP** | Python 3.11 o superior y [Node.js 22.12 o superior](https://nodejs.org/), porque la interfaz se compila en tu equipo |

Después, en los dos casos:

1. Descomprime el ZIP (o entra en la carpeta clonada).
2. Comprueba que tienes lo que pide tu opción en la tabla de arriba.
3. En Windows, haz **doble clic en `Iniciar.bat`**. En cualquier sistema, abre una terminal en la carpeta y escribe `python iniciar.py`.

La primera vez tarda uno o dos minutos en instalar lo necesario; después se abre sola en el navegador. Para verla con datos de ejemplo, sin grabar nada: `python iniciar.py --demo`, que abre directamente una sesión de ejemplo con sus series. Un primer recorrido de tres pasos: abre una sesión, guarda una serie y encuéntrala en «Historial y validación». Los detalles están en [Inicio rápido](#inicio-rápido).

## Qué puedes hacer con ella

- **Apuntar tus entrenamientos** de sentadilla, press banca y peso muerto: peso, repeticiones, descanso y cómo te ha ido cada serie.
- **Medir la velocidad de la barra** con un vídeo grabado de lado con el móvil. Tú marcas un punto de la barra, la aplicación propone el recorrido y tú lo revisas.
- **Recibir una propuesta para la siguiente serie** (mantener, subir o bajar el peso) con sus motivos a la vista. La decisión es siempre tuya y queda apuntada.
- **Revisar la profundidad de una sentadilla** o la postura en press banca y peso muerto con una lectura experimental, que puede fallar y nunca da un levantamiento por válido.
- **Hablarle o escribirle**: «prepara una serie de 100 kilos y 5 repeticiones».

Todo se queda en tu ordenador: no hay cuentas y los vídeos no se suben a ningún sitio. Si solo quieres mirar, la aplicación trae un cuaderno de ejemplo con datos inventados (botón «Probar con datos de ejemplo» en la primera pantalla).

## Inicio rápido

Solo hacen falta **Python 3.11 o superior**, **Node.js 22.12 o superior** (con npm) y un navegador actual. Con el ZIP de Releases, Node.js solo hace falta para `--pruebas`. Comprobado en Windows con Python 3.11 y Node.js 24, y en Linux con Python 3.13 y Node.js 22. La primera instalación descarga dependencias de PyPI y npm; después todo funciona en el propio equipo, sin cuentas ni servicios externos.

Abra una terminal en la carpeta del proyecto (la que contiene este archivo) y ejecute **un solo comando**:

```bash
python iniciar.py
```

(En Windows, si `python` no se reconoce, use `py iniciar.py`; en Linux y macOS, `python3 iniciar.py`.)

En Windows también vale hacer doble clic en `Iniciar.bat`, que ejecuta ese mismo comando y deja la ventana abierta para leer los mensajes.

La primera vez prepara todo sin pedir nada: crea el entorno `.venv`, instala las dependencias, compila la interfaz, arranca la aplicación y abre el navegador en [http://127.0.0.1:8000](http://127.0.0.1:8000). Tarda uno o dos minutos. Las veces siguientes el mismo comando arranca directamente. Si una actualización del proyecto cambia las dependencias (`requirements.txt` o `package-lock.json`), el comando lo detecta y las reinstala. El navegador se abre cuando la aplicación ya responde. Las dependencias de Python se instalan con las versiones exactas con las que se pasaron las pruebas (`requirements-probadas.txt`); si alguna no existe para el Python del equipo, se usan las compatibles más recientes y el comando lo avisa. Deje la terminal abierta; para detener la aplicación, pulse `Ctrl+C`.

| Quiero… | Comando |
| --- | --- |
| Abrir la aplicación | `python iniciar.py` |
| Ver la demostración guiada con datos de ejemplo | `python iniciar.py --demo` |
| Usar otro puerto | `python iniciar.py --port 8010` |
| Ejecutar todas las pruebas | `python iniciar.py --pruebas` |
| Añadir la evaluación de profundidad y la webcam (opcional, varios GB) | `python iniciar.py --profundidad` |

Si falta Python o Node.js, o su versión es antigua, el comando lo dice en una frase y no instala nada a medias. El ZIP de entrega ya trae la interfaz compilada, así que desde el ZIP arranca incluso sin Node.js.

<details>
<summary>Instalación paso a paso, por si prefiere hacerlo a mano</summary>

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npm ci
npm run build
python app.py
```

**Linux o macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
npm ci
npm run build
python app.py
```

Después abra [http://127.0.0.1:8000](http://127.0.0.1:8000) en el navegador. En los arranques siguientes basta con activar el entorno y ejecutar `python app.py`.

</details>

### Qué se ve cuando funciona

- La terminal muestra `Arrancando la aplicación en http://127.0.0.1:8000` (con `iniciar.py`; con `python app.py` dice `Abra http://127.0.0.1:8000 en el navegador`) y, a continuación, `Uvicorn running on http://127.0.0.1:8000`.
- El navegador muestra la aplicación **Atleta / Barra**, con el menú a la izquierda (Resumen, Evaluar sentadilla, Sesión actual, Análisis de series, Gemelo digital, Simulación de escenarios e Historial y validación) y la pantalla **Resumen** abierta.
- La primera vez, **Resumen** muestra una tarjeta de **Primeros pasos** y, más abajo, **Qué significa cada término** (sesión, serie, RPE, RIR…).
- Para probarla sin datos propios, pulse **«Probar con datos de ejemplo»** en esa tarjeta o marque **«Modo demostración · datos sintéticos»** bajo el menú: aparece un aviso amarillo de demostración y tres sesiones sintéticas (press banca, peso muerto y sentadilla) con seis series cada una. En **Gemelo digital** se ve el modelo carga-velocidad calibrado y en **Sesión actual** la recomendación para la siguiente serie.

### Demostración guiada

Este comando prepara un espacio aislado con datos sintéticos y un vídeo generado, sin tocar el historial real:

```bash
python iniciar.py --demo
```

Imprime la ruta del vídeo `movimiento-sintetico.mp4` y arranca en [http://127.0.0.1:8001](http://127.0.0.1:8001) (otro puerto: `python iniciar.py --demo --port 8003`). Con el entorno activado a mano, el equivalente es `python demo_sii.py`. El recorrido completo, paso a paso, está en [el guion de la demostración](hitos/sii/05-demostracion.md).

### Qué es opcional

Nada de esto es necesario para arrancar, usar el registro, el modelo carga-velocidad, la medición de la barra o la demostración. Si falta, la pantalla correspondiente lo indica con un mensaje y el resto sigue funcionando.

| Función | Qué necesita | Dónde se explica |
| --- | --- | --- |
| Evaluación de profundidad de sentadilla y postura de press banca y peso muerto («Evaluar sentadilla») | Python 3.12 además del principal, para TensorFlow y MediaPipe. Los clasificadores ya están en `data/models/`; no se descarga ningún modelo al usarlos | `python iniciar.py --profundidad`, explicado bajo esta tabla, y [Modelos · Entornos opcionales](docs/MODELO.md#entornos-opcionales) |
| Webcam en directo y detector de personas | `ultralytics` y PyTorch en el entorno principal (`requirements-webcam.txt`). El archivo `yolov8n-pose.pt` ya está en el repositorio | Lo instala el mismo `python iniciar.py --profundidad`; detalles en [Uso · Webcam](docs/USO.md#webcam-seguimiento-de-sentadillas-en-directo) |
| Órdenes del juez en el audio (experimental: solo comprobado con voz sintética) | Entorno `.venv-voice` con `requirements-voice.txt` y una descarga única del modelo de voz (unos 500 MB) | [Uso · Instalación](docs/USO.md#instalación-y-ejecución) |
| Pruebas automáticas | `requirements-dev.txt` | `python iniciar.py --pruebas` y [Comprobaciones](#comprobaciones) |

**Evaluación de profundidad, postura y webcam (opcional).** Hace falta tener instalado **Python 3.12** (en Windows queda disponible como `py -3.12`), porque TensorFlow y MediaPipe no publican paquetes para versiones más nuevas. Con eso:

```bash
python iniciar.py --profundidad
```

Crea el entorno `.venv-training` con TensorFlow, coloca MediaPipe aparte en `data/runtime/mediapipe` (sus dependencias son incompatibles con las de TensorFlow; el aviso de pip sobre `protobuf` es esperado) e instala el detector de la webcam en el entorno principal. Ocupa entre 3 y 10 GB según el sistema (en Linux, PyTorch trae además sus bibliotecas de GPU) y tarda varios minutos. No hay que definir ninguna variable: la aplicación encuentra sola esas carpetas. Comprobado en Linux con Python 3.12 en una copia limpia: después de este comando, «Evaluar sentadilla» procesa un vídeo de principio a fin y la pantalla de webcam dibuja las articulaciones sobre imágenes de prueba (falta probarla con una cámara física).

La lectura de profundidad es experimental y **no es fiable en sentadillas reales con barra**; los resultados y sus límites están en [Modelos](docs/MODELO.md). La instalación manual con entornos separados (`.venv-pose` y la variable `SQUAT_POSE_PYTHON`) sigue funcionando y se describe en esa misma guía.

### Problemas típicos

| Síntoma | Solución |
| --- | --- |
| PowerShell no permite ejecutar `Activate.ps1` («la ejecución de scripts está deshabilitada») | Con `python iniciar.py` no hace falta activar nada. Si instala a mano, ejecute antes `Set-ExecutionPolicy -Scope Process RemoteSigned` (solo afecta a esa ventana), o no active el entorno y use `.\.venv\Scripts\python.exe` en lugar de `python` |
| `python` no se reconoce o abre la tienda de Microsoft | Use `py iniciar.py` en Windows o `python3 iniciar.py` en Linux y macOS |
| «La interfaz todavía no está compilada» | Arranque con `python iniciar.py`, que la compila; a mano, `npm ci` y `npm run build` |
| «El puerto 8000 ya está en uso» | La aplicación sigue abierta en otra terminal: ciérrela con `Ctrl+C`, o arranque en otro puerto con `python iniciar.py --port 8010` |
| `npm ci` o `npm run build` fallan con errores de sintaxis o de versión | Compruebe `node --version`: hace falta Node.js 22.12 o superior |
| La página carga pero muestra «No se pudo conectar con el servidor local» | La terminal desde la que se arrancó se ha cerrado; vuelva a ejecutar `python iniciar.py` y pulse «Actualizar datos» |
| La página aparece en blanco o desactualizada tras cambiar el código | Detenga la aplicación, vuelva a ejecutar `python iniciar.py` (recompila si hay cambios) y recargue el navegador |
| «Esta aplicación solo admite acceso local desde este equipo» | Abra exactamente `http://127.0.0.1:8000` o `http://localhost:8000` en el mismo equipo donde corre el servidor |
| En «Evaluar sentadilla» aparece «El entorno de clasificación no pudo procesar el vídeo» o «No evaluable» por falta de entorno | Faltan los entornos opcionales: ejecute `python iniciar.py --profundidad` (apartado anterior). No afecta al resto de la aplicación |
| `python demo_sii.py --check` o `pytest` piden `httpx` | Use `python iniciar.py --pruebas`, que instala las dependencias de desarrollo, o a mano `python -m pip install -r requirements-dev.txt` |

Los datos se guardan en la carpeta `data/` del proyecto (`real.json` y `demo.json`), que Git no sigue salvo los modelos. Para empezar de cero, cierre la aplicación y borre esos dos archivos.

## Escenario de demostración

`python iniciar.py --demo` (o `python demo_sii.py` con el entorno activado) abre un espacio aislado con datos sintéticos y un vídeo generado, sin tocar el historial real. El recorrido, descrito paso a paso en [el guion de la demostración](hitos/sii/05-demostracion.md), es: activar el modo demostración, preparar una serie conversando con el asistente por texto o voz, cargar el vídeo, seguir la barra con el asistente de seguimiento y revisar sus propuestas, delimitar la repetición, contrastar el ritmo medido con la percepción propia, medir la velocidad con una referencia confirmada, guardar la serie, registrar la decisión sobre la siguiente y comprobar en el historial cómo se enlaza con su resultado. Incluye fallos provocados a propósito (un fotograma que no existe, una zona sin textura) para enseñar cómo avisa el sistema.

## Arranque y alcance

Los pasos de instalación están en [Inicio rápido](#inicio-rápido). El servidor debe mantenerse en localhost; la aplicación no está preparada para exposición pública o varios usuarios.

En **Evaluar sentadilla → Webcam en directo** se pueden visualizar articulaciones con **YOLOv8n Pose**, fases y un contador geométrico de repeticiones. La valoración del punto más bajo usa MediaPipe Holistic, que es con lo que se entrenó el clasificador. Al completar cada repetición aparece una estimación experimental de profundidad basada en cinco imágenes del fondo observado; puede abstenerse si faltan datos. Consulte [los pasos y límites de la webcam](docs/USO.md#webcam-seguimiento-de-sentadillas-en-directo).

## Mapa del código

| Dónde | Qué hay |
| --- | --- |
| `iniciar.py` | Instala lo que falte y arranca con un solo comando |
| `app.py`, `server.py` | Servidor local: `app.py` lo arranca y `server.py` define la API y sirve la interfaz |
| `twin.py` | El gemelo: historial en JSON, modelo carga-velocidad, recomendación por reglas y validación |
| `video_analysis.py`, `bar_tracking.py`, `calibration.py` | Lectura de vídeo, seguimiento de la barra y comparación con un dispositivo de referencia |
| `depth_service.py`, `evaluate_depth_video.py`, `lift_rules.py`, `live_pose.py`, `live_depth.py` | Lecturas experimentales de profundidad y postura, en vídeo y con la webcam |
| `frontend/` | Interfaz React: `App.jsx` reúne las pantallas; el resto son piezas de cada una, con sus pruebas al lado (`*.test.jsx`) |
| `tests/` | Pruebas de Python |
| `demo_sii.py`, `hitos/sii/` | Demostración guiada y materiales de la asignatura (casos de uso, diagramas, guion de evaluación) |
| `depth_*.py`, `*_side.py`, `extract_depth_pose.py`, `person_select.py`, `rehab26_dataset.py`, `judge_commands.py` | Piezas auxiliares de las lecturas de profundidad y postura al analizar un vídeo (red, normalización de la postura, calidad del seguimiento, voz) |
| `entrenamiento/` | Guiones para entrenar, auditar y comparar los modelos de profundidad; no hacen falta para usar la aplicación ([qué es cada uno](entrenamiento/README.md)) |
| `output/` | Informes y guiones archivados de cada experimento, tal como se ejecutaron ([índice](output/README.md)) |
| `legacy/` | Prototipo anterior en Streamlit con su modelo, sus cuadernos y sus dependencias, conservado como referencia ([detalle](legacy/README.md)) |
| `requirements*.txt` | Dependencias: `requirements.txt` (aplicación), `requirements-probadas.txt` (versiones exactas probadas), y las opcionales `-dev`, `-training`, `-pose`, `-webcam` y `-voice` |

## Documentación

| Guía | Contenido |
| --- | --- |
| [Uso y desarrollo](docs/USO.md) | Instalación, flujo de trabajo, vídeo, calibración, historial, privacidad y pruebas |
| [Modelos de profundidad](docs/MODELO.md) | Modelos activos, candidata v6, resultados completos, límites y reproducción |
| [Datos y revisión](docs/DATOS.md) | Fuentes, condiciones, ubicación, duplicados, anotaciones y banco local |
| [Interacción y asignatura](docs/INTERACCION.md) | Arquitectura, accesibilidad, visión, voz, interfaz y materiales SII |
| [Diagramas y mockups](docs/diseno/README.md) | Versión inicial y final del diseño, con capturas de la aplicación y la justificación de los cambios |
| [Índice de la entrega](docs/INDICE_ENTREGA.md) | Qué pide la asignatura, dónde está cada cosa y en qué estado |

Los [wireframes, diagramas y entregables](hitos/sii/index.html) se mantienen en `hitos/sii/`, con su [índice técnico](hitos/sii/README.md). La lista de vídeos públicos revisados para los experimentos está en [esta página](output/busqueda-videos-20261023/banco-videos.html).

## Estado del clasificador

El clasificador de profundidad que usa la aplicación es experimental (versión 4). En la interfaz se puede elegir además **«Punto más bajo · experimental»**, que decide solo con la postura en el punto más bajo; el resto del clip sirve para localizar ese instante y comprobar la calidad. Hay otras dos variantes de investigación, la «mixta» y la v6, explicadas en [Modelos](docs/MODELO.md); sus pesos no van en la entrega. Las cifras de desarrollo no equivalen a la precisión de un juez ni garantizan el resultado de un vídeo nuevo.

Press banca y peso muerto tienen lecturas experimentales frente a la referencia IPF: pausa en el pecho, bajadas de la barra y bloqueo mantenido en la trayectoria revisada, y cadera que se eleva o bloqueo de rodilla y cadera en la postura. Con el entorno de voz opcional también busca en el audio las órdenes del juez y las compara con el inicio del movimiento. Son reglas geométricas sin validar, descritas en [Modelos](docs/MODELO.md).

Los vídeos y los datos del atleta están en `data/`, fuera de Git; solo se versionan los tres clasificadores de `data/models/`. Los resultados originales, manifiestos y scripts de los experimentos se conservan en `output/`.

## Comprobaciones

Un solo comando instala las dependencias de desarrollo y ejecuta todas las comprobaciones, una detrás de otra:

```bash
python iniciar.py --pruebas
```

Equivale a estos comandos con el entorno activado, que sirven igual en PowerShell y en Linux o macOS:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
npm test
npm run lint
npm run build
python demo_sii.py --check
```

Resultado esperado: todas las pruebas de `pytest` y de `npm test` aprobadas, `All checks passed!` en Ruff, ninguna salida de error en el lint, la compilación terminada, `Comprobaciones aprobadas: 27` en la demostración y, al final, `Todas las comprobaciones han pasado`. Una de las pruebas Python revisa el prototipo histórico de `legacy/` y necesita el paquete opcional `ultralytics`; si no está instalado, esa prueba se omite y `pytest` lo indica como `1 skipped`.

Para preparar la entrega, `python empaquetar_entrega.py` compila la interfaz, crea un ZIP en `data/entrega/` sin datos personales, vídeos ni conjuntos descargados, lo extrae en una carpeta limpia y ejecuta allí las pruebas y la demostración.

Últimas baterías verificadas: **360 pruebas Python y 130 de interfaz aprobadas** (una prueba Python menos, omitida, si no está instalado el paquete opcional `ultralytics`). Las pruebas de software comprueban funcionamiento; no acreditan precisión deportiva. Para el clasificador de profundidad se usa como referencia de desarrollo la revisión manual de 11 repeticiones hecha por un revisor externo; no es una validación. Los resultados y límites están en [Modelos](docs/MODELO.md).
