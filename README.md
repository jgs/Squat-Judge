# Gemelo digital del sistema atleta–barra en sentadilla

Aplicación local en castellano para registrar entrenamiento, revisar vídeos, medir velocidad con calibración y explorar recomendaciones de carga. Interfaz React y API FastAPI. La revisión y decisión final corresponden a la persona.

El registro, el modelo carga–velocidad y la medición de la barra admiten **sentadilla, press banca y peso muerto**, cada uno con sus variantes y su propio modelo. En peso muerto la barra sube primero y la velocidad se mide del inicio al bloqueo. La evaluación de profundidad y la webcam son específicas de sentadilla.

## Qué puedes hacer con ella

- **Apuntar tus entrenamientos** de sentadilla, press banca y peso muerto: peso, repeticiones, descanso y cómo te ha ido cada serie.
- **Medir la velocidad de la barra** con un vídeo grabado de lado con el móvil. Tú marcas un punto de la barra, la aplicación propone el recorrido y tú lo revisas.
- **Recibir una propuesta para la siguiente serie** (mantener, subir o bajar el peso) con sus motivos a la vista. La decisión es siempre tuya y queda apuntada.
- **Revisar la profundidad de una sentadilla** o la postura en press banca y peso muerto con una lectura experimental, que puede fallar y nunca da un levantamiento por válido.
- **Hablarle o escribirle**: «prepara una serie de 100 kilos y 5 repeticiones».

Todo se queda en tu ordenador: no hay cuentas y los vídeos no se suben a ningún sitio. Si solo quieres mirar, la aplicación trae un cuaderno de ejemplo con datos inventados (botón «Probar con datos de ejemplo» en la primera pantalla).

## Inicio rápido

Solo hacen falta **Python 3.11 o superior**, **Node.js 22.12 o superior** (con npm) y un navegador actual. Comprobado en Windows con Python 3.11 y Node.js 24, y en Linux con Python 3.13 y Node.js 22. La primera instalación descarga dependencias de PyPI y npm; después todo funciona en el propio equipo, sin cuentas ni servicios externos.

Los comandos se ejecutan en una terminal abierta en la carpeta del proyecto (la que contiene este archivo).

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

Después abra [http://127.0.0.1:8000](http://127.0.0.1:8000) en el navegador y deje la terminal abierta. Para detener la aplicación, pulse `Ctrl+C` en esa terminal. En los arranques siguientes basta con activar el entorno y ejecutar `python app.py`.

### Qué se ve cuando funciona

- La terminal muestra `Abra http://127.0.0.1:8000 en el navegador` y, a continuación, `Uvicorn running on http://127.0.0.1:8000`.
- El navegador muestra la aplicación **Atleta / Barra**, con el menú a la izquierda (Resumen, Evaluar sentadilla, Sesión actual, Análisis de series, Gemelo digital, Simulación de escenarios e Historial y validación) y la pantalla **Resumen** abierta.
- La primera vez, **Resumen** muestra una tarjeta de **Primeros pasos** y, más abajo, **Qué significa cada término** (sesión, serie, RPE, RIR…).
- Para probarla sin datos propios, pulse **«Probar con datos de ejemplo»** en esa tarjeta o marque **«Modo demostración · datos sintéticos»** bajo el menú: aparece un aviso amarillo de demostración y tres sesiones sintéticas (press banca, peso muerto y sentadilla) con seis series cada una. En **Gemelo digital** se ve el modelo carga-velocidad calibrado y en **Sesión actual** la recomendación para la siguiente serie.

### Demostración guiada

Con la instalación anterior hecha, este comando prepara un espacio aislado con datos sintéticos y un vídeo generado, sin tocar el historial real:

```bash
python demo_sii.py
```

Imprime la ruta del vídeo `movimiento-sintetico.mp4` y arranca en [http://127.0.0.1:8001](http://127.0.0.1:8001) (otro puerto: `python demo_sii.py --port 8003`). El recorrido completo, paso a paso, está en [el guion de la demostración](hitos/sii/05-demostracion.md).

### Qué es opcional

Nada de esto es necesario para arrancar, usar el registro, el modelo carga-velocidad, la medición de la barra o la demostración. Si falta, la pantalla correspondiente lo indica con un mensaje y el resto sigue funcionando.

| Función | Qué necesita | Dónde se explica |
| --- | --- | --- |
| Evaluación de profundidad de sentadilla y postura de press banca y peso muerto («Evaluar sentadilla») | Dos entornos aparte con Python 3.12: `.venv-training` (TensorFlow) y `.venv-pose` (MediaPipe). Los clasificadores ya están en `data/models/`; no se descarga ningún modelo al usarlos | Pasos justo debajo de esta tabla y [Modelos · Entornos opcionales](docs/MODELO.md#entornos-opcionales) |
| Webcam en directo y detector de personas | `ultralytics` y PyTorch en el entorno principal (`requirements-webcam.txt`). El archivo `yolov8n-pose.pt` ya está en el repositorio | [Uso · Webcam](docs/USO.md#webcam-seguimiento-de-sentadillas-en-directo) |
| Órdenes del juez en el audio | Entorno `.venv-voice` con `requirements-voice.txt` y una descarga única del modelo de voz (unos 500 MB) | [Uso · Instalación](docs/USO.md#instalación-y-ejecución) |
| Pruebas automáticas | `requirements-dev.txt` | [Comprobaciones](#comprobaciones) |

**Entornos para la evaluación de profundidad y de postura (opcional).** TensorFlow y MediaPipe van en dos entornos separados, con Python 3.12, porque sus dependencias son incompatibles entre sí. Ocupan en torno a 3 GB. Comprobado en Linux con Python 3.12: con estos pasos, «Evaluar sentadilla» procesa un vídeo de principio a fin.

Windows (PowerShell):

```powershell
py -3.12 -m venv .venv-training
.\.venv-training\Scripts\python.exe -m pip install -r requirements-training.txt
py -3.12 -m venv .venv-pose
.\.venv-pose\Scripts\python.exe -m pip install -r requirements-pose.txt
$env:SQUAT_POSE_PYTHON = "$PWD\.venv-pose\Scripts\python.exe"
python app.py
```

Linux o macOS:

```bash
python3.12 -m venv .venv-training
.venv-training/bin/python -m pip install -r requirements-training.txt
python3.12 -m venv .venv-pose
.venv-pose/bin/python -m pip install -r requirements-pose.txt
export SQUAT_POSE_PYTHON="$PWD/.venv-pose/bin/python"
python app.py
```

La aplicación encuentra sola `.venv-training`; la variable `SQUAT_POSE_PYTHON` le indica dónde está MediaPipe y hay que definirla en la terminal desde la que se arranca. La lectura de profundidad es experimental y **no es fiable en sentadillas reales con barra**; los resultados y sus límites están en [Modelos](docs/MODELO.md).

### Problemas típicos

| Síntoma | Solución |
| --- | --- |
| PowerShell no permite ejecutar `Activate.ps1` («la ejecución de scripts está deshabilitada») | Ejecute antes `Set-ExecutionPolicy -Scope Process RemoteSigned` (solo afecta a esa ventana), o no active el entorno y use `.\.venv\Scripts\python.exe` en lugar de `python` |
| `python` no se reconoce o abre la tienda de Microsoft | Use `py` en Windows o `python3` en Linux y macOS para crear el entorno; una vez activado, `python` ya funciona |
| «La interfaz todavía no está compilada» | Ejecute `npm ci` y `npm run build`, y vuelva a arrancar |
| «El puerto 8000 ya está en uso» | La aplicación sigue abierta en otra terminal: ciérrela con `Ctrl+C`, o arranque en otro puerto con `python app.py --port 8010` y abra esa dirección |
| `npm ci` o `npm run build` fallan con errores de sintaxis o de versión | Compruebe `node --version`: hace falta Node.js 22.12 o superior |
| La página carga pero muestra «No se pudo conectar con el servidor local» | La terminal de `python app.py` se ha cerrado; vuelva a ejecutarlo y pulse «Actualizar datos» |
| La página aparece en blanco o desactualizada tras cambiar el código | Repita `npm run build`, reinicie `python app.py` y recargue el navegador |
| «Esta aplicación solo admite acceso local desde este equipo» | Abra exactamente `http://127.0.0.1:8000` o `http://localhost:8000` en el mismo equipo donde corre el servidor |
| En «Evaluar sentadilla» aparece «El entorno de clasificación no pudo procesar el vídeo» o «No evaluable» por falta de entorno | Faltan los entornos opcionales de TensorFlow y MediaPipe, o no se ha definido `SQUAT_POSE_PYTHON` en esa terminal (apartado anterior). No afecta al resto de la aplicación |
| `python demo_sii.py --check` o `pytest` piden `httpx` | Instale las dependencias de desarrollo: `python -m pip install -r requirements-dev.txt` |

Los datos se guardan en la carpeta `data/` del proyecto (`real.json` y `demo.json`), que Git no sigue salvo los modelos. Para empezar de cero, cierre la aplicación y borre esos dos archivos.

## Escenario de demostración

`python demo_sii.py` abre un espacio aislado con datos sintéticos y un vídeo generado, sin tocar el historial real. El recorrido, descrito paso a paso en [el guion de la demostración](hitos/sii/05-demostracion.md), es: activar el modo demostración, preparar una serie conversando con el asistente por texto o voz, cargar el vídeo, seguir la barra con el asistente de seguimiento y revisar sus propuestas, delimitar la repetición, contrastar el ritmo medido con la percepción propia, medir la velocidad con una referencia confirmada, guardar la serie, registrar la decisión sobre la siguiente y comprobar en el historial cómo se enlaza con su resultado. Incluye fallos provocados a propósito (un fotograma que no existe, una zona sin textura) para enseñar cómo avisa el sistema.

## Arranque y alcance

Los pasos de instalación están en [Inicio rápido](#inicio-rápido). El servidor debe mantenerse en localhost; la aplicación no está preparada para exposición pública o varios usuarios.

En **Evaluar sentadilla → Webcam en directo** se pueden visualizar articulaciones con **YOLOv8n Pose**, fases y un contador geométrico de repeticiones. La valoración del fondo mantiene Holistic por compatibilidad con el clasificador. Al completar cada repetición aparece una estimación experimental de profundidad basada en cinco imágenes del fondo observado; puede abstenerse si faltan datos. Consulte [los pasos y límites de la webcam](docs/USO.md#webcam-seguimiento-de-sentadillas-en-directo).

## Documentación

| Guía | Contenido |
| --- | --- |
| [Uso y desarrollo](docs/USO.md) | Instalación, flujo de trabajo, vídeo, calibración, historial, privacidad y pruebas |
| [Modelos de profundidad](docs/MODELO.md) | Modelos activos, candidata v6, resultados completos, límites y reproducción |
| [Datos y revisión](docs/DATOS.md) | Fuentes, condiciones, ubicación, duplicados, anotaciones y banco local |
| [Interacción y asignatura](docs/INTERACCION.md) | Arquitectura, accesibilidad, visión, voz, interfaz y materiales SII |

Los [wireframes, diagramas y entregables](hitos/sii/index.html) se mantienen en `hitos/sii/`, con su [índice técnico](hitos/sii/README.md). El banco de vídeos está en [revisión local](output/busqueda-videos-20261023/banco-videos.html).

## Estado del clasificador

V4 sigue como modelo principal experimental. En la interfaz se puede seleccionar **«Punto más bajo · experimental»**, un clasificador estático independiente que decide con la postura del fondo observado; el resto del clip localiza ese instante y comprueba la calidad. La comparación opcional de recorrido utiliza la mixta anterior; v6 está disponible mediante CLI. Las cifras de desarrollo no son precisión IPF ni garantizan el resultado de un vídeo nuevo.

Press banca y peso muerto tienen lecturas experimentales frente a la referencia IPF: pausa en el pecho, bajadas de la barra y bloqueo mantenido en la trayectoria revisada, y cadera que se eleva o bloqueo de rodilla y cadera en la postura. Con el entorno de voz opcional también busca en el audio las órdenes del juez y las compara con el inicio del movimiento. Son reglas geométricas sin validar, descritas en [Modelos](docs/MODELO.md).

Las secuencias, vídeos, pesos y datos del atleta están en `data/`, excluidos de Git. Los resultados originales, manifiestos y scripts reproducibles se conservan en `output/`. Las fotografías de DepthCaptcha se mantienen como referencia estática, con los casos dudosos separados.

## Comprobaciones

Con el entorno activado, los mismos comandos sirven en PowerShell y en Linux o macOS:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
npm test
npm run lint
npm run build
python demo_sii.py --check
```

Resultado esperado: todas las pruebas de `pytest` y de `npm test` aprobadas, `All checks passed!` en Ruff, ninguna salida de error en el lint, la compilación terminada y `Comprobaciones aprobadas: 27` en la demostración. Una de las pruebas Python (`test_old_judge_stops_before_loading_incompatible_lstm`) revisa el prototipo histórico de `legacy/` y necesita además `ultralytics` (`requirements-webcam.txt`); sin ese paquete opcional falla solo esa prueba.

Para preparar la entrega, `python empaquetar_entrega.py` compila la interfaz, crea un ZIP en `data/entrega/` sin datos personales, vídeos ni conjuntos descargados, lo extrae en una carpeta limpia y ejecuta allí las pruebas y la demostración.

Últimas baterías verificadas: **322 pruebas Python y 115 de interfaz aprobadas** (321 Python si no está instalado el paquete opcional `ultralytics`). Las pruebas de software comprueban funcionamiento; no acreditan precisión deportiva. La revisión de Pedro se utiliza como referencia de desarrollo de 11 casos; el control de seguimiento descarta colapsos sostenidos de los puntos antes de inferir. Consultar las guías para resultados y límites de validación.
