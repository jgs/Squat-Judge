# Entrenamiento y evaluación de los modelos de profundidad

Nada de esta carpeta hace falta para usar la aplicación. Son los guiones con los que se entrenaron, auditaron y compararon los clasificadores de profundidad descritos en [docs/MODELO.md](../docs/MODELO.md) y los datos de [docs/DATOS.md](../docs/DATOS.md).

Se ejecutan desde la raíz del proyecto con el entorno `.venv-training` (lo crea `python iniciar.py --profundidad`), por ejemplo `python entrenamiento/train_depth.py --help`. Reutilizan módulos de la aplicación que siguen en la raíz (`depth_network.py`, `depth_training.py`, `normalized_side.py`…); `_raiz.py` se encarga de que los encuentren.

| Guion | Para qué sirve |
| --- | --- |
| `train_depth.py` | Reentrena el clasificador principal; la selección usa solo validación |
| `verify_depth_model.py` | Recarga los pesos exportados y reproduce las puntuaciones de prueba |
| `audit_depth_shortcuts.py` | Busca atajos en el conjunto de datos; no modifica el modelo |
| `train_squat35.py`, `squat35_dataset.py`, `depth_augmentation.py` | Experimento con las coordenadas públicas de Zenodo y personas separadas |
| `train_rehab26.py`, `train_rehab26_geometry.py`, `rehab26_geometry.py` | Detector académico de sentadilla superficial y su referencia geométrica |
| `rehab26_fetch.py`, `rehab26_extract_local.py` | Descarga parcial verificable de REHAB y extracción local de poses |
| `benchmark_rehab26.py`, `rehab26_local_benchmark.py` | Comparación con referencias y transferencia a vídeo |
| `manual_depth_review.py` | Audita observaciones humanas exportadas, sin aprobar etiquetas |

Los guiones archivados en `output/` se escribieron cuando estos archivos estaban en la raíz. Para repetir alguno, añada esta carpeta a la ruta: `PYTHONPATH=entrenamiento` (en PowerShell, `$env:PYTHONPATH="entrenamiento"`).
