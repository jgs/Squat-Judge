"""Herramientas reutilizadas de la aplicación original, independientes del gemelo."""
from pathlib import Path

import cv2
import numpy as np
import streamlit as st


def render(weight):
    with st.expander('Herramientas complementarias de la aplicación original'):
        st.caption('La detección de postura es experimental. Sus puntos no representan la trayectoria de la barra y no calibran el gemelo.')
        photo = st.file_uploader('Fotografía para visualizar puntos de postura (opcional)', type=['jpg', 'png'])
        if photo and st.button('Detectar postura localmente'):
            try:
                from ultralytics import YOLO
                model_path = Path(__file__).resolve().parents[1] / 'yolov8n-pose.pt'
                if not model_path.exists():
                    raise ValueError('Falta yolov8n-pose.pt. No se descargará automáticamente.')
                image = cv2.imdecode(np.frombuffer(photo.getvalue(), np.uint8), cv2.IMREAD_COLOR)
                if image is None:
                    raise ValueError('Imagen ilegible.')
                result = YOLO(str(model_path)).predict(image, verbose=False)[0]
                st.image(result.plot(labels=False, conf=False), channels='BGR', caption='Puntos de postura estimados; revise oclusiones y perspectiva.', width='stretch')
                if result.keypoints is None or not len(result.keypoints.data):
                    st.warning('No se ha detectado una persona con puntos de postura.')
            except (ImportError, ValueError, RuntimeError) as error:
                st.error(f'Detección opcional no disponible: {error}')
        st.subheader('Referencia competitiva (opcional)')
        st.caption('El enlace abre un servicio externo solo si decide visitarlo. La estimación de 1RM no interviene en recomendaciones.')
        load = st.slider('Carga para referencia competitiva (kg)', 0, 300, 100, 5)
        reps = st.slider('Repeticiones para estimar 1RM', 1, 10, 1)
        estimate = load * (1+reps/30)
        st.write(f"1RM estimado por Epley: {estimate:.1f} kg".replace('.', ','))
        gender = st.selectbox('Categoría del ranking', ['Hombres', 'Mujeres'])
        country = st.selectbox('Ámbito del ranking', ['España', 'Francia', 'Estados Unidos', 'Todos'])
        codes = {'España': 'all-spain', 'Francia': 'all-france', 'Estados Unidos': 'all-usa', 'Todos': 'all'}
        url = f"https://www.openpowerlifting.org/rankings/{int(weight)}/{codes[country]}/{'men' if gender == 'Hombres' else 'women'}/by-squat"
        st.link_button('Consultar OpenPowerlifting', url)
