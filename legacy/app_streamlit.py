"""Prototipo local del gemelo digital atleta–barra, en castellano."""
import hashlib
import json
import math
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))  # módulos del prototipo: workflow, video_picker, legacy_tools

import pandas as pd
import streamlit as st

from twin import (Store, VARIANTS, add_set, analyse, decide, demo, fatigue, fit,
                  identifier, now, predict, recommend, validate, validation)
from video_analysis import VideoFrames
from legacy_tools import render as render_legacy_tools
from calibration import add_comparison, calibration_status, measurement_report, video_measurement
from video_picker import pick_pixel
from workflow import apply_draft, prepare_analysis, prepare_decision

TODAY = datetime.now(ZoneInfo('Europe/Madrid')).date()
st.set_page_config(page_title='Gemelo digital de sentadilla', page_icon='🏋️', layout='wide')
st.html('<script>document.documentElement.lang="es-ES";</script>', unsafe_allow_javascript=True)
st.html('''<script>
document.documentElement.lang='es-ES';
const traducciones = {'Browse files':'Seleccionar archivo','Drag and drop file here':'Arrastre el archivo aquí',
 'Drag and drop files here':'Arrastre los archivos aquí','Limit 200MB per file':'Límite de 200 MB por archivo',
 'Press Enter to apply':'Pulse Intro para aplicar','Running...':'Procesando…','Stop':'Detener',
 'Deploy':'Publicar','Settings':'Configuración','Clear cache':'Vaciar caché','Rerun':'Volver a ejecutar',
 'Fullscreen':'Pantalla completa','Close':'Cerrar','Download':'Descargar','Remove file':'Eliminar archivo',
 'Upload':'Cargar archivo','Main menu':'Menú principal','Link to heading':'Enlace al título',
 'keyboard_double_arrow_right':'Abrir navegación','keyboard_double_arrow_left':'Cerrar navegación',
 'keyboard_arrow_right':'Abrir sección','keyboard_arrow_down':'Cerrar sección',
 'open':'Abrir selector','200MB per file':'200 MB por archivo','100MB per file':'100 MB por archivo',
 'No results found':'Sin resultados','Search':'Buscar','Show more':'Mostrar más',
 'Always rerun':'Actualizar siempre','File change.':'Archivo modificado.','Apply':'Aplicar',
 'Add files':'Añadir archivos','Choose File':'Seleccionar archivo','Cancel upload':'Cancelar carga'};
function traducirTexto(v){return traducciones[v]||v.replace(/^Help for /,'Ayuda de ').replace(/^Selected /,'Seleccionado: ').replace(/^Remove /,'Eliminar ').replace(/(\\d+)% Loaded/,'$1 % completado');}
function traducir(){
 const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
 let nodo;while(nodo=walker.nextNode()){
  const texto=nodo.textContent.trim();if(traducciones[texto]&&!texto.startsWith('keyboard_')&&texto!=='open') nodo.textContent=nodo.textContent.replace(texto,traducciones[texto]);
 }
 document.querySelectorAll('[aria-label],[title],[placeholder]').forEach(el=>{
  ['aria-label','title','placeholder'].forEach(attr=>{const v=el.getAttribute(attr);if(v&&traducirTexto(v)!==v)el.setAttribute(attr,traducirTexto(v));});
 });
 document.querySelectorAll('[data-testid="stIconMaterial"]').forEach(icon=>{
  icon.setAttribute('aria-hidden','true');
  const btn=icon.closest('button');const texto=icon.textContent.trim();
  if(btn&&['keyboard_double_arrow_right','keyboard_double_arrow_left'].includes(texto))btn.setAttribute('aria-label',traducciones[texto]);
 });
}
if(window.gemeloTraductor)window.gemeloTraductor.disconnect();
window.gemeloTraductor=new MutationObserver(traducir);window.gemeloTraductor.observe(document.body,{childList:true,subtree:true});
traducir();
</script>''', unsafe_allow_javascript=True)
st.markdown('''<style>
.stMetric {background:#161b22;color:#e0e0e0;border:1px solid #3b82f6;border-radius:15px;padding:12px;}
.stMetric * {color:#e0e0e0;}
h1,h2,h3 {color:#58a6ff;} .stTabs [data-baseweb="tab"] {font-weight:bold;}
</style>''', unsafe_allow_html=True)


def number(value, decimals=2):
    if value is None:
        return 'Datos insuficientes'
    return f'{value:,.{decimals}f}'.replace(',', 'X').replace('.', ',').replace('X', '.')


def table(rows):
    st.table(pd.DataFrame(rows))


st.session_state['invalid_inputs'] = []


def number_input(label, min_value=None, max_value=None, value=0, step=None, format=None, key=None):
    """Entrada decimal castellana sin depender del idioma del navegador."""
    decimals = 0 if isinstance(value, int) else (3 if format == '%.3f' else 1)
    bounds = f'Valor entre {number(min_value)} y {number(max_value)}.' if min_value is not None and max_value is not None else 'Use coma decimal.'
    raw = st.text_input(label, value=None if key and key in st.session_state else number(value, decimals), key=key, help=bounds)
    raw = raw or ''
    try:
        normalized = raw.strip().replace('.', '').replace(',', '.') if ',' in raw else raw.strip()
        parsed = float(normalized)
        if not math.isfinite(parsed) or (min_value is not None and parsed < min_value) or (max_value is not None and parsed > max_value):
            raise ValueError
        if isinstance(value, int):
            if int(parsed) != parsed:
                raise ValueError
            return int(parsed)
        return parsed
    except ValueError:
        st.session_state['invalid_inputs'].append(label)
        st.warning(f'{label}: introduzca un número válido dentro de los límites indicados.')
        return value


def draft_coordinate(key, fallback, limit):
    try:
        return max(0, min(limit-1, int(st.session_state.get(key, fallback))))
    except (ValueError, TypeError):
        return fallback


mode = 'demo' if st.sidebar.toggle('Modo demostración · datos sintéticos') else 'real'
store = Store(Path(os.environ.get('GEMELO_DATA_DIR', str(ROOT / 'data'))) / f'{mode}.json', mode)
try:
    data = store.read()
except (ValueError, KeyError, TypeError, OSError, AttributeError) as error:
    st.error(f'No se puede leer el historial. Conserve el archivo antes de repararlo: {error}')
    st.stop()
if mode == 'demo' and not data['sessions']:
    data = demo()
    store.write(data)
if mode == 'demo':
    st.warning('DEMOSTRACIÓN: todos los registros de este espacio son sintéticos. No demuestran precisión real.')


def save():
    if st.session_state['invalid_inputs']:
        st.error('Corrija las entradas numéricas antes de guardar.')
        st.stop()
    try:
        store.write(data)
    except (ValueError, OSError) as error:
        st.error(f'No se pudo guardar: {error}')
        st.stop()
    completed = st.session_state.pop('completed_video', None)
    if completed and completed[0] in st.session_state:
        st.session_state[completed[0]]['used_for_set'] = completed[1]
    st.rerun()


st.title('Gemelo digital del sistema atleta–barra')
st.caption('Sentadilla · observa → asimila → predice → actúa')
st.info('El atleta o entrenador decide. Este prototipo no es una herramienta médica y no garantiza seguridad ni prevención de lesiones.')
if 'next_navigation' in st.session_state:
    st.session_state['navigation'] = st.session_state.pop('next_navigation')
section = st.sidebar.radio('Navegación', ['Resumen', 'Sesión actual', 'Análisis de series', 'Gemelo digital',
                                         'Simulación de escenarios', 'Historial y validación'], key='navigation')
sessions = {s['id']: s for s in data['sessions']}
session_id = st.sidebar.selectbox('Sesión seleccionada', list(sessions), format_func=lambda k:
                                 f"{datetime.fromisoformat(sessions[k]['date']).strftime('%d/%m/%Y')} · {sessions[k]['variant']}") if sessions else None
session = sessions.get(session_id)
records = [r for r in data['sets'] if r['session_id'] == session_id]
done = [r for r in records if r['status'] == 'done']
latest = done[-1] if done else None
model = fit(data, session) if session else None
recommendation = recommend(latest, model, data['rules'], mode == 'demo') if latest else None


def confirm_video_analysis(video_key, work, video_hash):
    try:
        prepare_analysis(st.session_state, mode, session_id, video_key, work, video_hash)
        st.session_state.pop('analysis_transition_error', None)
    except ValueError as error:
        st.session_state['analysis_transition_error'] = str(error)


def release_active_video():
    active = st.session_state.pop('active_video', None)
    if active:
        active['reader'].close()


def change_video():
    release_active_video()
    st.session_state.pop(f'video_draft_{mode}_{session_id}', None)
    st.session_state.pop(f'analysis_{mode}_{session_id}', None)
    counter = f'upload_counter_{mode}_{session_id}'
    st.session_state[counter] = st.session_state.get(counter, 0)+1


def return_to_series():
    st.session_state['navigation'] = 'Sesión actual'


active = st.session_state.get('active_video')
if active and (active['mode'], active['session_id']) != (mode, session_id):
    release_active_video()


def show_calibration_wizard():
    st.subheader('Asistente de calibración')
    status = calibration_status(data, session)
    st.progress(sum(complete for _, complete, _ in status['checks']) / len(status['checks']))
    for label, complete, tip in status['checks']:
        st.write(f"{'✅' if complete else '○'} {label}")
        if not complete:
            st.caption(tip)
    st.write(f"Disponibles: {status['count']} series válidas · {status['loads']} cargas distintas.")
    if status['ready']:
        st.success('La recta experimental puede interpolar dentro de las cargas observadas.')
    else:
        st.info('Modelo sin calibrar. Complete las mediciones con un protocolo comparable; elija las cargas con su entrenador.')
    st.caption('Estos pasos habilitan el ajuste; no prueban su precisión. Verifique la medición contra una referencia independiente en Historial y validación. El modelo de recuperación y el RIR estimado siguen sin validar.')


def show_loop():
    st.subheader('Vista del bucle · observa → asimila → predice → actúa')
    decisions = [d for d in data['decisions'] if next(r for r in data['sets'] if r['id'] == d['after_set'])['session_id'] == session_id]
    if not decisions:
        st.info('La vista se completará al registrar una decisión después de una serie. No se generan decisiones ni predicciones retrospectivas.')
        return
    selected = st.selectbox('Bucle de decisión a revisar', list(reversed(decisions)),
                            format_func=lambda d: datetime.fromisoformat(d['created']).astimezone(ZoneInfo('Europe/Madrid')).strftime('%d/%m/%Y %H:%M') + f" · {d['action']} · {number(d['load'], 1)} kg")
    before = next(r for r in data['sets'] if r['id'] == selected['after_set'])
    stored_model = selected['recommendation']['model']
    columns = st.columns(4)
    with columns[0]:
        st.markdown('**1. Observa**')
        st.write(f"Serie: {number(before['load'], 1)} kg × {before['reps']}")
        st.write(f"Velocidad media: {number(mean(before['velocities']) if before['velocities'] else None, 3)} m/s")
        st.caption('Dato simulado' if mode == 'demo' else 'Medición' if before['velocities'] else 'Registro del usuario sin medición')
    with columns[1]:
        st.markdown('**2. Asimila**')
        st.write(f"Modelo guardado: {stored_model['count']} series comparables")
        st.caption(stored_model['version'])
        st.write('Recta experimental ajustada' if stored_model['calibrated'] else 'Sin calibrar')
    with columns[2]:
        st.markdown('**3. Predice**')
        st.write(f"Propuesta: {selected['recommendation']['action']}")
        st.write(f"Carga propuesta: {number(selected['recommendation']['load'], 1)} kg")
        st.write(f"Velocidad a la carga decidida: {number(selected['predicted'], 3)} m/s")
        st.caption('Predicción guardada antes de la siguiente serie; no incluye recuperación.')
    with columns[3]:
        st.markdown('**4. Actúa**')
        st.write(f"Decisión humana: {selected['action']}")
        st.write(f"{number(selected['load'], 1)} kg · {selected['rest']} segundos")
        st.write(selected['note'] or 'Sin motivo adicional registrado')
    st.markdown('**Comprueba el resultado siguiente**')
    if selected['outcome_id'] is None:
        st.info('Pendiente: registre la siguiente serie realizada de esta sesión para cerrar el bucle.')
    else:
        st.write(f"Aplicado: {number(selected['actual_load'], 1)} kg · {selected['actual_rest']} segundos. Velocidad observada: {number(selected['observed'], 3)} m/s.")
        if selected['predicted'] is not None and selected['observed'] is not None:
            st.write(f"Error absoluto: {number(abs(selected['observed']-selected['predicted']), 3)} m/s")
        matched = selected['actual_load'] == selected['load'] and selected['actual_rest'] == selected['rest']
        if not matched:
            st.warning('La carga o el descanso aplicado difieren de la decisión guardada. El resultado se conserva, pero no cuenta en el MAE prospectivo.')
        elif selected['observed'] is None or selected['predicted'] is None:
            st.caption('Bucle registrado sin observación de predicción válida: no cuenta en el MAE.')
        else:
            st.caption('Observación prospectiva incluida en el MAE de este modo. El resultado no estaba en el modelo que generó la predicción.')


def show_measurement_comparison():
    st.subheader('Comparar medición de vídeo con referencia independiente')
    st.write('Compare las mismas repeticiones, en el mismo orden y con la misma definición de fase concéntrica. Identifique dispositivo, calibración y sincronización en el protocolo. La independencia y el emparejamiento son declaraciones revisadas por el usuario.')
    candidates = [r for r in data['sets'] if video_measurement(r, mode)]
    comparisons = data.get('comparisons', [])
    if comparisons:
        groups = sorted({(c['device'], c['protocol']) for c in comparisons})
        group = st.selectbox('Grupo de referencia: dispositivo y protocolo', groups, format_func=lambda g: f'{g[0]} · {g[1]}')
        report = measurement_report(data, device=group[0], protocol=group[1])
    else:
        report = measurement_report(data)
    columns = st.columns(4)
    columns[0].metric('Repeticiones emparejadas', report['n'])
    columns[1].metric('MAE de medición (m/s)', number(report['mae'], 3))
    columns[2].metric('Sesgo vídeo − referencia (m/s)', number(report['bias'], 3))
    columns[3].metric('RMSE de medición (m/s)', number(report['rmse'], 3))
    st.caption(f"{report['sets']} series comparadas · {report['within_goal']} de {report['n']} repeticiones dentro del objetivo inicial ±0,05 m/s. El objetivo no equivale a validación ni a garantía de exactitud. Las repeticiones de una serie no son muestras independientes. No se mezclan dispositivos o protocolos en el resumen.")
    if mode == 'demo':
        st.warning('Comparación en modo sintético: no valida precisión real, aunque se introduzcan números de un dispositivo.')
    if report['rows']:
        table([{'Repetición': r['repetition'], 'Vídeo (m/s)': number(r['video'], 3), 'Referencia (m/s)': number(r['reference'], 3),
                'Diferencia vídeo − referencia (m/s)': number(r['difference'], 3), 'Error absoluto (m/s)': number(r['absolute_error'], 3),
                'Dispositivo': r['device'], 'Serie': next(i+1 for i, s in enumerate(data['sets']) if s['id'] == r['set_id'])} for r in report['rows']])
    compared = {c['set_id'] for c in comparisons}
    available = [r for r in candidates if r['id'] not in compared]
    if not available:
        st.info('Para añadir una comparación, guarde una serie completa con Análisis de vídeo revisado. Las series de dispositivo sin evidencia de vídeo no sirven para esta comparación. Cada serie se cuenta una sola vez.')
        return
    selected_id = st.selectbox('Serie de vídeo a comparar', [r['id'] for r in available], format_func=lambda k:
                              next(f"Serie {data['sets'].index(r)+1} · {number(r['load'], 1)} kg · {r['reps']} repeticiones" for r in available if r['id'] == k))
    record = next(r for r in available if r['id'] == selected_id)
    with st.form('measurement_reference'):
        device = st.text_input('Dispositivo de referencia independiente')
        protocol = st.text_area('Protocolo de referencia: calibración, fase y sincronización')
        reference_day = st.text_input('Fecha de medición de referencia (dd/mm/aaaa)', value=datetime.fromisoformat(sessions[record['session_id']]['date']).strftime('%d/%m/%Y'))
        values = st.text_input('Velocidades de referencia por repetición (m/s)', help='Una por repetición, separadas por punto y coma. Ejemplo: 0,60;0,56;0,52')
        paired = st.checkbox('He emparejado las mismas repeticiones y fases, en el mismo orden')
        independent = st.checkbox('La referencia procede de un dispositivo independiente; no de este vídeo ni del modelo')
        if st.form_submit_button('Guardar comparación de medición'):
            try:
                day = datetime.strptime(reference_day, '%d/%m/%Y').date().isoformat()
                velocities = [float(v.strip().replace(',', '.')) for v in values.split(';') if v.strip()]
                add_comparison(data, record, velocities, device, protocol, day, paired, independent)
                save()
            except (ValueError, KeyError) as error:
                st.error(f'No se guardó la comparación: {error}')


def show_recommendation():
    if not recommendation:
        st.info('Registre una serie realizada para evaluar la siguiente decisión.')
        return
    st.subheader('Recomendación para la siguiente serie')
    st.write(recommendation['action'])
    if recommendation['load'] is not None:
        st.write(f"Carga propuesta: {number(recommendation['load'], 1)} kg · descanso propuesto: {recommendation['rest']} segundos")
    for reason in recommendation['reasons']:
        st.write('• ' + reason)
    for limitation in recommendation['limitations']:
        st.caption(limitation)
    existing = next((d for d in data['decisions'] if d['after_set'] == latest['id']), None)
    if existing:
        st.success(f"Decisión registrada: {existing['action']} · {number(existing['load'], 1)} kg · {existing['rest']} segundos")
        st.caption('Resultado enlazado' if existing['outcome_id'] else 'Pendiente de la siguiente serie de esta sesión.')
        return
    with st.form('decision'):
        action = st.radio('Decisión del atleta o entrenador', ['Aceptar', 'Modificar', 'Rechazar'])
        chosen_load = number_input('Carga decidida (kg)', min_value=0.0, value=float(recommendation['load'] if recommendation['load'] is not None else latest['load']), step=2.5)
        chosen_rest = number_input('Descanso decidido (segundos)', min_value=0, value=int(recommendation['rest'] or 180), step=30)
        note = st.text_input('Motivo de la decisión')
        submit = st.form_submit_button('Registrar decisión')
    if submit:
        if action == 'Aceptar' and recommendation['load'] is None:
            st.error('No hay ajuste automático que aceptar. Registre su propia decisión con Modificar o Rechazar.')
        elif action == 'Aceptar' and (chosen_load != recommendation['load'] or chosen_rest != recommendation['rest']):
            st.error('Seleccione Modificar si cambia la carga o el descanso propuestos.')
        else:
            decide(data, latest, recommendation, action, chosen_load, chosen_rest, note)
            data['models'].append(recommendation['model'])
            prepare_decision(st.session_state, mode, session_id, chosen_load, chosen_rest)
            save()


if section == 'Resumen':
    st.write('Observe una serie real, asimile mediciones válidas en el modelo individual, prediga escenarios y registre la acción elegida. La siguiente serie permite comprobar la predicción.')
    status = ('Registrando decisiones y resultados' if data['decisions'] else
              'Solo monitorizando' if done else 'Sin calibrar')
    st.metric('Estado del bucle', status)
    st.metric('Modelo de la sesión', 'Calibrado (experimental)' if model and model['calibrated'] else 'Modelo sin calibrar')
    with st.expander('Calibración paso a paso', expanded=not model or not model['calibrated']):
        show_calibration_wizard()
    with st.form('profile'):
        name = st.text_input('Nombre o alias del atleta', value=data['athlete']['name'])
        weight = number_input('Masa corporal (kg)', min_value=1.0, value=float(data['athlete']['weight']), step=.5)
        profile_note = st.text_area('Notas del perfil', value=data['athlete'].get('notes', ''))
        if st.form_submit_button('Guardar perfil individual'):
            data['athlete'] = dict(name=name, weight=weight, notes=profile_note)
            save()
    st.caption('Datos locales en data/. Use un alias y proteja el acceso al equipo. El vídeo de trabajo permanece en memoria y en un archivo temporal privado mientras el lector esté activo. Use Cambiar vídeo para liberarlo explícitamente.')
    show_recommendation()
    show_loop()
    render_legacy_tools(data['athlete']['weight'])

elif section == 'Sesión actual':
    st.header('Sesiones y series')
    with st.expander('Crear sesión', expanded=not sessions):
        with st.form('session'):
            day_text = st.text_input('Fecha de la sesión (dd/mm/aaaa)', value=TODAY.strftime('%d/%m/%Y'))
            variant = st.selectbox('Variante de sentadilla', VARIANTS)
            context = st.text_input('Grupo comparable: técnica y equipamiento', value='Estándar', help='Cambie este grupo si cambia técnica, material o protocolo. Solo se mezclan grupos idénticos de la misma variante.')
            notes = st.text_area('Notas de la sesión')
            if st.form_submit_button('Crear sesión'):
                try:
                    day = datetime.strptime(day_text, '%d/%m/%Y').date()
                except ValueError:
                    st.error('Fecha no válida. Utilice dd/mm/aaaa.')
                    st.stop()
                if not context.strip():
                    st.error('Indique un grupo comparable.')
                else:
                    data['sessions'].append(dict(id=identifier(), date=day.isoformat(), variant=variant,
                                                 context=context.strip(), notes=notes))
                    save()
    if session:
        apply_draft(st.session_state, mode, session_id)
        st.write(f"{session['variant']} · {session['context']} · {session['notes']}")
        st.caption('RPE: percepción del esfuerzo de 1 a 10. RIR: repeticiones en reserva declaradas por el atleta. No se estima RIR automáticamente.')
        plans = [r for r in records if r['status'] == 'planned' and not r.get('completed_by')]
        plan_id = st.selectbox('Realizar una serie planificada (opcional)', [None] + [r['id'] for r in plans],
                               format_func=lambda k: 'Nueva serie' if k is None else next(f"{number(r['load'], 1)} kg × {r['reps']}" for r in plans if r['id'] == k),
                               key=f'set_plan_{mode}_{session_id}', placeholder='Nueva serie')
        plan = next((r for r in plans if r['id'] == plan_id), {})
        previous_plan_key = f'previous_plan_{mode}_{session_id}'
        if plan_id != st.session_state.get(previous_plan_key):
            st.session_state[previous_plan_key] = plan_id
            if plan:
                for field in ('load', 'reps', 'rest'):
                    st.session_state[f'set_{field}_{mode}_{session_id}'] = str(plan[field]).replace('.', ',')
        pending_analysis = st.session_state.get(f'analysis_{mode}_{session_id}')
        if pending_analysis:
            st.success(f"Vídeo revisado listo para registrar: {len(pending_analysis['result']['velocities'])} repeticiones. La procedencia y las repeticiones están preparadas; complete carga, descanso y esfuerzo.")
        series_video = st.file_uploader('Vídeo lateral opcional de esta serie (conservación local)', type=['mp4', 'mov', 'avi'], max_upload_size=100,
                                        key=f'attach_video_{mode}_{session_id}_{len(done)}')
        active = st.session_state.get('active_video')
        reusable_video = active['content'] if active and pending_analysis and active['digest'] == pending_analysis['video_hash'] else None
        if reusable_video and not series_video:
            st.caption('El vídeo que acaba de analizar está disponible para adjuntarlo; no necesita cargarlo otra vez.')
        retain_video = st.checkbox('Conservar el vídeo adjunto en este equipo', help='Solo se guarda con su elección. El historial JSON no contiene el vídeo; proteja la carpeta data/.',
                                  key=f'retain_video_{mode}_{session_id}_{len(done)}')
        with st.form('set'):
            status_label = st.radio('Estado de la serie', ['Realizada', 'Planificada'], key=f'set_status_{mode}_{session_id}')
            load = number_input('Carga aplicada (kg)', min_value=0.0, value=float(plan.get('load', 60)), step=2.5, key=f'set_load_{mode}_{session_id}')
            reps = number_input('Repeticiones', min_value=1, max_value=100, value=int(plan.get('reps', 3)), key=f'set_reps_{mode}_{session_id}')
            rest = number_input('Descanso realmente aplicado antes de esta serie (segundos)', min_value=0, max_value=3600, value=int(plan.get('rest', 180)), step=30, key=f'set_rest_{mode}_{session_id}')
            effort = st.checkbox('Registrar esfuerzo declarado', key=f'set_effort_{mode}_{session_id}')
            rpe = number_input('RPE declarado', min_value=1.0, max_value=10.0, value=7.0, step=.5, key=f'set_rpe_{mode}_{session_id}')
            reserve = st.checkbox('Registrar RIR declarado', key=f'set_reserve_{mode}_{session_id}')
            rir = number_input('RIR declarado', min_value=0, max_value=10, value=3, key=f'set_rir_{mode}_{session_id}')
            pain = st.checkbox('Dolor declarado', key=f'set_pain_{mode}_{session_id}')
            incident = st.text_input('Incidencia técnica relevante (vacío si no existe)', key=f'set_incident_{mode}_{session_id}')
            note = st.text_area('Notas de la serie', key=f'set_note_{mode}_{session_id}')
            source_label = st.selectbox('Procedencia de velocidad', ['Sin medición', 'Dispositivo independiente', 'Análisis de vídeo revisado'], key=f'set_source_{mode}_{session_id}')
            device = st.text_input('Dispositivo y protocolo de medición (para trazabilidad)', key=f'set_device_{mode}_{session_id}')
            velocity_text = st.text_input('Velocidades concéntricas por repetición (m/s)', help='Solo mediciones reales. Separe con punto y coma; use coma o punto decimal. Ejemplo: 0,60;0,56;0,52',
                                         key=f'set_velocities_{mode}_{session_id}')
            quality_label = st.selectbox('Calidad del dato', ['Válido y revisado', 'Seguimiento deficiente', 'Vídeo inválido'], key=f'set_quality_{mode}_{session_id}')
            submitted = st.form_submit_button('Guardar serie')
            analyse_requested = st.form_submit_button('Analizar el vídeo de esta serie')
        if analyse_requested:
            if st.session_state['invalid_inputs']:
                st.error('Corrija las entradas numéricas antes de continuar.')
            else:
                st.session_state[f'series_draft_{mode}_{session_id}'] = dict(
                    load=str(load).replace('.', ','), reps=str(reps), rest=str(rest), status=status_label, plan=plan_id,
                    effort=effort, rpe=str(rpe).replace('.', ','), reserve=reserve, rir=str(rir), pain=pain,
                    incident=incident, note=note, source=source_label, device=device, velocities=velocity_text, quality=quality_label)
                if series_video:
                    st.session_state[f'video_draft_{mode}_{session_id}'] = dict(content=series_video.getvalue(), name=series_video.name)
                    counter = f'upload_counter_{mode}_{session_id}'
                    st.session_state[counter] = st.session_state.get(counter, 0)+1
                st.session_state['next_navigation'] = 'Análisis de series'
                st.rerun()
        if submitted:
            try:
                if st.session_state['invalid_inputs']:
                    raise ValueError('Corrija las entradas numéricas antes de guardar.')
                velocities = [float(v.strip().replace(',', '.')) for v in velocity_text.split(';') if v.strip()]
                source = {'Sin medición': 'manual', 'Dispositivo independiente': 'device', 'Análisis de vídeo revisado': 'video'}[source_label]
                evidence = st.session_state.get(f'analysis_{mode}_{session_id}') if source == 'video' else None
                if source == 'video':
                    if not evidence:
                        raise ValueError('Primero revise y confirme el análisis de vídeo en Análisis de series.')
                    velocities = evidence['result']['velocities']
                if source == 'device' and not device.strip():
                    raise ValueError('Identifique el dispositivo y protocolo.')
                if source == 'manual' and velocities:
                    raise ValueError('Seleccione una procedencia medida; no se aceptan velocidades sin evidencia.')
                if velocities and len(velocities) != reps:
                    raise ValueError('El número de velocidades válidas debe coincidir con las repeticiones. Revise las oclusiones o registre sin medición.')
                record = dict(id=identifier(), created=now(), session_id=session_id,
                              status='done' if status_label == 'Realizada' else 'planned',
                              load=load, reps=reps, rest=rest, rpe=rpe if effort else None,
                              rir=rir if reserve else None, pain=pain, incident=incident, notes=note,
                              source='synthetic' if mode == 'demo' else source, device=device,
                              quality='valid' if quality_label == 'Válido y revisado' else 'invalid',
                              velocities=velocities, evidence=evidence, plan_id=plan_id)
                candidate = json.loads(json.dumps(data))
                add_set(candidate, record)
                if plan_id and record['status'] == 'done':
                    next(r for r in candidate['sets'] if r['id'] == plan_id)['completed_by'] = record['id']
                validate(candidate, mode)
                if (series_video or reusable_video) and retain_video:
                    video_bytes = series_video.getvalue() if series_video else reusable_video
                    video_hash = hashlib.sha256(video_bytes).hexdigest()
                    if evidence and evidence['video_hash'] != video_hash:
                        raise ValueError('El vídeo adjunto no coincide con el vídeo analizado.')
                    video_folder = store.path.parent / 'videos' / mode
                    video_folder.mkdir(parents=True, exist_ok=True)
                    (video_folder / f'{video_hash}.mp4').write_bytes(video_bytes)
                    candidate['sets'][-1]['video_hash'] = video_hash
                data = candidate
                if record['status'] == 'done':
                    data['models'].append(fit(data, session))
                    if evidence and evidence.get('work_key') in st.session_state:
                        st.session_state['completed_video'] = (evidence['work_key'], record['id'])
                    st.session_state.pop(f'analysis_{mode}_{session_id}', None)
                    st.session_state.setdefault(f'series_draft_{mode}_{session_id}', {}).update(
                        source='Sin medición', velocities='', pain=False, incident='', note='', effort=False, reserve=False, plan=None)
                save()
            except (ValueError, KeyError, OSError) as error:
                st.error(str(error))
        if records:
            table([{'Estado': 'Realizada' if r['status'] == 'done' else 'Planificada', 'Carga (kg)': number(r['load'], 1),
                    'Repeticiones': r['reps'], 'Descanso (segundos)': r['rest'],
                    'Velocidad media (m/s)': number(mean(r['velocities'])) if r['velocities'] else 'Sin medición',
                    'Calidad': 'Válida y revisada' if r['quality'] == 'valid' else 'Inválida · excluida del modelo',
                    'Revisión humana': 'Dolor o incidencia' if r['pain'] or r['incident'] else 'Sin incidencias declaradas',
                    'Procedencia': {'manual': 'Usuario', 'device': 'Medición de dispositivo', 'video': 'Medición de vídeo', 'synthetic': 'Simulada'}[r['source']]} for r in records])
        show_recommendation()
    else:
        st.info('Cree la primera sesión para registrar series.')

elif section == 'Análisis de series':
    st.header('Medición de vídeo lateral · anotación manual asistida')
    st.write('Use cámara fija, barra visible y una referencia vertical de longitud conocida en el mismo plano que la barra. No se infieren ángulos ni profundidad. Y aumenta hacia abajo.')
    if not session:
        st.info('Cree y seleccione una sesión primero.')
    else:
        st.button('Volver al registro de la serie', on_click=return_to_series)
        upload_counter = st.session_state.get(f'upload_counter_{mode}_{session_id}', 0)
        upload = st.file_uploader('Vídeo lateral de una serie (máximo 100 MB)', type=['mp4', 'mov', 'avi'], max_upload_size=100,
                                  key=f'analysis_upload_{mode}_{session_id}_{upload_counter}')
        active = st.session_state.get('active_video')
        if active:
            st.caption(f"Vídeo disponible en esta sesión: {active['name']}. Las marcas temporales ya están indexadas; los fotogramas revisados se reutilizan.")
            st.button('Cambiar vídeo y liberar la caché', on_click=change_video)
        video_draft = st.session_state.get(f'video_draft_{mode}_{session_id}')
        content = video_draft['content'] if video_draft else upload.getvalue() if upload else active['content'] if active else None
        if content:
            digest = hashlib.sha256(content).hexdigest()
            key = f'video_{mode}_{session_id}_{digest}'
            if not active or active['digest'] != digest:
                release_active_video()
                st.session_state.pop(f'analysis_{mode}_{session_id}', None)
                try:
                    reader = VideoFrames(content)
                    active = dict(reader=reader, content=content, digest=digest, mode=mode,
                                  session_id=session_id, name=video_draft['name'] if video_draft else upload.name if upload else 'Vídeo de la sesión')
                    st.session_state['active_video'] = active
                    if key not in st.session_state:
                        st.session_state[key] = dict(times=reader.times, points=[], intervals=[], calibration=None)
                except ValueError as error:
                    st.error(str(error))
                    st.stop()
            st.session_state.pop(f'video_draft_{mode}_{session_id}', None)
            work = st.session_state[key]
            times = work['times']
            st.video(content)
            frame_id = st.slider('Fotograma a revisar', 0, len(times)-1, 0)
            st.caption(f"Marca temporal del vídeo: {number(times[frame_id], 3)} segundos. No se calcula a partir del FPS.")
            try:
                frame = active['reader'].frame(frame_id)
            except ValueError as error:
                st.session_state.pop(f'analysis_{mode}_{session_id}', None)
                st.error(str(error))
                st.stop()
            height, width = frame.shape[:2]
            point = next((p for p in work['points'] if p['frame'] == frame_id), None)
            target = st.radio('Qué desea marcar con un clic', ['Centro de la barra', 'Referencia: extremo superior', 'Referencia: extremo inferior'], horizontal=True)
            x_key, y_key = f'x_{key}_{frame_id}', f'y_{key}_{frame_id}'
            upper_key, lower_key = f'upper_{key}', f'lower_{key}'
            draft_x = draft_coordinate(x_key, int(point['x']) if point else width//2, width)
            draft_y = draft_coordinate(y_key, int(point['y']) if point else height//2, height)
            if target != 'Centro de la barra':
                draft_y = draft_coordinate(upper_key if target == 'Referencia: extremo superior' else lower_key, height//4 if target == 'Referencia: extremo superior' else height//2, height)
            st.caption('Haga clic sobre la imagen para marcar. Puede ajustar con las flechas, usar Mayús para pasos de 10 píxeles e Intro para aplicar. Confirme después con Guardar punto o Guardar calibración. Las coordenadas originales se conservan aunque la imagen cambie de tamaño.')
            picked = pick_pixel(frame, draft_x, draft_y, target, key=f'picker_{key}_{frame_id}_{target}')
            if picked:
                picked_x, picked_y = picked
                if target == 'Centro de la barra':
                    changed = st.session_state.get(x_key) != str(picked_x) or st.session_state.get(y_key) != str(picked_y)
                    st.session_state[x_key], st.session_state[y_key] = str(picked_x), str(picked_y)
                else:
                    reference_key = upper_key if target == 'Referencia: extremo superior' else lower_key
                    changed = st.session_state.get(reference_key) != str(picked_y)
                    st.session_state[reference_key] = str(picked_y)
                if changed:
                    st.rerun()
            x = number_input('Centro de la barra X (píxeles)', 0, width-1, int(point['x']) if point else width//2, key=x_key)
            y = number_input('Centro de la barra Y (píxeles)', 0, height-1, int(point['y']) if point else height//2, key=y_key)
            point_valid = st.checkbox('Punto visible y fiable', value=point.get('valid', True) if point else True, key=f'valid_{key}_{frame_id}')
            a, b = st.columns(2)
            if a.button('Guardar o corregir punto'):
                work['points'] = [p for p in work['points'] if p['frame'] != frame_id]
                work['points'].append(dict(frame=frame_id, time=times[frame_id], x=x, y=y, valid=point_valid))
                st.session_state.pop(f'analysis_{mode}_{session_id}', None)
                st.session_state.pop(f'review_{key}', None)
                st.rerun()
            if b.button('Eliminar punto de este fotograma'):
                work['points'] = [p for p in work['points'] if p['frame'] != frame_id]
                st.session_state.pop(f'analysis_{mode}_{session_id}', None)
                st.session_state.pop(f'review_{key}', None)
                st.rerun()
            with st.form('calibration'):
                st.write('Marque los extremos de una referencia vertical en este fotograma. Las coordenadas corresponden a la imagen original.')
                y1 = number_input('Extremo superior de referencia Y (píxeles)', 0, height-1, height//4, key=upper_key)
                y2 = number_input('Extremo inferior de referencia Y (píxeles)', 0, height-1, height//2, key=lower_key)
                meters = number_input('Longitud conocida (metros)', min_value=.001, value=.45, step=.01, format='%.3f')
                confirmed = st.checkbox('He medido la referencia; cámara fija y mismo plano que la barra')
                if st.form_submit_button('Guardar calibración espacial'):
                    if confirmed and abs(y2-y1) >= 10:
                        work['calibration'] = dict(frame=frame_id, y1=y1, y2=y2, meters=meters, confirmed=True)
                        st.session_state.pop(f'analysis_{mode}_{session_id}', None)
                        st.session_state.pop(f'review_{key}', None)
                        st.rerun()
                    else:
                        st.error('Confirme una referencia conocida de al menos 10 píxeles.')
            st.write('Anote al menos inicio de bajada, fondo y final de subida de cada repetición. Añada puntos intermedios para revisar trayectoria y oclusiones.')
            if work['points']:
                point_ids = sorted(p['frame'] for p in work['points'])
                table([{'Fotograma': p['frame'], 'Tiempo (segundos)': number(p['time'], 3), 'Y (píxeles)': p['y'], 'Fiable': 'Sí' if p['valid'] else 'No'} for p in sorted(work['points'], key=lambda p: p['time'])])
                with st.form('interval'):
                    start = st.selectbox('Inicio de bajada', point_ids)
                    bottom = st.selectbox('Fondo: inicio de subida', point_ids)
                    end = st.selectbox('Final de subida', point_ids)
                    if st.form_submit_button('Añadir intervalo de repetición'):
                        work['intervals'].append(dict(start=start, bottom=bottom, end=end))
                        st.session_state.pop(f'analysis_{mode}_{session_id}', None)
                        st.session_state.pop(f'review_{key}', None)
                        st.rerun()
                if work['intervals']:
                    table([{'Repetición': i+1, 'Inicio': r['start'], 'Fondo': r['bottom'], 'Final': r['end']} for i, r in enumerate(work['intervals'])])
                    remove = st.selectbox('Intervalo a eliminar para corregirlo', range(len(work['intervals'])), format_func=lambda i: f'Repetición {i+1}')
                    if st.button('Eliminar intervalo seleccionado'):
                        work['intervals'].pop(remove)
                        st.session_state.pop(f'analysis_{mode}_{session_id}', None)
                        st.session_state.pop(f'review_{key}', None)
                        st.rerun()
                chart = pd.DataFrame(sorted(work['points'], key=lambda p: p['time']))
                st.line_chart(chart.rename(columns={'time': 'Tiempo (segundos)', 'y': 'Posición vertical (píxeles)'}), x='Tiempo (segundos)', y='Posición vertical (píxeles)')
            invalid_video = st.checkbox('Vídeo inválido: movimiento de cámara, oclusión o seguimiento deficiente')
            if invalid_video:
                st.session_state.pop(f'analysis_{mode}_{session_id}', None)
            if st.button('Calcular y revisar resultados'):
                try:
                    if invalid_video:
                        raise ValueError('Vídeo marcado como inválido: no se generan velocidades.')
                    result = analyse(work['points'], work['intervals'], work['calibration'], True)
                    st.session_state[f'review_{key}'] = result
                except ValueError as error:
                    st.session_state.pop(f'review_{key}', None)
                    st.session_state.pop(f'analysis_{mode}_{session_id}', None)
                    st.error(str(error))
            result = st.session_state.get(f'review_{key}')
            if result and not invalid_video:
                table([{'Repetición': r['repetition'], 'Calidad': 'Válida' if r['valid'] else r['reason'],
                        'Velocidad concéntrica (m/s)': number(r.get('velocity'), 3),
                        'Pérdida frente a la más rápida (%)': number(r.get('loss'), 1)} for r in result['rows']])
                st.caption('Velocidad media = desplazamiento vertical entre fondo y final / tiempo real de subida. Medición manual pendiente de validación independiente.')
                if work.get('used_for_set'):
                    st.info('Este vídeo ya se ha registrado. Cargue otro vídeo para analizar la siguiente serie; las anotaciones actuales siguen disponibles para revisar.')
                st.button('Confirmar revisión y registrar serie', on_click=confirm_video_analysis, args=(key, work, digest),
                          disabled=any(not r['valid'] for r in result['rows']) or bool(work.get('used_for_set')))
                if st.session_state.get('analysis_transition_error'):
                    st.error(st.session_state['analysis_transition_error'])

elif section == 'Gemelo digital':
    st.header('Modelo individual interpretable')
    show_calibration_wizard()
    if model:
        st.write('Calibrado (experimental)' if model['calibrated'] else 'Modelo sin calibrar · datos insuficientes')
        st.caption(f"Versión {model['version']} · {model['count']} series válidas · {session['variant']} · {session['context']}")
        st.write('La recta usa la velocidad media de cada serie. Requiere al menos seis series válidas, tres cargas distintas y pendiente negativa. Solo interpola dentro de las cargas observadas.')
        st.warning('No se mezclan variantes ni grupos de técnica/equipamiento distintos. Dolor, incidencias y datos inválidos quedan fuera del ajuste. Descanso y RIR estimado no tienen modelo validado.')
        if model['references']:
            table([{'Carga (kg)': number(r['load'], 1), 'Referencia de velocidad (m/s)': number(r['velocity'], 3), 'Series': r['n']} for r in model['references']])
        if model['calibrated']:
            st.write(f"Velocidad estimada = {number(model['intercept'], 4)} + ({number(model['slope'], 4)}) × carga en kg")
        comparable_dates = [datetime.fromisoformat(sessions[r['session_id']]['date']).date() for r in data['sets'] if r['id'] in model['training_ids']]
        if comparable_dates and TODAY >= min(comparable_dates) + timedelta(weeks=4):
            st.warning('Han transcurrido cuatro semanas desde las primeras observaciones comparables. Revise la calibración y abra un nuevo grupo si cambia técnica o equipamiento.')
        if latest:
            st.subheader('Indicadores estimados de fatiga')
            for reason in fatigue(latest, done[-2] if len(done) > 1 else None):
                st.write(reason)
            st.caption('Indicadores basados en reglas, no diagnóstico ni probabilidad de fallo.')
        with st.form('rules'):
            threshold = number_input('Umbral de pérdida de velocidad (%)', 5.0, 50.0, float(data['rules']['loss']), step=1.0)
            step = st.selectbox('Cambio de carga propuesto (kg)', [2.5, 5.0], index=0 if data['rules']['step'] == 2.5 else 1,
                                format_func=lambda value: number(value, 1))
            if st.form_submit_button('Guardar reglas del prototipo'):
                data['rules'] = dict(loss=threshold, step=step, max_change=5.0)
                save()
        st.caption('Reglas iniciales: reducir si pérdida ≥20 %, RPE ≥9 o RIR declarado =0; aumentar solo con modelo calibrado, pérdida <10 %, RPE ≤7 y carga dentro del rango medido. Paso máximo ±5 kg. Descanso heurístico de 180 o 240 segundos.')
    else:
        st.info('Seleccione una sesión. El modelo necesita registros individuales comparables.')

elif section == 'Simulación de escenarios':
    st.header('¿Qué pasaría si…?')
    if latest:
        st.warning('Recuperación sin calibrar. La exploración de descanso es una simulación no validada con supuestos visibles; no representa una precisión real.')
        explore = st.checkbox('Explorar supuesto de recuperación por descanso')
        gain = st.slider('Supuesto: incremento relativo por cada 120 segundos adicionales (%)', 0, 15, 5)
        st.caption('Supuesto lineal respecto a 120 segundos: v simulada = v de la recta × [1 + porcentaje × (descanso − 120) / 120]. No ajustado con observaciones.')
        baseline = predict(model, latest['load'])
        rows = []
        for delta in (0, -2.5, -5, 2.5, 5):
            load = max(0, latest['load']+delta)
            predicted = predict(model, load)
            for rest in (120, 240):
                simulated = predicted * (1 + gain/100*(rest-120)/120) if predicted is not None and explore else None
                rows.append({'Cambio': f'{number(delta, 1)} kg', 'Carga (kg)': number(load, 1), 'Descanso (segundos)': rest,
                             'Velocidad prevista por carga (m/s)': number(predicted, 3),
                             'Diferencia por carga (m/s)': number(predicted-baseline, 3) if predicted is not None and baseline is not None else 'Datos insuficientes',
                             'Simulación de descanso NO VALIDADA (m/s)': number(simulated, 3) if explore else 'No activada'})
        table(rows)
        st.caption('La predicción por carga no incorpora recuperación. Fuera del rango observado no se extrapola. Los supuestos de descanso nunca se usan como predicciones para validar ni recomendar.')
        show_recommendation()
    else:
        st.info('Registre una serie para comparar escenarios.')

elif section == 'Historial y validación':
    st.header('Historial, trazabilidad y validación')
    metrics = validation(data)
    st.metric('Observaciones de predicción válidas', metrics['n'])
    st.metric('Error absoluto medio de velocidad (m/s)', number(metrics['mae'], 3))
    st.caption('Objetivo inicial pendiente de validación: ±0,05 m/s. Se evalúan solo decisiones previas con resultado válido y carga/descanso aplicados iguales a los decididos. Cada resultado se excluye de su modelo predictivo previo.')
    if mode == 'demo':
        st.warning('Estas métricas son sintéticas y no validan precisión real.')
    show_loop()
    st.divider()
    show_measurement_comparison()
    st.divider()
    st.write('La comparación de medición con referencia y la evaluación de predicciones son procedimientos separados. Mantenga una referencia calibrada y datos prospectivos suficientes para evaluar la fiabilidad.')
    if data['decisions']:
        table([{'Fecha': datetime.fromisoformat(d['created']).astimezone(ZoneInfo('Europe/Madrid')).strftime('%d/%m/%Y %H:%M'),
                'Recomendación': d['recommendation']['action'], 'Decisión': d['action'],
                'Carga decidida (kg)': number(d['load'], 1), 'Descanso decidido (segundos)': d['rest'],
                'Carga aplicada (kg)': number(d['actual_load'], 1), 'Descanso aplicado (segundos)': d['actual_rest'] if d['actual_rest'] is not None else 'Pendiente',
                'Predicción (m/s)': number(d['predicted'], 3), 'Resultado (m/s)': number(d['observed'], 3),
                'Versión': d['recommendation']['model']['version']} for d in data['decisions']])
    if data['sets']:
        attached = [r for r in data['sets'] if r.get('video_hash')]
        if attached:
            selected_video = st.selectbox('Revisar vídeo adjunto de una serie', attached,
                                          format_func=lambda r: f"{datetime.fromisoformat(r['created']).astimezone(ZoneInfo('Europe/Madrid')).strftime('%d/%m/%Y %H:%M')} · {number(r['load'], 1)} kg")
            path = store.path.parent / 'videos' / mode / f"{selected_video['video_hash']}.mp4"
            if path.exists():
                st.video(path.read_bytes())
            else:
                st.info('El vídeo no está disponible en este equipo. La exportación JSON conserva su huella y las anotaciones, pero no el archivo multimedia.')
        with st.expander('Auditoría de series, procedencia, calidad y calibración'):
            st.code(json.dumps(data['sets'], ensure_ascii=False, indent=2), language='json')
    exported = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)
    st.caption('Los vídeos conservados son opcionales y locales. Para trasladarlos, copie también data/videos/. No forman parte del JSON exportado.')
    st.download_button('Exportar historial JSON (incluye datos personales)', exported, file_name=f'gemelo-{mode}.json', mime='application/json')
    imported = st.file_uploader('Importar historial JSON del mismo modo', type=['json'])
    if imported:
        try:
            candidate = validate(json.loads(imported.getvalue()), mode)
            st.write(f"Archivo revisado: {len(candidate['sessions'])} sesiones, {len(candidate['sets'])} series. La importación sustituirá el historial de este modo.")
            st.download_button('Descargar copia del historial actual antes de importar', exported, file_name=f'copia-{mode}.json')
            if st.checkbox('He revisado el archivo y quiero sustituir este historial') and st.button('Importar historial revisado'):
                data = candidate
                save()
        except (ValueError, KeyError, TypeError, UnicodeDecodeError, AttributeError) as error:
            st.error(f'Importación rechazada: {error}')
