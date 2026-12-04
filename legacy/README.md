# Prototipo anterior (referencia)

Esta carpeta conserva la primera versión del proyecto, una aplicación Streamlit que juzgaba la sentadilla con la webcam. **No forma parte de la aplicación actual** y no hace falta para ejecutarla; se mantiene para documentar de dónde viene el trabajo y qué se descartó.

| Archivo | Qué es |
| --- | --- |
| `README_original.md` | README del prototipo, en inglés y resumido: se le quitaron los pasos de instalación, que ya no servían |
| `app_original.py` | Aplicación original con YOLOv8 Pose y el modelo LSTM |
| `app_streamlit.py`, `workflow.py`, `video_picker.py`, `legacy_tools.py` | Versión intermedia del gemelo en Streamlit, anterior a la interfaz React |
| `pose_classifier.py`, `modelo_squat_biomecanico.h5`, `modelo_squat_biomecanico.contract.json` | Clasificador LSTM original y su contrato; la aplicación actual no lo usa |
| `2_Entrenamiento_IA.ipynb`, `Powerlifting Squat Validator.ipynb` | Cuadernos de entrenamiento del prototipo |
| `requirements-legacy.txt` | Dependencias del prototipo |

Para abrirlo, desde la raíz: `python -m pip install -r legacy/requirements-legacy.txt` y `streamlit run legacy/app_streamlit.py`.
