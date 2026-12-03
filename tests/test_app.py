import pytest
from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_old_judge_stops_before_loading_incompatible_lstm():
    # El prototipo histórico importa el detector de la webcam, que es un paquete opcional.
    pytest.importorskip('ultralytics', reason='Prueba del prototipo histórico: necesita requirements-webcam.txt')
    path = Path(__file__).resolve().parents[1] / 'legacy' / 'app_original.py'
    app = AppTest.from_file(str(path)).run(timeout=30)
    assert not app.exception
    assert any('Clasificador no evaluable' in error.value for error in app.error)
    assert not app.button


def test_all_empty_sections_render(tmp_path, monkeypatch):
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'legacy' / 'app_streamlit.py')).run(timeout=20)
    assert not app.exception
    for section in ['Sesión actual', 'Análisis de series', 'Gemelo digital', 'Simulación de escenarios', 'Historial y validación']:
        app.sidebar.radio[0].set_value(section).run()
        assert not app.exception


def element(elements, label):
    return next(item for item in elements if item.label == label)


def test_ui_complete_real_flow(tmp_path, monkeypatch):
    import json
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'legacy' / 'app_streamlit.py')).run(timeout=20)
    app.sidebar.radio[0].set_value('Sesión actual').run()
    element(app.button, 'Crear sesión').click().run()
    assert not app.exception
    for load in (60, 70, 80, 60, 70, 80):
        element(app.text_input, 'Carga aplicada (kg)').set_value(f'{load},0')
        element(app.selectbox, 'Procedencia de velocidad').set_value('Dispositivo independiente')
        element(app.text_input, 'Dispositivo y protocolo de medición (para trazabilidad)').set_value('Referencia independiente de prueba')
        element(app.text_input, 'Velocidades concéntricas por repetición (m/s)').set_value(';'.join(str(1-load*.006-d).replace('.', ',') for d in (0, .02, .04)))
        element(app.button, 'Guardar serie').click().run()
        assert not app.exception
        assert not app.error
    element(app.radio, 'Decisión del atleta o entrenador').set_value('Modificar')
    element(app.text_input, 'Carga decidida (kg)').set_value('70,0')
    element(app.text_input, 'Descanso decidido (segundos)').set_value('180')
    element(app.button, 'Registrar decisión').click().run()
    assert not app.exception
    assert element(app.text_input, 'Carga aplicada (kg)').value == '70,0'
    assert element(app.text_input, 'Descanso realmente aplicado antes de esta serie (segundos)').value == '180'
    element(app.text_input, 'Carga aplicada (kg)').set_value('70,0')
    element(app.selectbox, 'Procedencia de velocidad').set_value('Dispositivo independiente')
    element(app.text_input, 'Velocidades concéntricas por repetición (m/s)').set_value('0,60;0,56;0,52')
    element(app.button, 'Guardar serie').click().run()
    assert not app.error
    data = json.loads((tmp_path / 'real.json').read_text(encoding='utf-8'))
    assert len(data['sets']) == 7
    assert data['decisions'][0]['observed'] == .56
    assert data['decisions'][0]['outcome_id'] == data['sets'][-1]['id']
    for section in ['Resumen', 'Análisis de series', 'Gemelo digital', 'Simulación de escenarios', 'Historial y validación']:
        app.sidebar.radio[0].set_value(section).run()
        assert not app.exception


def test_demo_is_separate(tmp_path, monkeypatch):
    import json
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'legacy' / 'app_streamlit.py')).run(timeout=20)
    app.sidebar.toggle[0].set_value(True).run()
    assert not app.exception
    assert (tmp_path / 'demo.json').exists()
    assert not (tmp_path / 'real.json').exists()
    data = json.loads((tmp_path / 'demo.json').read_text(encoding='utf-8'))
    assert all(r['source'] == 'synthetic' for r in data['sets'])
    for section in ['Gemelo digital', 'Simulación de escenarios', 'Historial y validación']:
        app.sidebar.radio[0].set_value(section).run()
        assert not app.exception


def test_reference_panel_saves_real_comparison(tmp_path, monkeypatch):
    from test_calibration import video_data
    from twin import Store
    from calibration import measurement_report
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    data, record = video_data()
    store = Store(tmp_path / 'real.json', 'real')
    store.write(data)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'legacy' / 'app_streamlit.py')).run(timeout=20)
    app.sidebar.radio[0].set_value('Historial y validación').run()
    assert not app.exception
    element(app.text_input, 'Dispositivo de referencia independiente').set_value('Transductor de prueba')
    element(app.text_area, 'Protocolo de referencia: calibración, fase y sincronización').set_value('Mismas repeticiones; dispositivo calibrado')
    element(app.text_input, 'Velocidades de referencia por repetición (m/s)').set_value('0,45;0,30')
    element(app.checkbox, 'He emparejado las mismas repeticiones y fases, en el mismo orden').check()
    element(app.checkbox, 'La referencia procede de un dispositivo independiente; no de este vídeo ni del modelo').check()
    element(app.button, 'Guardar comparación de medición').click().run()
    assert not app.exception
    assert not app.error
    assert measurement_report(store.read())['n'] == 2


def test_analysis_round_trip_preserves_form_and_saves_reviewed_result(tmp_path, monkeypatch):
    import json
    from test_workflow import work_data
    from workflow import prepare_analysis

    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'legacy' / 'app_streamlit.py')).run(timeout=20)
    app.sidebar.radio[0].set_value('Sesión actual').run()
    element(app.button, 'Crear sesión').click().run()
    element(app.text_input, 'Carga aplicada (kg)').set_value('72,5')
    element(app.text_input, 'Descanso realmente aplicado antes de esta serie (segundos)').set_value('240')
    element(app.checkbox, 'Registrar esfuerzo declarado').check()
    element(app.text_input, 'RPE declarado').set_value('8,5')
    element(app.text_input, 'Incidencia técnica relevante (vacío si no existe)').set_value('Revisar posición')
    element(app.button, 'Analizar el vídeo de esta serie').click().run()
    # AppTest conserva nodos de widgets retirados por st.rerun; refrescar el
    # árbol sin reenviar sus valores reproduce el nuevo render del navegador.
    app._run()
    assert not app.exception
    assert app.sidebar.radio[0].value == 'Análisis de series'
    element(app.button, 'Volver al registro de la serie').click().run()
    assert element(app.text_input, 'Carga aplicada (kg)').value == '72,5'
    assert element(app.text_input, 'RPE declarado').value == '8,5'
    assert element(app.checkbox, 'Registrar esfuerzo declarado').value
    assert element(app.text_input, 'Incidencia técnica relevante (vacío si no existe)').value == 'Revisar posición'
    element(app.button, 'Analizar el vídeo de esta serie').click().run()
    app._run()
    sid = json.loads((tmp_path / 'real.json').read_text(encoding='utf-8'))['sessions'][0]['id']
    work = work_data()
    app.session_state['test_video_work'] = work
    # Streamlit reciente envuelve session_state en AppTest; el estado filtrado
    # sigue disponible en el objeto interno.
    state = getattr(app, '_session_state', app.session_state).filtered_state
    prepare_analysis(state, 'real', sid, 'test_video_work', work, 'a'*64)
    for key, value in state.items():
        app.session_state[key] = value
    app.run()
    assert not app.exception
    assert app.sidebar.radio[0].value == 'Sesión actual'
    assert element(app.text_input, 'Repeticiones').value == '2'
    assert element(app.selectbox, 'Procedencia de velocidad').value == 'Análisis de vídeo revisado'
    element(app.button, 'Guardar serie').click().run()
    assert not app.exception
    assert not app.error
    saved = json.loads((tmp_path / 'real.json').read_text(encoding='utf-8'))['sets'][0]
    assert saved['load'] == 72.5
    assert saved['rest'] == 240
    assert saved['rpe'] == 8.5
    assert saved['velocities'] == [.5, .25]
    assert saved['incident'] == 'Revisar posición'
    assert app.session_state['test_video_work']['used_for_set'] == saved['id']
    assert element(app.selectbox, 'Procedencia de velocidad').value == 'Sin medición'
    assert element(app.text_input, 'Incidencia técnica relevante (vacío si no existe)').value == ''
    assert not element(app.checkbox, 'Registrar esfuerzo declarado').value


def test_analysis_uses_transferred_video_and_reuses_frame_after_correction(tmp_path, monkeypatch, video_bytes):
    import json
    import video_picker

    # AppTest no monta componentes v2; el selector por clic se verifica en navegador.
    monkeypatch.setattr(video_picker, 'pick_pixel', lambda *args, **kwargs: None)
    monkeypatch.setenv('GEMELO_DATA_DIR', str(tmp_path))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'legacy' / 'app_streamlit.py')).run(timeout=20)
    app.sidebar.radio[0].set_value('Sesión actual').run()
    element(app.button, 'Crear sesión').click().run()
    sid = json.loads((tmp_path / 'real.json').read_text(encoding='utf-8'))['sessions'][0]['id']
    app.session_state[f'video_draft_real_{sid}'] = dict(content=video_bytes, name='Serie transferida.mp4')
    app.session_state['next_navigation'] = 'Análisis de series'
    app._run()
    assert not app.exception
    active = app.session_state['active_video']
    reader = active['reader']
    try:
        assert active['content'] == video_bytes
        assert active['name'] == 'Serie transferida.mp4'
        assert reader.decoded_frames == 11  # diez fotogramas indexados y uno revisado
        element(app.text_input, 'Centro de la barra X (píxeles)').set_value('20')
        element(app.button, 'Guardar o corregir punto').click().run()
        assert not app.exception
        assert app.session_state['active_video']['reader'] is reader
        assert reader.decoded_frames == 11
        element(app.button, 'Volver al registro de la serie').click().run()
        element(app.button, 'Analizar el vídeo de esta serie').click().run()
        app._run()
        assert not app.exception
        assert app.session_state['active_video']['reader'] is reader
        assert reader.decoded_frames == 11
        element(app.button, 'Cambiar vídeo y liberar la caché').click().run()
        assert reader.capture is None
        assert not reader.path.exists()
        assert 'active_video' not in app.session_state
    finally:
        reader.close()
