"""Banco local del selector para comprobar clic, escala y teclado en navegador."""
import sys
from pathlib import Path

import numpy as np
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'legacy'))
from video_picker import pick_pixel  # noqa: E402

st.set_page_config(page_title='Prueba del selector de barra', layout='wide')
st.title('Prueba del selector · imagen sintética')
frame = np.zeros((360, 640, 3), dtype=np.uint8)
frame[145:155, 315:325] = 255
if 'position' not in st.session_state:
    st.session_state.position = (320, 180)
x, y = st.session_state.position
point = pick_pixel(frame, x, y, 'Prueba sintética', key='fixture_picker')
if point and point != st.session_state.position:
    st.session_state.position = point
    st.rerun()
x, y = st.session_state.position
st.write(f'Coordenadas recibidas en Python: X {x}, Y {y}')
