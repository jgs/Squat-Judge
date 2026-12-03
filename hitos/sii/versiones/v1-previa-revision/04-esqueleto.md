# S09 · Esqueleto mínimo ejecutable

## Entregable independiente

```text
hitos/sii/esqueleto/
  app.py        API FastAPI: estado y recepción de una entrada de texto
  index.html    Interfaz con estado de conexión, formulario y respuesta
```

Desde la raíz del proyecto:

```powershell
python -m pip install -r requirements.txt
python hitos/sii/esqueleto/app.py
```

Abra `http://127.0.0.1:8002`. Escriba «Abre el análisis» y pulse Enviar al servidor local. Debe aparecer la entrada recibida y el aviso de que el prototipo no interpreta comandos ni analiza vídeo. Detenga el servidor con Ctrl+C. No necesita Node, modelos, claves, micrófono o cámara.

## Qué demuestra

1. Python puede arrancar el servidor y servir la interfaz.
2. El navegador consulta `/api/status` y muestra conexión correcta.
3. El formulario llama a `/api/interaction` y representa la respuesta.
4. Un fallo de conexión permite reintentar sin recargar y una entrada vacía se valida.

Los módulos de visión, voz y fusión se declaran pendientes en `/api/status`. Esta salida no se presenta como una inferencia. No se almacenan entradas ni se envían a terceros. El servidor se liga solo a `127.0.0.1`.

## Relación con la aplicación completa

| Responsabilidad | Esqueleto | Aplicación actual |
|---|---|---|
| Entrada/salida | Formulario y respuesta | Formularios React, vídeo, comandos y texto/voz local opcional |
| API | Dos endpoints mínimos | `server.py` con validación, revisión y propiedad de vídeos |
| Visión | Pendiente | `video_analysis.py`, `bar_tracking.py`, análisis y profundidad opcional |
| Fusión | Pendiente | `frontend/tempo.js` y `TempoReview.jsx` |
| Persistencia | Ausente | `twin.Store`, historiales JSON separados por modo |
| Bucle de decisión | Pendiente | Recomendación, decisión humana y siguiente serie vinculada |

El esqueleto se ha creado ahora como ejemplo mínimo reproducible del hito. No es una copia histórica del estado de la aplicación en S09. La aplicación principal se conserva completa y mantiene su arranque mediante `python app.py`.

## Evidencia de conexión

Comprobación en navegador del 22/10/2026: interfaz conectada y respuesta visible tras enviar una instrucción de prueba.

![Conexión y respuesta del esqueleto](evidencias/s09-conexion.png)
