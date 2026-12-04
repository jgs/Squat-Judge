# Informes y guiones archivados de los experimentos

Esta carpeta no forma parte de la aplicación. Guarda, tal como se ejecutaron, los guiones y los informes de cada experimento con los modelos de profundidad, para que las cifras de [docs/MODELO.md](../docs/MODELO.md) y [docs/DATOS.md](../docs/DATOS.md) se puedan rastrear hasta su origen. No contiene vídeos ni fotogramas de personas.

| Carpeta | Qué recoge |
| --- | --- |
| `verificacion-2026-10-23/` | Verificación general del 23 de octubre (`INFORME.md`): el software pasa las comprobaciones; la fiabilidad del clasificador no queda validada |
| `ampliacion-datos-20261023/` | Ampliación del conjunto de datos y contraste de la candidata mixta |
| `busqueda-videos-20261023/` | Búsqueda y auditoría de vídeos públicos y sus anotaciones |
| `atletas-nuevos-20261023/` | Pruebas con atletas nuevos y comparación con la revisión de Pedro |
| `pruebas-atletas-20261023/` | Catálogo, descarga y auditoría de las pruebas con atletas |
| `depthcaptcha-20261023/` | Auditoría de las fotografías de DepthCaptcha |
| `isotropico-20261023/` | Experimento con normalización isotrópica de la postura |
| `reentrenamiento-robusto-20261023/` | Reentrenamiento con personas separadas y cambios de ritmo |
| `comparacion-pose-20261108/` | Comparación entre MediaPipe y YOLO Pose para la webcam (`README.md`) |
| `prueba-profundidad-20261108/` | Prueba con vídeos locales: el sistema no es fiable como juez de profundidad en vídeos variados (`README.md`) |
| `yolo-profundidad-20261108/` | Candidata de profundidad para YOLO; se decidió no sustituir el modelo activo (`README.md`) |
| `sii/` | Dossier de la asignatura generado por la demostración |

Los guiones de estas carpetas se escribieron cuando los de entrenamiento estaban en la raíz del proyecto. Hoy están en [`entrenamiento/`](../entrenamiento/README.md); para repetir un experimento, ejecútelo desde la raíz con `PYTHONPATH=entrenamiento`.
