# Gemelo digital del sistema atleta–barra en sentadilla

Aplicación local en castellano para registrar entrenamiento, revisar vídeos, medir velocidad con calibración y explorar recomendaciones de carga. Interfaz React y API FastAPI. La revisión y decisión final corresponden a la persona.

El registro, el modelo carga–velocidad y la medición de la barra admiten **sentadilla, press banca y peso muerto**, cada uno con sus variantes y su propio modelo. En peso muerto la barra sube primero y la velocidad se mide del inicio al bloqueo. La evaluación de profundidad y la webcam son específicas de sentadilla.

## Arranque

Desde la raíz del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npm ci
npm run build
python app.py
```

Abrir [la aplicación local](http://127.0.0.1:8000/). La evaluación experimental de profundidad requiere los entornos opcionales de la guía de modelos. El servidor debe mantenerse en localhost; la aplicación no está preparada para exposición pública o varios usuarios.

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

Las secuencias, vídeos, pesos y datos del atleta están en `data/`, excluidos de Git. Los resultados originales, manifiestos y scripts reproducibles se conservan en `output/`. Las fotografías de DepthCaptcha se mantienen como referencia estática, con los casos dudosos separados.

## Comprobaciones

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
npm test
npm run lint
npm run build
python demo_sii.py --check
```

Para preparar la entrega, `python empaquetar_entrega.py` compila la interfaz, crea un ZIP en `data/entrega/` sin datos personales, vídeos ni conjuntos descargados, lo extrae en una carpeta limpia y ejecuta allí las pruebas y la demostración.

Últimas baterías verificadas: **289 pruebas Python y 85 de interfaz aprobadas**. Las pruebas de software comprueban funcionamiento; no acreditan precisión deportiva. La revisión de Pedro se utiliza como referencia de desarrollo de 11 casos; el control de seguimiento descarta colapsos sostenidos de los puntos antes de inferir. Consultar las guías para resultados y límites de validación.
