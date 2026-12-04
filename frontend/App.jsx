// Pantalla principal de la aplicación. Este archivo contiene, por orden:
//   · piezas de formulario reutilizables (Field, Check, Select, Notes, Notice, Metric, Table, Upload);
//   · App: carga el estado desde la API local, guarda los borradores de cada sesión y decide qué pantalla se ve;
//   · las pantallas y sus secciones: Profile y NewSession (Resumen), SeriesForm, SeriesTable, Recommendation y
//     DecisionForm (Sesión actual), VideoAnalysis y Trajectory (Análisis de series), Model (Gemelo digital),
//     Scenarios (Simulación de escenarios), History y ComparisonForm (Historial y validación).
// Los cálculos no viven aquí: el servidor devuelve modelo, recomendación y validación ya calculados (server.py, twin.py).
import {useCallback, useEffect, useId, useRef, useState} from 'react';
import {ReviewState} from './ReviewState.jsx';
import {setLabel} from './dialogue.js';
import Commands from './Commands.jsx';
import DepthReview from './DepthReview.jsx';
import Icon from './Icon.jsx';
import TrackingAssist from './TrackingAssist.jsx';
import TempoReview from './TempoReview.jsx';
import IpfBarChecks from './IpfBarChecks.jsx';
import InteractionPreferences, {readPreferences} from './InteractionPreferences.jsx';
import ReviewGuide from './ReviewGuide.jsx';
import {blankSeries, fitLabel, readDrafts, writeDrafts, coordinates, dateLabel, decimal, exerciseOf, number, parseNumber, phaseLabels, request, resetAfterSet, scenarioRows, seriesPayload, sessionName, today, velocities} from './utils.js';

const sections = ['Resumen', 'Evaluar sentadilla', 'Sesión actual', 'Análisis de series', 'Gemelo digital', 'Simulación de escenarios', 'Historial y validación'];
const sectionIcons = ['overview', 'video', 'session', 'analysis', 'model', 'scenario', 'history'];
const sourceLabels = {manual: 'Usuario · sin medición', device: 'Medición de dispositivo', video: 'Medición de vídeo', synthetic: 'Simulada'};
const sectionDescriptions = {'Resumen': 'Tu sesión, tus datos y el siguiente paso.', 'Sesión actual': 'Registra lo que has realizado y decide cómo continuar.', 'Análisis de series': 'Revisa el vídeo y comprueba cada medición.', 'Gemelo digital': 'Consulta qué ha aprendido el modelo y qué datos faltan.', 'Simulación de escenarios': 'Compara opciones antes de decidir la siguiente serie.', 'Historial y validación': 'Revisa decisiones, resultados y errores observados.'};

export function Field({label, value, onChange, type = 'text', help, required = false, error = '', ...props}) {
  const helpId = useId(), errorId = useId();
  return <label className="field"><span>{label}</span><input aria-label={label} aria-invalid={error ? true : undefined} aria-describedby={[help && helpId, error && errorId].filter(Boolean).join(' ') || undefined} type={type} value={value ?? ''} onChange={e => onChange(e.target.value)} required={required} {...props}/>{error && <small id={errorId} role="alert" className="field-error">{error}</small>}{help && <small id={helpId}>{help}</small>}</label>;
}
function Check({label, checked, onChange, ...props}) {
  return <label className="check"><input type="checkbox" checked={!!checked} onChange={e => onChange(e.target.checked)} {...props}/><span>{label}</span></label>;
}
function Select({label, value, onChange, children, disabled = false}) {
  return <label className="field"><span>{label}</span><select value={value} disabled={disabled} onChange={e => onChange(e.target.value)}>{children}</select></label>;
}
function Notes({label = 'Notas', value, onChange}) {
  return <label className="field"><span>{label}</span><textarea value={value} onChange={e => onChange(e.target.value)} rows="3"/></label>;
}
function Notice({children, kind = 'info'}) { return <div className={`notice ${kind}`}>{children}</div>; }
function Metric({label, children}) { return <div className="metric"><small>{label}</small><strong>{children}</strong></div>; }
function Table({headers, rows, caption}) {
  if (!rows.length) return <Notice>No hay observaciones disponibles.</Notice>;
  return <div className="table-scroll" tabIndex="0" role="region" aria-label={caption || `Tabla: ${headers.join(', ')}`}><table>{caption && <caption>{caption}</caption>}<thead><tr>{headers.map(h => <th key={h} scope="col">{h}</th>)}</tr></thead>
    <tbody>{rows.map((row, i) => <tr key={i}>{row.map((cell, j) => <td key={j}>{cell}</td>)}</tr>)}</tbody></table></div>;
}
function Upload({label, accept, onFile, disabled = false}) {
  return <label className={`upload ${disabled ? 'disabled' : ''}`}><span>{label}</span><small>Seleccionar archivo del equipo</small>
    <input type="file" accept={accept} disabled={disabled} aria-label={label} onChange={e => {const file = e.target.files[0]; if (file) onFile(file); e.target.value = '';}}/></label>;
}
const whyUncalibrated = wizard => {
  const missing = (wizard?.checks || []).filter(([, ok]) => !ok).map(([label]) => label.toLowerCase());
  return missing.length ? `falta ${missing.join('; ')}` : 'datos insuficientes';
};
function Wizard({wizard}) {
  return <section className="card"><h2>Asistente de calibración</h2><progress value={wizard.checks.filter(c => c[1]).length} max={wizard.checks.length} aria-label="Avance de calibración"/>
    <ul className="steps">{wizard.checks.map(([label, complete, tip]) => <li key={label}><span className={complete ? 'complete' : ''}>{label}</span><small>{complete ? 'Completado' : tip}</small></li>)}</ul>
    <p>{wizard.count} {wizard.count === 1 ? 'serie válida' : 'series válidas'} · {wizard.loads} {wizard.loads === 1 ? 'carga distinta' : 'cargas distintas'}.</p><Notice kind={wizard.ready ? 'success' : 'info'}>{wizard.ready ? 'Recta experimental disponible dentro de las cargas observadas.' : `Modelo sin calibrar · ${whyUncalibrated(wizard)}.`}</Notice>
    <small>Estos pasos habilitan el ajuste; no validan su precisión. Compare con una referencia independiente. Recuperación y RIR estimado siguen sin calibrar.</small></section>;
}

export default function App() {
  // «python iniciar.py --demo» abre la dirección con ?modo=demo: quien pide la demostración ve ya los datos de ejemplo.
  const [mode, setMode] = useState(() => new URLSearchParams(window.location.search).get('modo') === 'demo' ? 'demo' : 'real');
  const [sid, setSid] = useState('');
  const [section, setSection] = useState('Resumen');
  const [snapshot, setSnapshot] = useState(null);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  // El historial guardado no se puede leer: se ofrece recuperarlo desde una copia.
  const [broken, setBroken] = useState(false);
  const [drafts, setDrafts] = useState(readDrafts);
  useEffect(() => {writeDrafts(drafts);}, [drafts]);
  const [work, setWork] = useState({});
  const [savedSet, setSavedSet] = useState(null);
  const [preferences, setPreferences] = useState(readPreferences);
  const navigate = next => {
    setSection(next);
    // Un aviso de éxito pertenece a la pantalla donde se produjo.
    if (next !== section) {setMessage(''); setError('');}
    if (next !== section) document.getElementById('main-content')?.scrollIntoView?.({block: 'start', behavior: 'instant'});
  };
  useEffect(() => {document.title = `${section} · Atleta / Barra`;}, [section]);
  // Al cambiar de sección el foco pasa al título de la nueva: con teclado se sigue desde el contenido, no desde el menú.
  const shownSection = useRef(section);
  useEffect(() => {
    if (shownSection.current === section) return;
    shownSection.current = section;
    document.querySelector('.page-header h1')?.focus({preventScroll: true});
  }, [section]);
  // Un error que queda fuera de la pantalla parece que el botón no hace nada: se lleva a la vista.
  const errorBox = useRef(null);
  useEffect(() => {if (error) errorBox.current?.scrollIntoView?.({block: 'center', behavior: 'smooth'});}, [error]);
  const activeKey = `${mode}:${sid}`;
  const contextRef = useRef(activeKey);
  contextRef.current = activeKey;
  const api = `/api/${mode}`;
  const data = snapshot?.data;
  const session = data?.sessions.find(s => s.id === sid);
  const draft = drafts[activeKey] || blankSeries();
  const workspace = work[activeKey] || {};
  const patchDraft = patch => {setSavedSet(null); setMessage(''); setDrafts(old => ({...old, [activeKey]: {...(old[activeKey] || blankSeries()), ...patch}}));};
  const patchWork = patch => setWork(old => ({...old, [activeKey]: {...old[activeKey], ...patch}}));
  const refresh = useCallback(async (sessionId = sid) => {
    const result = await request(`/api/${mode}/state${sessionId ? `?session_id=${encodeURIComponent(sessionId)}` : ''}`);
    if (contextRef.current === `${mode}:${sid}`) setSnapshot(result);
    if (!sessionId && result.data.sessions.length) setSid(result.data.sessions.at(-1).id);
    return result;
  }, [mode, sid]);
  useEffect(() => {
    const controller = new AbortController();
    request(`${api}/state${sid ? `?session_id=${encodeURIComponent(sid)}` : ''}`, {signal: controller.signal})
      .then(result => {setSnapshot(result); setBroken(false); setError(''); if (!sid && result.data.sessions.length) setSid(result.data.sessions.at(-1).id);})
      .catch(async e => {
        if (e.name === 'AbortError') return;
        setError(e.message);
        // El servidor dice si el historial guardado no se puede leer, sea cual sea el motivo.
        if (e.message.includes('historial local está dañado')) setBroken(true);
        else try {if ((await request(`${api}/recover`)).damaged) setBroken(true);} catch { /* sin servidor no hay nada que recuperar */ }
      });
    return () => controller.abort();
  }, [api, sid]);
  const focusBeforeBusy = useRef(null);
  useEffect(() => {
    // Al bloquear el formulario durante una operación, el navegador retira el foco del control pulsado.
    // Se devuelve a ese control al terminar para no obligar a recorrer la página otra vez con el teclado.
    const element = focusBeforeBusy.current;
    if (busy || !element) return;
    focusBeforeBusy.current = null;
    if (element.isConnected && !element.disabled && (!document.activeElement || document.activeElement === document.body)) element.focus({preventScroll: true});
  }, [busy]);
  useEffect(() => {
    // Las marcas sobre el vídeo viven solo en esta pestaña: se avisa antes de cerrarla o recargarla.
    if (!Object.values(work).some(w => w?.points?.length && !w.used)) return undefined;
    const warn = event => {event.preventDefault(); event.returnValue = '';};
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [work]);
  const run = async (operation, success = '') => {
    if (document.activeElement && document.activeElement !== document.body) focusBeforeBusy.current = document.activeElement;
    setBusy(true); setError(''); setMessage('');
    try {await operation(); if (success) setMessage(success);} catch (e) {setError(e.message);} finally {setBusy(false);}
  };
  const mutate = async (route, payload, method = 'POST') => {
    const result = await request(`${api}/${route}`, {method, body: payload, revision: snapshot.revision});
    await refresh();
    return result;
  };
  const releaseVideo = async () => {
    if (workspace.video) {
      try {await request(`${api}/videos/${workspace.video.token}`, {method: 'DELETE'});} catch (e) {if (!e.message.includes('caducado')) throw e;}
    }
    setWork(old => ({...old, [activeKey]: {}}));
    patchDraft({retain_video: false, ...(draft.source === 'video' ? {source: 'manual', velocities: ''} : {})});
  };
  const switchContext = (newMode, newSid) => {
    // Cambiar de sesión o de modo descarta el vídeo de trabajo y sus marcas: se pide confirmación y se puede cancelar.
    const marks = workspace.used ? 0 : (workspace.points?.length || 0);
    if (marks && !window.confirm(`Si cambias ahora se descartan el vídeo de trabajo y ${marks === 1 ? 'la marca que has puesto' : `las ${marks} marcas que has puesto`}, porque todavía no están guardadas en una serie. ¿Cambiar de todos modos?`)) return undefined;
    return run(async () => {
    await releaseVideo(); setSnapshot(null); setMode(newMode); setSid(newSid); setMessage('');
    });
  };
  const uploadVideo = file => run(async () => {
    if (!sid) throw new Error('Cree una sesión antes de cargar el vídeo.');
    if (file.size > 100*1024*1024) throw new Error('El límite local es 100 MB por vídeo.');
    await releaseVideo();
    const body = new FormData(); body.append('file', file); body.append('session_id', sid);
    const video = await request(`${api}/videos`, {method: 'POST', body});
    patchWork({video, frame: 0, points: [], intervals: [], calibration: {y1: '0', y2: '100', meters: ''}, spatial: false,
      reference: {method: 'measured', description: '', original_timing: false},
      invalid: false, analysis: null, dirty: true, used: false, target: 'bar', cursor: {x: Math.round(video.width/2), y: Math.round(video.height/2)}, visible: true});
  }, 'Vídeo indexado. Sus marcas temporales y fotogramas se reutilizan.');
  const saveSeries = () => run(async () => {
    const saved = await mutate('sets', seriesPayload(draft, sid, workspace));
    setDrafts(old => ({...old, [activeKey]: resetAfterSet(draft)}));
    if (saved.status === 'done' && workspace.video) {
      await releaseVideo();
    }
    setSavedSet({key: activeKey, ...saved});
  }, 'Serie guardada. Revise la recomendación y registre su decisión.');
  const afterDecision = decision => {
    patchDraft({load: decimal(decision.load), rest: String(decision.rest)});
    // El formulario de decisión desaparece: el foco pasa a la carga de la siguiente serie, ya preparada.
    requestAnimationFrame(() => document.querySelector('[aria-label^="Carga aplicada"]')?.focus({preventScroll: true}));
  };
  const applyCommand = command => {
    if (command.patch) {
      if (!session) {setError('Cree y seleccione una sesión antes de preparar una serie.'); return false;}
      patchDraft(command.patch);
    }
    if (command.review || command.tempo) {
      if (!workspace.video) {setError('Carga un vídeo en Análisis de series antes de aplicar un comando de revisión.'); return false;}
      if (command.review) {
        const frame = command.review.frame;
        if (!Number.isSafeInteger(frame) || frame < 0 || frame >= workspace.video.times.length) {setError('Ese fotograma no existe en el vídeo actual. Revisa su número.'); return false;}
        const point = workspace.points.find(p => p.frame === frame);
        patchWork({frame, cursor: point ? {x: point.x, y: point.y} : workspace.cursor, visible: point?.valid ?? true});
      }
      if (command.tempo) patchWork({tempo: {...workspace.tempo, ...command.tempo}});
    }
    setError(''); navigate(command.section);
    return true;
  };
  const changePreferences = value => {
    setPreferences(value);
    try {localStorage.setItem('gemelo-interface', JSON.stringify(value));} catch {setMessage('Preferencias aplicadas en memoria. Este navegador no permite recordarlas.');}
  };

  return <div className={`app-shell${preferences.largeText ? ' large-text' : ''}${preferences.highContrast ? ' high-contrast' : ''}`}><a className="skip-link" href="#main-content">Saltar al contenido principal</a><aside className="app-sidebar">
    <div className="brand"><span className="brand-mark" aria-hidden="true">a/b</span><div><strong>Atleta / Barra</strong><small>Cuaderno de entrenamiento</small></div></div>
    <nav aria-label="Navegación principal">{sections.map((name, index) => <div key={name} className="nav-item">{[0, 2, 4].includes(index) && <p className="nav-group">{index === 0 ? 'Inicio y evaluación' : index === 2 ? 'Entrenamiento' : 'Modelo y seguimiento'}</p>}<button className={section === name ? 'active' : ''} aria-current={section === name ? 'page' : undefined} onClick={() => navigate(name)}><Icon name={sectionIcons[index]}/><span>{name}</span></button></div>)}</nav>
    <div className="sidebar-context">{data && <Select label="Sesión seleccionada" value={sid} disabled={busy} onChange={value => switchContext(mode, value)}>{!data.sessions.length && <option value="">Sin sesión</option>}{data.sessions.map(s => <option key={s.id} value={s.id}>{dateLabel(s.date)} · {sessionName(s)} · {s.context}</option>)}</Select>}
    <Check label="Modo demostración · datos sintéticos" checked={mode === 'demo'} disabled={busy} onChange={on => switchContext(on ? 'demo' : 'real', '')}/></div>
    <p className="local-note"><Icon name="shield" size={16}/><span>Procesamiento local<br/>Tus vídeos se quedan en este equipo</span></p>
  </aside><main id="main-content" tabIndex="-1">
    <header className="page-header"><div><p className="eyebrow">ENTRENAMIENTO / {section === 'Evaluar sentadilla' ? 'PROFUNDIDAD' : 'CUADERNO'}</p><h1 tabIndex={-1}>{section}</h1><p className="section-description">{section === 'Evaluar sentadilla' ? 'Una repetición. Una ayuda para localizar y revisar su punto más bajo.' : sectionDescriptions[section]}</p></div><span className={`badge ${mode === 'demo' ? 'demo-badge' : ''}`}><span className="status-dot" aria-hidden="true"/>{mode === 'demo' ? 'Demostración' : 'Registro real'}</span></header>
    <div className="workspace-tools" role="group" aria-label="Herramientas de interacción"><InteractionPreferences value={preferences} change={changePreferences}/>
    <Commands key={activeKey} context={activeKey} disabled={busy || !data} apply={applyCommand}
      assistant={{session, last: data?.sets.filter(r => r.session_id === sid && r.status === 'done').at(-1), recommendation: snapshot?.recommendation, model: snapshot?.model, wizard: snapshot?.wizard}}/></div>
    {mode === 'demo' && <Notice kind="warning">DEMOSTRACIÓN · Todos los registros de este espacio son sintéticos y están excluidos de la calibración y validación reales.</Notice>}
    {error && <div role="alert" ref={errorBox} className="notice danger">{error}{/ha cambiado|servidor|conexión|Failed|fetch/i.test(error) && <button onClick={() => run(() => refresh())} disabled={busy}>Actualizar datos</button>}</div>}
    {message && <div role="status" className="notice success">{message}</div>}
    {busy && <div role="status" className="loading">Procesando en este equipo…</div>}
    {!data ? (broken ? <Recover api={api} mode={mode} run={run} done={async () => {await refresh(); setBroken(false);}}/> : <Notice>Conectando con el servidor local…</Notice>) : <fieldset className="content-fieldset" disabled={busy} aria-busy={busy}>
      {section === 'Evaluar sentadilla' && <DepthReview/>}
      {section === 'Resumen' && <><div className="metrics"><Metric label="Estado del bucle">{data.decisions.length ? 'Registrando decisiones y resultados' : data.sets.some(s => s.status === 'done') ? 'Solo monitorizando' : 'Sin calibrar'}</Metric><Metric label="Modelo de la sesión">{snapshot.model?.calibrated ? fitLabel(snapshot.model) : 'Modelo sin calibrar'}</Metric><Metric label="Sesiones registradas">{number(data.sessions.length, 0)}</Metric></div>
        <section className="session-intro"><h2>{data.athlete.name ? `Sesión de ${data.athlete.name}` : session ? 'Continúa tu sesión' : 'Prepara tu primera sesión'}</h2><p>{session ? `${dateLabel(session.date)} · ${sessionName(session)} · ${session.context}` : 'Guarda tu perfil y crea una sesión para empezar.'}</p>
          <div className="actions"><button className="primary" onClick={() => navigate('Sesión actual')}>Registrar una serie</button><button onClick={() => navigate('Evaluar sentadilla')}>Evaluar una sentadilla</button><button disabled={!session} aria-describedby={session ? undefined : 'video-needs-session'} onClick={() => navigate('Análisis de series')}>Revisar un vídeo</button></div>
          {!session && <small id="video-needs-session">Para revisar un vídeo necesitas antes una sesión: créala en «Sesión actual».</small>}</section>
        {mode === 'real' && !data.sessions.length && <section className="card first-steps" aria-label="Primeros pasos"><h2>Primeros pasos</h2>
          <ol><li>Escribe tu nombre o un alias un poco más abajo y guarda el perfil.</li>
            <li>Entra en «Sesión actual», crea la sesión de hoy y apunta tu primera serie: cuánto peso, cuántas repeticiones y cómo te ha ido.</li>
            <li>Si has grabado la serie de lado con el móvil, cárgala en «Análisis de series» para medir la velocidad de la barra.</li>
            <li>Cuando tengas seis series medidas con tres pesos distintos, «Gemelo digital» empezará a proponerte la carga de la siguiente serie. La decisión es siempre tuya.</li></ol>
          <p>¿Prefieres mirar antes de apuntar nada? Abre un cuaderno de ejemplo con datos inventados, separado del tuyo. Para volver, desmarca «Modo demostración» en el menú.</p>
          <div className="actions"><button onClick={() => switchContext('demo', '')}>Probar con datos de ejemplo</button></div></section>}
        <p className="workflow-explanation">Observa → asimila → predice → actúa: registra una serie, incorpora las mediciones válidas y compara opciones. Guarda tu decisión; la siguiente serie permitirá comprobar la predicción.</p>
        <div className="grid"><Profile key={`${mode}:${data.athlete.name}`} athlete={data.athlete} save={payload => run(() => {if (!payload.name.trim()) throw new Error('Escribe un nombre o alias antes de guardar el perfil.'); return mutate('profile', {...payload, weight: parseNumber(payload.weight, 'Masa corporal', {min: 1, max: 500})}, 'PUT');}, 'Perfil guardado.')}/><Wizard wizard={snapshot.wizard}/></div>
        <details className="card glossary"><summary>Qué significa cada término</summary><dl>
          <dt>Sesión</dt><dd>Un día de entrenamiento de un ejercicio. Dentro de ella apuntas las series.</dd>
          <dt>Serie</dt><dd>Un bloque de repeticiones seguidas con el mismo peso.</dd>
          <dt>Grupo comparable</dt><dd>Sesiones hechas con la misma técnica y el mismo material. Solo se comparan entre sí; si cambias de calzado, de barra o de técnica, abre un grupo nuevo.</dd>
          <dt>RPE</dt><dd>Lo dura que te ha parecido la serie, del 1 al 10. Un 10 es no poder hacer ni una repetición más.</dd>
          <dt>RIR</dt><dd>Repeticiones que crees que te quedaban en reserva al terminar la serie.</dd>
          <dt>Velocidad media</dt><dd>Lo rápido que sube la barra en cada repetición, en metros por segundo. Con el mismo peso, una subida más lenta suele indicar más fatiga.</dd>
          <dt>Pérdida de velocidad</dt><dd>Cuánto más lenta es la última repetición respecto a la más rápida de la serie.</dd>
          <dt>Modelo calibrado</dt><dd>Con seis series medidas y tres pesos distintos, la aplicación traza tu relación entre peso y velocidad y la usa para proponer la siguiente carga. Que esté calibrado no significa que acierte: junto al modelo verás cuánto se parecen tus series a esa recta.</dd>
          <dt>Experimental</dt><dd>Una estimación que puede fallar. Sirve para revisar tu vídeo con más criterio, no para dar un levantamiento por válido.</dd></dl></details>
        <Complementary run={run} weight={data.athlete.weight}/></>}
      {section === 'Sesión actual' && <><h2>Sesiones y series</h2><NewSession startOpen={!data.sessions.length} exercises={snapshot.exercises || {Sentadilla: snapshot.variants}} create={payload => run(async () => {if (data.sessions.some(s => s.date === payload.date && (s.exercise || 'Sentadilla') === payload.exercise && s.variant === payload.variant && s.context.trim() === payload.context.trim())) throw new Error('Ya existe una sesión igual (misma fecha, ejercicio, variante y grupo). Elígela en «Sesión seleccionada» o cambia el grupo.'); const s = await mutate('sessions', payload); setSid(s.id); requestAnimationFrame(() => document.querySelector('[aria-label^="Carga aplicada"]')?.focus());}, 'Sesión creada.')}/>
        {session ? <><p className="context">{dateLabel(session.date)} · {sessionName(session)} · {session.context}</p>{session.notes && <p>{session.notes}</p>}
          <SeriesForm draft={draft} patch={patchDraft} workspace={workspace} saved={savedSet?.key === activeKey ? savedSet : null} records={data.sets.filter(r => r.session_id === sid)}
            save={saveSeries} onInvalid={() => {setMessage(''); setError('');}} upload={uploadVideo} release={() => run(releaseVideo)} analyse={() => navigate('Análisis de series')}/>
          <Recommendation snapshot={snapshot} sid={sid} run={run} mutate={mutate} onDecision={afterDecision}/>
          <SeriesTable records={data.sets.filter(r => r.session_id === sid)}/></> : <Notice>Cree una sesión para registrar series.{!data.sessions.length && ' Rellene el formulario de arriba: fecha, ejercicio y variante. El grupo «Habitual» sirve para empezar.'}</Notice>}</>}
      {section === 'Análisis de series' && <><h2>Análisis de vídeo lateral</h2>{session ? <VideoAnalysis key={workspace.video?.token || 'sin-video'} api={api} workspace={workspace} patch={patchWork} upload={uploadVideo} release={() => run(releaseVideo)} run={run} guided={preferences.guided} exercise={exerciseOf(session)}
        back={() => navigate('Sesión actual')} confirm={() => {patchDraft({source: 'video', reps: String(workspace.analysis.result.velocities.length), quality: 'valid'}); navigate('Sesión actual'); setMessage('Medición revisada preparada. Complete los datos y guarde la serie.');}}/> : <Notice>Cree y seleccione una sesión primero.</Notice>}</>}
      {section === 'Gemelo digital' && <Model snapshot={snapshot} session={session} run={run} mutate={mutate}/>}
      {section === 'Simulación de escenarios' && <><Scenarios scenarios={snapshot.scenarios}/><Recommendation snapshot={snapshot} sid={sid} run={run} mutate={mutate} onDecision={afterDecision}/></>}
      {section === 'Historial y validación' && <History key={mode} snapshot={snapshot} sid={sid} api={api} run={run} mutate={mutate} onImport={() => {setSid(''); setDrafts({}); setWork({});}}/>}
    </fieldset>}
    <footer><span>Atleta / Barra <span aria-hidden="true">·</span> Prototipo académico</span><details><summary>Alcance de la aplicación</summary><p>La decisión final pertenece al atleta o entrenador. Prototipo experimental: no es una herramienta médica ni garantiza seguridad o prevención de lesiones.</p><p>Cálculo local e interpretable · español de España.</p></details></footer>
  </main></div>;
}

function Profile({athlete, save}) {
  const [profile, setProfile] = useState({...athlete, weight: decimal(athlete.weight), notes: athlete.notes || ''});
  const patch = value => setProfile(old => ({...old, ...value}));
  return <form className="card" onSubmit={e => {e.preventDefault(); save(profile);}}><h2>Perfil individual</h2>
    <Field label="Nombre o alias del atleta" value={profile.name} onChange={name => patch({name})} maxLength={120}/>
    <Field label="Masa corporal (kg)" value={profile.weight} onChange={weight => patch({weight})} inputMode="decimal" required/>
    <Notes label="Notas del perfil" value={profile.notes} onChange={notes => patch({notes})}/><button className="primary">Guardar perfil individual</button></form>;
}
function NewSession({exercises, create, startOpen = false}) {
  const names = Object.keys(exercises);
  const [draft, setDraft] = useState({date: today(), exercise: names[0], variant: exercises[names[0]][0], context: 'Habitual', notes: ''});
  const patch = value => setDraft(old => ({...old, ...value}));
  return <details className="card" open={startOpen}><summary>Crear sesión</summary><form onSubmit={e => {e.preventDefault(); create(draft);}}>
    <div className="grid three"><Field label="Fecha de la sesión" type="date" value={draft.date} onChange={date => patch({date})} required/>
      <Select label="Ejercicio" value={draft.exercise} onChange={exercise => patch({exercise, variant: exercises[exercise][0]})}>{names.map(v => <option key={v}>{v}</option>)}</Select>
      <Select label="Variante" value={draft.variant} onChange={variant => patch({variant})}>{exercises[draft.exercise].map(v => <option key={v}>{v}</option>)}</Select></div>
    {draft.exercise !== 'Sentadilla' && <small>El registro, el modelo carga-velocidad y la medición de la barra funcionan con este ejercicio. La evaluación de profundidad y la webcam son solo para sentadilla; la postura de este ejercicio se valora en «Evaluar sentadilla», pestaña «Press banca y peso muerto».</small>}
    <Field label="Grupo de técnica y equipamiento comparable" value={draft.context} onChange={context => patch({context})} required help="Abra un nuevo grupo si cambia la técnica o el equipamiento."/>
    <Notes value={draft.notes} onChange={notes => patch({notes})}/><button className="primary">Crear sesión</button></form></details>;
}
// Etiqueta del error de validación → comienzo de la etiqueta del campo que lo corrige.
const FIELD_OF_ERROR = {Carga: 'Carga aplicada', Repeticiones: 'Repeticiones', Descanso: 'Descanso realmente aplicado', RPE: 'RPE', RIR: 'RIR', Velocidad: 'Velocidades concéntricas'};
export function SeriesForm({draft, patch, workspace, records, save, upload, release, analyse, saved, onInvalid}) {
  const plans = records.filter(r => r.status === 'planned' && !r.completed_by);
  const [problem, setProblem] = useState('');
  const set = name => value => {setProblem(''); patch({[name]: value});};
  // El aviso se pinta en el campo que lo causa; si no corresponde a ninguno, junto al botón.
  const problemField = FIELD_OF_ERROR[problem.split(':')[0]];
  const at = start => problemField === start ? problem : '';
  const form = useRef(null);
  // Se comprueba antes de enviar: el aviso sale junto al botón y el foco va al campo que hay que corregir.
  const submit = () => {
    try {seriesPayload(draft, '', workspace);} catch (e) {
      setProblem(e.message); onInvalid?.();
      const label = FIELD_OF_ERROR[e.message.split(':')[0]];
      const field = label && [...(form.current?.querySelectorAll('input') || [])].find(input => input.getAttribute('aria-label')?.startsWith(label));
      field?.focus(); field?.scrollIntoView?.({block: 'center'});
      return;
    }
    setProblem(''); save();
  };
  return <section className="card"><h2>Registro de la serie</h2><p>RPE: percepción del esfuerzo de 1 a 10. RIR: repeticiones en reserva declaradas. Ambos son opcionales.</p>
    <Select label="Realizar una serie planificada (opcional)" value={draft.plan_id} onChange={id => {const p = plans.find(r => r.id === id); patch({plan_id: id, ...(p ? {load: decimal(p.load), reps: String(p.reps), rest: String(p.rest), status: 'done'} : {})});}}>
      <option value="">Nueva serie</option>{plans.map(p => <option key={p.id} value={p.id}>{number(p.load, 1)} kg × {p.reps}</option>)}</Select>
    {workspace.video ? <Notice><strong>{workspace.video.name}</strong> · disponible para analizar o conservar al guardar. <button onClick={release}>Cambiar vídeo y liberar la caché</button></Notice> : <Upload label="Vídeo lateral opcional de esta serie" accept="video/mp4,video/quicktime,video/x-msvideo,.mp4,.mov,.avi" onFile={upload}/>}
    {workspace.analysis?.analysis_id && !workspace.dirty && draft.source === 'video' ? <ReviewState current={1} note={`Vídeo revisado: ${workspace.analysis.result.velocities.length} ${workspace.analysis.result.velocities.length === 1 ? 'repetición preparada' : 'repeticiones preparadas'}. Completa la carga, el descanso y el esfuerzo y pulsa «Guardar serie» para que pase al historial.`}/>
      : saved ? <ReviewState current={2} label="Estado de la serie" note={`${number(saved.load, 1)} kg × ${saved.reps} ${saved.status === 'planned' ? 'queda planificada' : 'queda registrada'}${!saved.velocities?.length ? ', sin medición de velocidad' : saved.source === 'device' ? ' con la medición del dispositivo' : saved.source === 'video' ? ' con su medición de vídeo' : saved.source === 'synthetic' ? ' con velocidades de demostración' : ' con su medición de velocidad'}. El formulario de abajo ya es un borrador nuevo.`}/> : null}
    <form ref={form} onSubmit={e => {e.preventDefault(); submit();}}>
      <Select label="Estado de la serie" value={draft.status} onChange={set('status')}><option value="done">Realizada</option><option value="planned">Planificada</option></Select>
      <div className="grid three"><Field label="Carga aplicada (kg)" value={draft.load} onChange={set('load')} inputMode="decimal" required error={at('Carga aplicada')}/>
        <Field label="Repeticiones" value={draft.reps} onChange={set('reps')} inputMode="numeric" required error={at('Repeticiones')}/>
        <Field label="Descanso realmente aplicado antes de esta serie (segundos)" value={draft.rest} onChange={set('rest')} inputMode="numeric" required error={at('Descanso realmente aplicado')}/></div>
      <div className="grid"><Field label="RPE declarado (opcional)" value={draft.rpe} onChange={set('rpe')} inputMode="decimal" error={at('RPE')} help="De 1 a 10. Déjelo vacío si no se registra."/>
        <Field label="RIR declarado (opcional)" value={draft.rir} onChange={set('rir')} inputMode="numeric" error={at('RIR')} help="De 0 a 10. No se estima automáticamente."/></div>
      <Check label="Dolor declarado" checked={draft.pain} onChange={set('pain')}/><Field label="Incidencia técnica relevante (vacío si no existe)" value={draft.incident} onChange={set('incident')}/>
      <Notes label="Notas de la serie" value={draft.notes} onChange={set('notes')}/>
      <Select label="Procedencia de velocidad" value={draft.source} onChange={set('source')}><option value="manual">Sin medición</option><option value="device">Dispositivo independiente</option><option value="video">Análisis de vídeo revisado</option></Select>
      {draft.source === 'device' && <><Field label="Dispositivo y protocolo de medición" value={draft.device} onChange={set('device')} required/><Field label="Velocidades concéntricas por repetición (m/s)" value={draft.velocities} onChange={set('velocities')} error={at('Velocidades concéntricas')} help="Una por repetición, separadas por punto y coma. Ejemplo: 0,60;0,56;0,52"/></>}
      {draft.source === 'video' && <p>Velocidades revisadas: {workspace.analysis?.result.velocities.map(v => number(v, 3)).join('; ') || 'Primero analice y confirme el vídeo.'}</p>}
      <Select label="Calidad del dato" value={draft.quality} onChange={set('quality')}><option value="valid">Válido y revisado</option><option value="invalid">Inválido o seguimiento deficiente</option></Select>
      <Check label="Conservar el vídeo adjunto en este equipo" checked={draft.retain_video} onChange={set('retain_video')} disabled={!workspace.video}/>
      <small>El vídeo se guarda solo con su elección. El JSON exportado contiene anotaciones y huella, sin multimedia.</small>
      {problem && !problemField && <div role="alert" className="notice danger">{problem}</div>}
      <small>Una serie guardada no se puede borrar desde la aplicación: revisa los datos antes de guardar. Si te equivocas, guarda la correcta y anótalo en las notas.</small><div className="actions"><button className="primary" type="submit">Guardar serie</button><button type="button" onClick={analyse}>Analizar el vídeo de esta serie</button></div>
    </form></section>;
}
// Tabla de series. En «Sesión actual» recibe solo las de esa sesión. En el historial recibe todas y la lista
// de sesiones: entonces añade una columna que dice a qué sesión pertenece cada una y numera dentro de ella.
function SeriesTable({records, sessions}) {
  const order = {};
  const label = r => {const s = sessions.find(item => item.id === r.session_id); return s ? `${dateLabel(s.date)} · ${sessionName(s)}` : 'Sesión no disponible';};
  return <section className="card"><h2>{sessions ? 'Series de todas las sesiones' : 'Series de la sesión'}</h2>{sessions && <p>Aquí aparecen las series de todas las sesiones guardadas; la primera columna indica a cuál pertenece cada una.</p>}
    <Table headers={[...(sessions ? ['Sesión'] : []), 'Serie', 'Estado', 'Carga (kg)', 'Repeticiones', 'Descanso (segundos)', 'Velocidad media (m/s)', 'Procedencia', 'Calidad', 'Revisión humana']}
    rows={records.map((r, i) => [...(sessions ? [label(r)] : []), sessions ? (order[r.session_id] = (order[r.session_id] || 0)+1) : i+1, r.status === 'done' ? 'Realizada' : r.completed_by ? 'Planificada · ya realizada' : 'Planificada', number(r.load, 1), r.reps, r.rest,
      r.velocities?.length ? number(r.velocities.reduce((a, b) => a+b, 0)/r.velocities.length, 3) : 'Sin medición', sourceLabels[r.source], r.quality === 'valid' ? 'Válida' : 'Inválida · excluida', r.pain || r.incident ? 'Dolor o incidencia' : 'Sin incidencias declaradas'])}/></section>;
}
function Recommendation({snapshot, sid, run, mutate, onDecision}) {
  const records = snapshot.data.sets.filter(r => r.session_id === sid && r.status === 'done');
  const latest = records.at(-1);
  if (!latest || !snapshot.recommendation) return <Notice>Registre una serie realizada para evaluar la siguiente decisión.</Notice>;
  const existing = snapshot.data.decisions.find(d => d.after_set === latest.id);
  return <section className="card recommendation"><h2>Recomendación para la siguiente serie</h2><p className="context">Se refiere a tu última serie realizada: {setLabel(latest)}.</p><h3>{snapshot.recommendation.action}</h3>
    {snapshot.recommendation.load != null && <p>Carga propuesta: <strong>{number(snapshot.recommendation.load, 1)} kg</strong> · descanso propuesto: <strong>{snapshot.recommendation.rest} segundos</strong></p>}
    <ul>{snapshot.recommendation.reasons.map(r => <li key={r}>{r}</li>)}</ul>{snapshot.recommendation.model?.calibrated && <p className="fit-note">{fitLabel(snapshot.recommendation.model)}.</p>}{snapshot.recommendation.limitations.map(l => <small key={l}>{l}</small>)}
    {existing ? <Notice kind="success">Decisión registrada: {existing.action} · {number(existing.load, 1)} kg · {existing.rest} segundos. {existing.outcome_id ? 'Resultado enlazado.' : 'Pendiente de la siguiente serie.'}{existing.retrospective && ' Apuntada después del día de la sesión: se guarda como reconstrucción y no cuenta como predicción previa.'}</Notice>
      : <DecisionForm key={`${latest.id}:${snapshot.revision}`} latest={latest} recommendation={snapshot.recommendation} save={payload => run(async () => {const decision = await mutate('decisions', payload); onDecision(decision);}, 'Decisión registrada. La siguiente carga y descanso están preparados y siguen siendo editables.')}/>}
  </section>;
}
function DecisionForm({latest, recommendation, save}) {
  const [action, setAction] = useState(recommendation.load == null ? 'Modificar' : 'Aceptar');
  const [load, setLoad] = useState(decimal(recommendation.load ?? latest.load));
  const [rest, setRest] = useState(String(recommendation.rest ?? 180));
  const [note, setNote] = useState('');
  const [error, setError] = useState('');
  // Aceptar es aplicar la propuesta tal cual: sus valores se muestran fijos y lo escrito para otra opción no estorba.
  const fixed = action === 'Aceptar' && recommendation.load != null;
  const shownLoad = fixed ? decimal(recommendation.load) : load, shownRest = fixed ? String(recommendation.rest ?? 180) : rest;
  return <form onSubmit={e => {e.preventDefault(); try {setError(''); save({after_set: latest.id, model_version: recommendation.model.version, action,
    load: parseNumber(shownLoad, 'Carga decidida', {max: 1000}), rest: parseNumber(shownRest, 'Descanso decidido', {max: 3600, integer: true}), note});} catch (e) {setError(e.message);}}}>
    <Select label="Decisión del atleta o entrenador" value={action} onChange={setAction}>{['Aceptar', 'Modificar', 'Rechazar'].map(a => <option key={a}>{a}</option>)}</Select>
    <div className="grid"><Field label="Carga decidida (kg)" value={shownLoad} onChange={setLoad} inputMode="decimal" readOnly={fixed}/><Field label="Descanso decidido (segundos)" value={shownRest} onChange={setRest} inputMode="numeric" readOnly={fixed}/></div>
    {fixed && <small>Al aceptar se aplican la carga y el descanso propuestos. Para usar otros, elige «Modificar».</small>}
    {action === 'Rechazar' && <small>Al rechazar la propuesta, deja apuntados aquí la carga y el descanso que vas a usar en su lugar.</small>}<Field label="Motivo de la decisión" value={note} onChange={setNote}/>{error && <div role="alert" className="notice danger">{error}</div>}<button className="primary">Registrar decisión</button></form>;
}

export function VideoAnalysis({api, workspace: w, patch, upload, release, run, back, confirm, guided = true, exercise = 'Sentadilla'}) {
  const phases = phaseLabels(exercise);
  const [interval, setInterval] = useState({start: '', bottom: '', end: ''});
  const [mediaError, setMediaError] = useState(false);
  const [loadedFrame, setLoadedFrame] = useState('');
  const [failedFrame, setFailedFrame] = useState('');
  const edit = values => patch({...values, dirty: true, analysis: null, reviewed: false});
  const video = w.video;
  const frameKey = `${video?.token}:${w.frame}`;
  const frameReady = loadedFrame === frameKey;
  const position = w.cursor || {x: 0, y: 0};
  const target = w.target || 'bar';
  const reference = w.reference || {method: 'measured', description: '', original_timing: false};
  const place = point => target === 'bar' ? patch({cursor: point}) : edit({calibration: {...w.calibration, [target === 'top' ? 'y1' : 'y2']: String(point.y)}});
  const cursor = target === 'bar' ? {x: Number(position.x) || 0, y: Number(position.y) || 0} : {x: Math.round((video?.width || 0)/2), y: Number(w.calibration?.[target === 'top' ? 'y1' : 'y2'] || 0)};
  const savePoint = () => run(async () => {
    if (!frameReady) throw new Error('Espere a que se cargue el fotograma elegido antes de marcarlo.');
    const x = parseNumber(position.x, 'X', {max: video.width-1, integer: true});
    const y = parseNumber(position.y, 'Y', {max: video.height-1, integer: true});
    edit({points: [...w.points.filter(p => p.frame !== w.frame), {frame: w.frame, x, y, valid: w.visible}].sort((a, b) => a.frame-b.frame)});
  });
  const calculate = () => run(async () => {
    if (reference.method === 'assumed') throw new Error('Una escala supuesta no permite registrar una velocidad medida. Confirme una longitud o una ficha del modelo exacto.');
    if (!reference.description.trim()) throw new Error('Rellene «Detalle de la referencia»: qué objeto es y cómo conoce su longitud.');
    if (!reference.original_timing) throw new Error('Confirme que el vídeo conserva el tiempo original, sin cámara lenta ni aceleración.');
    const payload = {points: w.points, intervals: w.intervals, calibration: {y1: parseNumber(w.calibration.y1, 'Extremo superior'),
      y2: parseNumber(w.calibration.y2, 'Extremo inferior'), meters: parseNumber(w.calibration.meters, 'Longitud conocida', {min: .01, max: 20})}, spatial_confirmed: w.spatial, invalid: w.invalid, reference};
    const analysis = await request(`${api}/videos/${video.token}/analysis`, {method: 'POST', body: payload});
    patch({analysis, dirty: false});
  }, 'Resultados calculados. Revise trayectoria, intervalos y repeticiones antes de confirmar.');
  const onFrame = frame => {
    const point = w.points.find(p => p.frame === frame);
    patch({frame, cursor: point ? {x: point.x, y: point.y} : position, visible: point?.valid ?? true});
  };
  return <><p>Anotación manual y seguimiento visual asistido revisable. Cámara fija, barra visible y referencia vertical medida en el mismo plano. No se infieren ángulos ni profundidad.</p><div className="actions"><button onClick={back}>Volver al registro de la serie</button>{video && <button onClick={release}>Cambiar vídeo y liberar la caché</button>}</div>
    {exercise !== 'Sentadilla' ? <Notice kind="warning"><strong>{exercise}: solo se mide la barra.</strong> {phases.concentricFirst ? 'La barra sube primero: marque el inicio de la subida, el bloqueo y un punto posterior. La velocidad se calcula del inicio al bloqueo.' : 'Marque el inicio de la bajada, el contacto con el pecho y el final de la subida. La velocidad se calcula del pecho al final.'} Bajo el ritmo verá las señales de la referencia IPF que se leen en la trayectoria (pausa, bajadas de la barra y bloqueo mantenido). La postura se valora en «Evaluar sentadilla», pestaña «Press banca y peso muerto». La decisión sobre la validez sigue siendo humana.</Notice> : <Notice kind="warning"><strong>Validez de la sentadilla: revisión humana necesaria.</strong> El clasificador anterior está bloqueado por incompatibilidad de entradas. La versión experimental analiza el lado visible del cuerpo y sigue pendiente de validación con atletas independientes; todavía no emite juicios automáticos desde esta pantalla. Medir la velocidad de la barra no confirma profundidad ni validez en competición. Para revisar profundidad, el pliegue de cadera y la parte superior de la rodilla deben verse de lado.</Notice>}
    {guided && <ReviewGuide workspace={w}/>}
    <details className="card"><summary>Cómo grabar con el móvil y preparar la referencia</summary>
      <ol><li>Apoye el móvil en un soporte estable, fuera del recorrido. No hace falta un trípode.</li>
        <li>Grabe de lado, perpendicular al extremo de la barra, con todo su recorrido visible y buena iluminación.</li>
        <li>No mueva la cámara ni cambie el zoom. Use vídeo normal y conserve el archivo original, sin cortes ni cámara lenta.</li>
        <li>Mida una referencia vertical en el plano de la barra, o identifique marca, modelo y peso del disco y su ficha de dimensiones. Una pared al fondo no sirve como escala en ese plano.</li>
        <li>Revise la visibilidad de la barra durante toda la repetición. Si hay movimiento de cámara u oclusiones, marque el vídeo como inválido.</li></ol>
      <Notice>El diámetro máximo de un reglamento y una marca sin modelo exacto no confirman la medida del disco. Sin referencia confirmada puede revisar la trayectoria en píxeles, pero no registrar velocidades en m/s.</Notice>
    </details>
    <div id="review-video" tabIndex="-1"/>{!video ? <Upload label="Cargar vídeo lateral (máximo 100 MB)" accept=".mp4,.mov,.avi" onFile={upload}/> : <>
      <Notice>{video.name} · {video.times.length} fotogramas · marcas temporales indexadas una vez. Caché privada de hasta 32 MiB. Los códecs sin búsqueda exacta pueden requerir lectura secuencial.</Notice>
      <details className="card"><summary>Reproducir vídeo original (opcional)</summary><video key={video.token} src={`${api}/videos/${video.token}/media`} controls preload="none" onError={() => setMediaError(true)}/>{mediaError && <Notice>El navegador no reproduce este códec. Puede revisar los fotogramas decodificados abajo; no se altera la temporización.</Notice>}</details>
      <section className="card" id="review-points" tabIndex="-1"><h3>Marcar barra y referencia</h3><label className="field"><span>Fotograma a revisar: {w.frame} · {number(video.times[w.frame], 3)} segundos</span><input type="range" min="0" max={video.times.length-1} value={w.frame} aria-valuetext={`Fotograma ${w.frame}, ${number(video.times[w.frame], 3)} segundos`} onChange={e => onFrame(Number(e.target.value))}/></label>
        <div className="actions"><button onClick={() => onFrame(Math.max(0, w.frame-1))}>Fotograma anterior</button><button onClick={() => onFrame(Math.min(video.times.length-1, w.frame+1))}>Fotograma siguiente</button></div>
        <Select label="Qué desea marcar con un clic" value={target} onChange={target => patch({target})}><option value="bar">Centro de la barra</option><option value="top">Referencia: extremo superior</option><option value="bottom">Referencia: extremo inferior</option></Select>
        <p>Haga clic sobre la imagen. Flechas: 1 píxel; Mayús + flechas: 10 píxeles. Intro guarda el punto de barra.</p>
        {failedFrame === frameKey ? <Notice kind="danger">No se pudo cargar este fotograma. El vídeo puede haber caducado o el decodificador haber rechazado la búsqueda. Vuelva a cargarlo antes de medir.</Notice> : !frameReady && <Notice>Decodificando el fotograma elegido… Espere antes de marcar.</Notice>}
        <div className="frame-picker" tabIndex="0" role="group" aria-label="Fotograma interactivo: marque con un clic o ajuste con las flechas" onClick={e => {if (frameReady) place(coordinates(e.clientX, e.clientY, e.currentTarget.getBoundingClientRect(), video.width, video.height));}}
          onKeyDown={e => {if (!frameReady) return; if (e.key === 'Enter' && target === 'bar') {e.preventDefault(); savePoint();} const moves = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}; if (moves[e.key]) {e.preventDefault(); const [dx, dy] = moves[e.key], step = e.shiftKey ? 10 : 1; place({x: Math.max(0, Math.min(video.width-1, Number(cursor.x)+dx*step)), y: Math.max(0, Math.min(video.height-1, Number(cursor.y)+dy*step))});}}}>
          <img key={frameKey} src={`${api}/videos/${video.token}/frame/${w.frame}`} alt={`Fotograma ${w.frame} del vídeo lateral para revisar la barra`} draggable="false" onLoad={() => {setLoadedFrame(frameKey); setFailedFrame('');}} onError={() => {setFailedFrame(frameKey); setLoadedFrame('');}}/>
          <svg viewBox={`0 0 ${video.width} ${video.height}`} aria-hidden="true"><path d={`M ${cursor.x-12} ${cursor.y} H ${cursor.x+12} M ${cursor.x} ${cursor.y-12} V ${cursor.y+12}`} stroke="#ff4b4b" strokeWidth="2" vectorEffect="non-scaling-stroke"/></svg>
        </div><small aria-live="polite">Coordenadas originales: X {cursor.x}, Y {cursor.y} píxeles. Y aumenta hacia abajo.</small>
        {/* Vista ampliada del punto elegido: en la sesión U03, quien usaba solo teclado no veía dónde caía la marca. */}
        {frameReady && <div className="point-zoom-row"><div className="point-zoom" role="img" aria-label={`Vista ampliada cuatro veces alrededor de X ${cursor.x}, Y ${cursor.y}`}
          style={{backgroundImage: `url(${api}/videos/${video.token}/frame/${w.frame})`, backgroundSize: `${video.width*4}px ${video.height*4}px`, backgroundPosition: `${80-cursor.x*4}px ${80-cursor.y*4}px`}}/>
          <small>Vista ampliada ×4 del punto elegido. La cruz marca dónde quedará el punto; sirve igual si escribes las coordenadas o usas las flechas.</small></div>}
        {target === 'bar' && <><div className="grid"><Field label="Centro de la barra X (píxeles)" value={position.x} onChange={x => patch({cursor: {...position, x}})} inputMode="numeric"/><Field label="Centro de la barra Y (píxeles)" value={position.y} onChange={y => patch({cursor: {...position, y}})} inputMode="numeric"/></div>
          <Check label="Punto visible y fiable" checked={w.visible} onChange={visible => patch({visible})}/><div className="actions"><button disabled={!frameReady} onClick={savePoint}>Guardar o corregir punto</button><button onClick={() => edit({points: w.points.filter(p => p.frame !== w.frame)})}>Eliminar punto de este fotograma</button></div></>}
        <div className="grid three" id="review-calibration" tabIndex="-1"><Field label="Extremo superior de referencia Y (píxeles)" value={w.calibration.y1} onChange={y1 => edit({calibration: {...w.calibration, y1}})}/>
          <Field label="Extremo inferior de referencia Y (píxeles)" value={w.calibration.y2} onChange={y2 => edit({calibration: {...w.calibration, y2}})}/>
          <Field label="Longitud conocida (metros)" value={w.calibration.meters} onChange={meters => edit({calibration: {...w.calibration, meters}})} inputMode="decimal"/></div>
        <Select label="Procedencia de la longitud de referencia" value={reference.method} onChange={method => edit({reference: {...reference, method, description: ''}, spatial: false})}>
          <option value="measured">Medida directamente</option><option value="manufacturer">Ficha del fabricante del modelo exacto</option><option value="assumed">Supuesto sin confirmar · solo revisión en píxeles</option></Select>
        <Field label="Detalle de la referencia" value={reference.description} onChange={description => edit({reference: {...reference, description}})} help="Medida y objeto, o marca, modelo, peso y fuente de la ficha. No se abre ni se envía a terceros."/>
        {reference.method === 'assumed' && <Notice kind="warning">Escala sin verificar. Puede marcar puntos y revisar fases; los cálculos en m/s y el registro como medición quedan bloqueados.</Notice>}
        <Check label="He confirmado la longitud; cámara fija y referencia en el mismo plano que la barra" checked={w.spatial} onChange={spatial => edit({spatial})}/>
        <Check label="El archivo conserva el tiempo original, sin cámara lenta ni aceleración" checked={reference.original_timing} onChange={original_timing => edit({reference: {...reference, original_timing}})}/></section>
      <TrackingAssist key={`tracking-${video.token}`} api={api} video={video} frame={w.frame} cursor={position} ready={frameReady && target === 'bar' && w.visible && !w.used}
        points={w.points} merge={points => edit({points})} inspect={point => patch({frame: point.frame, cursor: {x: point.x, y: point.y}, target: 'bar', visible: true})}/>
      <section className="card" id="review-phases" tabIndex="-1"><h3>Trayectoria y fases por repetición</h3><Trajectory points={w.points} times={video.times}/>
        <details open={w.points.length <= 12}><summary>Puntos anotados ({w.points.length})</summary><Table headers={['Fotograma', 'Tiempo (segundos)', 'X (píxeles)', 'Y (píxeles)', 'Calidad']} rows={w.points.map(p => [p.frame, number(video.times[p.frame], 3), p.x, p.y, p.valid ? 'Visible y fiable' : 'Oclusión o seguimiento deficiente'])}/></details>
        <p>Marque en cada repetición: {phases.start.toLowerCase()}, {phases.bottom.toLowerCase()} y {phases.end.toLowerCase()}. Los puntos intermedios permiten revisar la trayectoria y detectar oclusiones.</p>
        <div className="grid three">{[['start', phases.start], ['bottom', phases.bottom], ['end', phases.end]].map(([key, label]) => <Select key={key} label={label} value={interval[key]} onChange={value => setInterval(old => ({...old, [key]: value}))}><option value="">Seleccione un punto</option>{w.points.map(p => <option key={p.frame} value={p.frame}>{p.frame} · {number(video.times[p.frame], 3)} s</option>)}</Select>)}</div>
        <button onClick={() => run(async () => {if (Object.values(interval).some(v => v === '')) throw new Error(`Seleccione inicio, ${phases.turn.toLowerCase()} y final.`); const chosen = {start: Number(interval.start), bottom: Number(interval.bottom), end: Number(interval.end)}; if (!(chosen.start < chosen.bottom && chosen.bottom < chosen.end)) throw new Error(`El inicio debe ser anterior al ${phases.turn.toLowerCase()} y este al final.`); const clash = w.intervals.findIndex(other => chosen.start < other.end && other.start < chosen.end); if (clash >= 0) throw new Error(`Se solapa con la repetición ${clash+1}. Quítela o elija otros fotogramas.`); edit({intervals: [...w.intervals, chosen].sort((a, b) => a.start - b.start)}); setInterval({start: '', bottom: '', end: ''});})}>Añadir intervalo de repetición</button>
        <Table headers={['Repetición', 'Inicio', phases.turn, 'Final', 'Corrección']} rows={w.intervals.map((i, n) => [n+1, i.start, i.bottom, i.end, <button key={n} onClick={() => {setInterval(Object.fromEntries(Object.entries(i).map(([k, v]) => [k, String(v)]))); edit({intervals: w.intervals.filter((_, index) => index !== n)});}}>Corregir o quitar</button>])}/>
        <Check label="Vídeo inválido: movimiento de cámara, oclusión o seguimiento deficiente" checked={w.invalid} onChange={invalid => edit({invalid})}/><button className="primary" id="review-results" onClick={calculate}>Calcular y revisar resultados</button>
        {!w.analysis && <Notice>Sin calibración espacial y temporal válida no se muestran resultados en m/s.</Notice>}
        {w.analysis && <><Table headers={['Repetición', 'Calidad', 'Velocidad media concéntrica (m/s)', 'Pérdida respecto a la más rápida (%)']} rows={w.analysis.result.rows.map(r => [r.repetition, r.valid ? 'Válida' : r.reason, r.valid ? number(r.velocity, 3) : 'Inválida', r.valid ? number(r.loss, 1) : 'Inválida'])}/>
          <p>Pérdida de la última repetición válida: {number(w.analysis.result.loss, 1)} %.</p><ReviewState current={w.reviewed && !w.dirty ? 1 : 0} note={w.dirty ? 'Has cambiado puntos o fases después de calcular. Vuelve a calcular antes de revisar.' : w.reviewed ? 'Falta guardarla: pulsa «Confirmar revisión y registrar serie» y después «Guardar serie» en la sesión.' : 'Estas velocidades son un cálculo a partir de tus marcas. Compruébalas y marca la casilla de revisión para poder continuar.'}/>
          <Check label="He revisado trayectoria, fases y todas las repeticiones" checked={w.reviewed} onChange={reviewed => patch({reviewed})}/>
          <button className="primary" disabled={!frameReady || !w.reviewed || !w.analysis.analysis_id || w.dirty} onClick={confirm}>Confirmar revisión y registrar serie</button></>}
      </section><TempoReview key={`tempo-${video.token}`} points={w.points} intervals={w.intervals} video={video} originalTiming={reference.original_timing} invalid={w.invalid} settings={w.tempo || {}} onSettings={tempo => patch({tempo})} concentricFirst={phases.concentricFirst}/><IpfBarChecks points={w.points} intervals={w.intervals} video={video} exercise={exercise} ready={!!reference.original_timing && !w.invalid}/></>}
  </>;
}
function Trajectory({points, times}) {
  if (points.length < 2) return <Notice>Añada al menos dos puntos para revisar la trayectoria vertical.</Notice>;
  const ts = points.map(p => times[p.frame]); const ys = points.map(p => p.y);
  const minT = Math.min(...ts), rangeT = Math.max(...ts)-minT || 1, minY = Math.min(...ys), maxY = Math.max(...ys), rangeY = maxY-minY || 1;
  const x = t => 55+(t-minT)/rangeT*650, y = v => 25+(v-minY)/rangeY*180;
  return <figure><svg className="chart" viewBox="0 0 760 260" role="img" aria-label="Trayectoria vertical de la barra en píxeles frente al tiempo real del vídeo">
    <path d="M55 20 V210 H710" stroke="currentColor" fill="none"/><polyline points={points.map(p => `${x(times[p.frame])},${y(p.y)}`).join(' ')} fill="none" stroke="#ff4b4b" strokeWidth="2"/>
    {points.map(p => <circle key={p.frame} cx={x(times[p.frame])} cy={y(p.y)} r="4" fill={p.valid ? '#ff4b4b' : '#f6bc66'}><title>{number(times[p.frame], 3)} segundos · Y {p.y} píxeles · {p.valid ? 'fiable' : 'no fiable'}</title></circle>)}
    <text x="5" y="30">{number(minY, 0)}</text><text x="5" y="205">{number(maxY, 0)}</text><text x="55" y="232">{number(minT, 2)}</text><text x="665" y="232">{number(minT+rangeT, 2)}</text><text x="275" y="255">Tiempo real del vídeo (segundos)</text>
  </svg><figcaption>Y en píxeles aumenta hacia abajo. Los puntos marcados como no fiables invalidan su repetición. La línea une anotaciones; no supone seguimiento automático.</figcaption></figure>;
}

function Model({snapshot, session, run, mutate}) {
  const [threshold, setThreshold] = useState(decimal(snapshot.data.rules.loss));
  const [step, setStep] = useState(String(snapshot.data.rules.step));
  const model = snapshot.model;
  return <><h2>Modelo individual interpretable</h2><Wizard wizard={snapshot.wizard}/>{model ? <>
    <section className="card"><h3>{model.calibrated ? 'Calibrado · experimental' : `Modelo sin calibrar · ${whyUncalibrated(snapshot.wizard)}`}</h3>{model.calibrated && <Notice kind={Number.isFinite(model.r2) && model.r2 < .5 ? 'warning' : 'info'}>{fitLabel(model)}. «Calibrado» significa que hay datos suficientes para trazar una recta; este porcentaje indica cuánto se parecen las series a esa recta. {Number.isFinite(model.r2) && model.r2 < .5 ? 'Con tanta dispersión no se propone aumentar la carga a partir de ella.' : 'Sigue siendo una estimación experimental.'}</Notice>}<p>{sessionName(session)} · {session.context} · {model.count} series válidas</p><small>Versión: {model.version}</small>
      <p>Recta ajustada con velocidad media de cada serie, al menos seis series válidas y tres cargas distintas, con pendiente negativa. Solo interpola dentro del rango medido.</p>
      <Notice kind="warning">No se mezclan ejercicios, variantes ni grupos incompatibles. Dolor, incidencias y datos inválidos se excluyen. Los requisitos de ajuste no equivalen a validación científica.</Notice>
      <Table headers={['Carga (kg)', 'Referencia de velocidad (m/s)', 'Series']} rows={model.references.map(r => [number(r.load, 1), number(r.velocity, 3), r.n])}/>
      {model.calibrated && <p>Velocidad estimada = {number(model.intercept, 4)} + ({number(model.slope, 4)}) × carga en kg</p>}
      {snapshot.recalibrate && <Notice kind="warning">Han transcurrido más de cuatro semanas desde las primeras mediciones comparables. Revise la calibración; abra un nuevo grupo tras cambios de técnica o equipamiento.</Notice>}
      <h3>Indicadores estimados de fatiga</h3>{snapshot.fatigue.length ? <ul>{snapshot.fatigue.map(r => <li key={r}>{r}</li>)}</ul> : <Notice>Datos insuficientes para mostrar indicadores.</Notice>}
      <small>Reglas explícitas; no son un diagnóstico ni una probabilidad de fallo. No se estima RIR.</small></section>
    <form className="card" onSubmit={e => {e.preventDefault(); run(async () => mutate('rules', {loss: parseNumber(threshold, 'Umbral', {min: 5, max: 50}), step: Number(step)}, 'PUT'), 'Reglas guardadas.');}}><h3>Reglas configurables del prototipo</h3>
      <Field label="Umbral de pérdida de velocidad (%)" value={threshold} onChange={setThreshold}/><Select label="Cambio de carga propuesto (kg)" value={step} onChange={setStep}><option value="2.5">2,5 kg</option><option value="5">5 kg</option></Select>
      <p>Reducir si pérdida ≥ umbral, RPE ≥9 o RIR =0. Aumentar solo con modelo calibrado cuya recta explique al menos la mitad de la variación entre series, pérdida &lt;10 %, RPE ≤7 y carga dentro del rango. Paso máximo ±5 kg. Descanso heurístico de 180 o 240 segundos.</p><small>Estos parámetros son experimentales y no garantizan seguridad.</small><button className="primary">Guardar reglas del prototipo</button></form>
  </> : <Notice>Seleccione una sesión para revisar el modelo.</Notice>}</>;
}
function Scenarios({scenarios}) {
  const [explore, setExplore] = useState(false), [gain, setGain] = useState('5');
  const rows = scenarioRows(scenarios, explore, Number(gain));
  return <><h2>¿Qué pasaría si…?</h2><Notice kind="warning">Recuperación sin calibrar. La comparación de descansos utiliza supuestos visibles y es una simulación no validada.</Notice>
    {!scenarios.length ? <Notice>Registre una serie realizada para comparar escenarios.</Notice> : <section className="card"><Check label="Explorar supuesto de recuperación por descanso" checked={explore} onChange={setExplore}/>
      <label className="field"><span>Supuesto: incremento relativo por cada 120 segundos adicionales: {gain} %</span><input type="range" min="0" max="15" value={gain} onChange={e => setGain(e.target.value)}/></label>
      <small>Supuesto lineal: velocidad simulada = velocidad de la recta × [1 + porcentaje × (descanso − 120) / 120]. No ajustado con observaciones.</small>
      <Table headers={['Cambio (kg)', 'Carga (kg)', 'Descanso (segundos)', 'Velocidad prevista por carga (m/s)', 'Diferencia por carga (m/s)', 'Simulación de descanso NO VALIDADA (m/s)']}
        rows={rows.map(r => [number(r.delta, 1), number(r.load, 1), r.rest, number(r.velocity, 3), number(r.difference, 3), explore ? number(r.simulated, 3) : 'No activada'])}/>
      <p>La predicción por carga no incorpora recuperación. Fuera del rango observado no se extrapola. Los supuestos de descanso no se usan para recomendar ni validar.</p></section>}</>;
}

// Pantalla de recuperación: aparece cuando el historial guardado no se puede leer, que es justo cuando el
// importador normal (dentro de «Historial y validación») no está disponible.
function Recover({api, mode, run, done}) {
  const [copy, setCopy] = useState(null), [confirmed, setConfirmed] = useState(false);
  return <section className="card"><h2>Recuperar desde una copia</h2>
    <p>El historial guardado en este equipo no se puede leer. Elige una exportación anterior ({mode === 'demo' ? 'de demostración' : 'de datos reales'}) para sustituirlo. El archivo dañado no se borra: se aparta con otro nombre en la carpeta de datos, por si se puede reparar.</p>
    <Upload label="Elegir una copia exportada (JSON)" accept=".json,application/json" onFile={file => run(async () => {
      setCopy(null); setConfirmed(false);
      if (file.size > IMPORT_LIMIT) throw new Error('El límite del historial es 200 MB.');
      let parsed; try {parsed = JSON.parse(await file.text());} catch {throw new Error('El archivo no contiene un historial JSON válido.');}
      if (!parsed || !Array.isArray(parsed.sessions) || !Array.isArray(parsed.sets) || parsed.mode !== mode) throw new Error('El archivo no es un historial de este modo: los datos reales y los de demostración se importan por separado.');
      setCopy(parsed);})}/>
    {copy && <><Notice>Copia leída: {copy.sessions.length} {copy.sessions.length === 1 ? 'sesión' : 'sesiones'} y {copy.sets.length} {copy.sets.length === 1 ? 'serie' : 'series'}. El servidor la validará antes de recuperarla.</Notice>
      <Check label="He revisado la copia y quiero recuperar el historial desde ella" checked={confirmed} onChange={setConfirmed}/>
      <button className="primary" disabled={!confirmed} onClick={() => run(async () => {await request(`${api}/recover`, {method: 'POST', body: {data: copy, confirmed: true}}); setCopy(null); setConfirmed(false); await done();}, 'Historial recuperado desde la copia. El archivo dañado se ha conservado aparte.')}>Recuperar el historial</button></>}
  </section>;
}
// Una copia exportada por la propia aplicación tiene que poder restaurarse: el límite queda muy por encima
// del tamaño de un historial largo (unas mil series medidas ocupan unos 25 MB).
const IMPORT_LIMIT = 200*1024*1024;
function History({snapshot, sid, api, run, mutate, onImport}) {
  const data = snapshot.data;
  const [imported, setImported] = useState(null), [confirmed, setConfirmed] = useState(false);
  const [selectedVideo, setSelectedVideo] = useState('');
  const [videoError, setVideoError] = useState(false);
  const [group, setGroup] = useState('0');
  const decisions = data.decisions.filter(d => data.sets.find(r => r.id === d.after_set)?.session_id === sid);
  const [selectedLoop, setSelectedLoop] = useState('');
  const loop = decisions.find(d => d.id === selectedLoop) || decisions.at(-1);
  const paired = snapshot.measurement_groups[Number(group)];
  const available = data.sets.filter(r => r.status === 'done' && r.quality === 'valid' && r.evidence?.result?.velocities && !data.comparisons?.some(c => c.set_id === r.id));
  const attached = data.sets.filter(r => r.video_hash);
  return <><h2>Historial, trazabilidad y validación</h2><div className="metrics"><Metric label="Observaciones de predicción válidas">{snapshot.validation.n}</Metric><Metric label="MAE de velocidad (m/s)">{number(snapshot.validation.mae, 3)}</Metric></div>
    <p>Objetivo inicial pendiente de validación: ±0,05 m/s. Solo decisiones previas con resultados válidos y carga/descanso aplicados iguales a los decididos. La siguiente serie no forma parte de su modelo predictivo previo.</p>
    {data.mode === 'demo' && <Notice kind="warning">Las métricas de este espacio son sintéticas; no validan precisión real.</Notice>}
    <section className="card"><h3>Vista del bucle · observa → asimila → predice → actúa</h3>{loop ? <>
      <Select label="Bucle de decisión a revisar" value={loop.id} onChange={setSelectedLoop}>{[...decisions].reverse().map(d => <option key={d.id} value={d.id}>{dateLabel(d.created)} · {d.action} · {number(d.load, 1)} kg</option>)}</Select>
      <div className="loop-grid"><div><h4>1. Observa</h4><p>{number(data.sets.find(r => r.id === loop.after_set).load, 1)} kg</p><small>Serie realizada · {data.mode === 'demo' ? 'simulada' : 'registro real'}</small></div>
        <div><h4>2. Asimila</h4><p>{loop.recommendation.model.count} series comparables</p><small>{loop.recommendation.model.version}</small></div>
        <div><h4>3. Predice</h4><p>{loop.predicted != null ? `${number(loop.predicted, 3)} m/s` : 'Datos insuficientes'}</p><small>Propuesta: {loop.recommendation.action} · carga {number(loop.recommendation.load, 1)} kg</small></div>
        <div><h4>4. Actúa</h4><p>{loop.action} · {number(loop.load, 1)} kg</p><small>{loop.rest} segundos · decisión humana</small></div></div>
      {loop.outcome_id ? <Notice>Aplicado: {number(loop.actual_load, 1)} kg · {loop.actual_rest} segundos. Observado: {loop.observed != null ? `${number(loop.observed, 3)} m/s` : 'sin medición'}. Error absoluto: {loop.predicted != null && loop.observed != null ? `${number(Math.abs(loop.predicted-loop.observed), 3)} m/s` : 'Datos insuficientes'}.
        {(loop.actual_load !== loop.load || loop.actual_rest !== loop.rest) && <p>Lo aplicado difiere de la decisión. Se conserva el resultado y se excluye del MAE prospectivo.</p>}
        {loop.retrospective && <p>Decisión apuntada después del día de la sesión: es una reconstrucción y se excluye del MAE prospectivo.</p>}</Notice> : <Notice>Pendiente: registre la siguiente serie realizada de esta sesión.</Notice>}
    </> : <Notice>Registre una decisión para completar la vista del bucle. No se generan predicciones retrospectivas.</Notice>}</section>
    <section className="card"><h3>Comparar vídeo con referencia independiente</h3><p>Empareje las mismas repeticiones y fases, en el mismo orden. Declare dispositivo, calibración y sincronización. La independencia es una declaración del usuario que requiere revisión.</p>
      {snapshot.measurement_groups.length > 0 && <><Select label="Grupo de referencia: dispositivo y protocolo" value={group} onChange={setGroup}>{snapshot.measurement_groups.map((g, i) => <option key={i} value={i}>{g.device} · {g.protocol}</option>)}</Select>
        {paired && <><div className="metrics"><Metric label="Repeticiones emparejadas">{paired.report.n}</Metric><Metric label="MAE de medición (m/s)">{number(paired.report.mae, 3)}</Metric><Metric label="Sesgo vídeo − referencia (m/s)">{number(paired.report.bias, 3)}</Metric><Metric label="RMSE (m/s)">{number(paired.report.rmse, 3)}</Metric></div>
          <p>{paired.report.sets} series · {paired.report.within_goal} de {paired.report.n} repeticiones dentro de ±0,05 m/s. Las repeticiones de una serie no son muestras independientes. Se agrupa por dispositivo y protocolo.</p>
          <Table headers={['Repetición', 'Vídeo (m/s)', 'Referencia (m/s)', 'Diferencia (m/s)', 'Error absoluto (m/s)']} rows={paired.report.rows.map(r => [r.repetition, number(r.video, 3), number(r.reference, 3), number(r.difference, 3), number(r.absolute_error, 3)])}/></>}
      </>}
      {available.length ? <ComparisonForm key={available.map(r => r.id).join(',')} records={available} save={payload => run(() => mutate('comparisons', payload), 'Referencia guardada.')}/> : <Notice>Guarde una serie completa de vídeo revisado para añadir una comparación. Cada serie se cuenta una vez.</Notice>}</section>
    <section className="card"><h3>Decisiones y resultados</h3><Table headers={['Fecha', 'Recomendación', 'Decisión', 'Carga decidida (kg)', 'Descanso decidido (s)', 'Carga aplicada (kg)', 'Descanso aplicado (s)', 'Predicción (m/s)', 'Resultado (m/s)', 'Versión']}
      rows={data.decisions.map(d => [dateLabel(d.created), d.recommendation.action, d.action, number(d.load, 1), d.rest, number(d.actual_load, 1), d.actual_rest ?? 'Pendiente', number(d.predicted, 3), number(d.observed, 3), d.recommendation.model.version])}/></section>
    <SeriesTable records={data.sets} sessions={data.sessions}/>
    {attached.length > 0 && <section className="card"><h3>Revisar vídeo conservado</h3><Select label="Vídeo adjunto de una serie" value={selectedVideo} onChange={id => {setSelectedVideo(id); setVideoError(false);}}><option value="">Seleccione una serie</option>{attached.map(r => <option key={r.id} value={r.id}>{dateLabel(r.created)} · {number(r.load, 1)} kg</option>)}</Select>
      {selectedVideo && <video src={`${api}/sets/${selectedVideo}/video`} controls preload="none" onError={() => setVideoError(true)}/>} {videoError && <Notice>Archivo no disponible en este equipo o códec no reproducible en este navegador. La auditoría conserva la anotación.</Notice>}</section>}
    <details className="card"><summary>Auditoría: procedencia, calidad, anotaciones y parámetros</summary><pre>{JSON.stringify({sets: data.sets, models: data.models, decisions: data.decisions, comparisons: data.comparisons}, null, 2)}</pre></details>
    <section className="card"><h3>Exportación e importación local</h3><a className="button" href={`${api}/export`} download={`gemelo-${data.mode}.json`}>Exportar historial JSON (incluye datos personales)</a><p>El JSON no incluye los vídeos. Para trasladarlos copie también la carpeta local data/videos/. Las importaciones reales y de demostración permanecen separadas.</p>
      <Upload label="Importar historial JSON del mismo modo" accept=".json,application/json" onFile={file => run(async () => {setImported(null); setConfirmed(false); if (file.size > IMPORT_LIMIT) throw new Error('El límite del historial es 200 MB.'); let parsed; try {parsed = JSON.parse(await file.text());} catch {throw new Error('El archivo no contiene un historial JSON válido.');} if (!parsed || !Array.isArray(parsed.sessions) || !Array.isArray(parsed.sets) || parsed.mode !== data.mode) throw new Error('El archivo no es un historial de este modo: los datos reales y los de demostración se importan por separado.'); setImported(parsed); setConfirmed(false);})}/>
      {imported && <><Notice>Archivo leído: {imported.sessions.length} {imported.sessions.length === 1 ? 'sesión' : 'sesiones'} y {imported.sets.length} {imported.sets.length === 1 ? 'serie' : 'series'}. El servidor validará cálculos y trazabilidad antes de importar. Se crea una copia automática del historial actual.</Notice><Check label="He revisado el archivo y quiero sustituir este historial" checked={confirmed} onChange={setConfirmed}/><button className="primary" disabled={!confirmed} onClick={() => run(async () => {await mutate('import', {data: imported, confirmed: true}); onImport(); setImported(null); setConfirmed(false);}, 'Historial importado; copia anterior guardada en el equipo.')}>Importar historial revisado</button></>}
    </section></>;
}
function ComparisonForm({records, save}) {
  const [draft, setDraft] = useState({set_id: records[0].id, device: '', protocol: '', reference_date: today(), values: '', paired: false, independent: false});
  const [error, setError] = useState('');
  const set = key => value => setDraft(old => ({...old, [key]: value}));
  return <form onSubmit={e => {e.preventDefault(); try {setError(''); const {values, ...payload} = draft; save({...payload, velocities: velocities(values)});} catch (e) {setError(e.message);}}}>
    <Select label="Serie de vídeo a comparar" value={draft.set_id} onChange={set('set_id')}>{records.map((r, i) => <option key={r.id} value={r.id}>Serie {i+1} · {number(r.load, 1)} kg · {r.reps} repeticiones</option>)}</Select>
    <Field label="Dispositivo de referencia independiente" value={draft.device} onChange={set('device')} required/><Notes label="Protocolo de referencia: calibración, fase y sincronización" value={draft.protocol} onChange={set('protocol')}/>
    <Field label="Fecha de medición de referencia" type="date" value={draft.reference_date} onChange={set('reference_date')} required/><Field label="Velocidades de referencia por repetición (m/s)" value={draft.values} onChange={set('values')} help="Una por repetición, separadas por punto y coma."/>
    <Check label="He emparejado las mismas repeticiones y fases, en el mismo orden" checked={draft.paired} onChange={set('paired')}/><Check label="La referencia procede de un dispositivo independiente; no de este vídeo ni del modelo" checked={draft.independent} onChange={set('independent')}/>
    {error && <div role="alert" className="notice danger">{error}</div>}<button className="primary">Guardar comparación de medición</button></form>;
}
// Epley solo estima a partir de varias repeticiones: con una, el 1RM es la propia carga.
export function epley(load, reps) {
  const kg = Number(String(load).trim().replace(',', '.')), n = Number(String(reps).trim());
  if (!String(load).trim() || !String(reps).trim() || !Number.isFinite(kg) || kg <= 0 || !Number.isInteger(n) || n < 1 || n > 30) return null;
  return n === 1 ? kg : kg*(1+n/30);
}
function Complementary({run, weight}) {
  const [image, setImage] = useState('');
  const [load, setLoad] = useState('100'), [reps, setReps] = useState('1'), [gender, setGender] = useState('men'), [country, setCountry] = useState('all-spain');
  useEffect(() => () => {if (image) URL.revokeObjectURL(image);}, [image]);
  return <details className="card"><summary>Herramientas complementarias de la aplicación original</summary><Notice>Postura experimental: sus puntos no son la trayectoria de la barra y no calibran el gemelo.</Notice>
    <Upload label="Fotografía para visualizar postura localmente (opcional)" accept=".jpg,.jpeg,.png" onFile={file => run(async () => {const body = new FormData(); body.append('file', file); let response; try {response = await fetch('/api/posture', {method: 'POST', body});} catch {throw new Error('No se pudo conectar con el servidor local. Compruebe que esté en marcha.');}
      if (!response.ok) {let detail; try {detail = (await response.json()).detail;} catch { /* Error sin cuerpo JSON. */ } throw new Error(typeof detail === 'string' ? detail : 'No se pudo procesar la fotografía. Compruebe que el servidor local esté en marcha.');} setImage(URL.createObjectURL(await response.blob()));})}/>
    {image && <img className="posture" src={image} alt="Puntos de postura estimados; revise oclusiones y perspectiva"/>}
    <h3>Referencia competitiva opcional</h3><div className="grid"><Field label="Carga para referencia competitiva (kg)" value={load} onChange={setLoad}/><Field label="Repeticiones para estimar 1RM" value={reps} onChange={setReps}/></div>
    <p>1RM estimado por Epley: {epley(load, reps) == null ? 'Datos insuficientes' : `${number(epley(load, reps), 1)} kg`}. Esta estimación no interviene en las recomendaciones.</p>
    <Select label="Categoría del ranking" value={gender} onChange={setGender}><option value="men">Hombres</option><option value="women">Mujeres</option></Select><Select label="Ámbito del ranking" value={country} onChange={setCountry}><option value="all-spain">España</option><option value="all-france">Francia</option><option value="all-usa">Estados Unidos</option><option value="all">Todos</option></Select>
    <a href={`https://www.openpowerlifting.org/rankings/${Math.trunc(weight)}/${country}/${gender}/by-squat`} target="_blank" rel="noreferrer">Consultar OpenPowerlifting (servicio externo)</a></details>;
}
