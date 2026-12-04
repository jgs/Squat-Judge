// «Evaluar sentadilla» con un vídeo: envía el clip al clasificador local de profundidad y presenta el resultado
// con prudencia (favorable solo si las comprobaciones cruzadas no lo contradicen; si no, dudoso o no evaluable).
import {useEffect, useRef, useState} from 'react';
import {BottomSnapshot, grabVideoFrame} from './BottomSnapshot.jsx';
import {cameraProblem, parseNumber, request} from './utils.js';
import Icon from './Icon.jsx';
import LiveSquat from './LiveSquat.jsx';
import LiftRulesReview from './LiftRulesReview.jsx';

const READING = {valid: 'profundidad suficiente', invalid: 'profundidad insuficiente', uncertain: 'no concluyente'};
const RELATION = {hip_below_knee: 'el centro de la cadera queda por debajo del de la rodilla', near_level: 'los centros de cadera y rodilla quedan casi a la misma altura', hip_above_knee: 'el centro de la cadera queda por encima del de la rodilla'};

// Segunda lectura informativa: hace visible si las señales coinciden; nunca cambia el resultado principal.
export function CrossCheck({check}) {
  const basis = check.secondary_basis === 'bottom_features' ? 'el modelo del punto más bajo' : 'el modelo del recorrido completo';
  const text = check.agreement === 'agree' ? `Segunda lectura: ${basis} coincide (${READING[check.secondary]}).`
    : check.agreement === 'disagree' ? `Las lecturas no coinciden: ${basis} indica ${READING[check.secondary]}. Revisa el punto más bajo antes de sacar conclusiones.`
      : check.agreement === 'inconclusive' ? `Segunda lectura: ${check.secondary === 'uncertain' ? `${basis} no es concluyente` : 'la lectura principal no es concluyente'}.`
        : 'Segunda lectura no disponible para este clip.';
  return <section className={`cross-check${check.agreement === 'disagree' ? ' comparison-disagreement' : ''}`} aria-label="Comprobación cruzada"><h4>Comprobación cruzada</h4><p>{text}</p>
    {RELATION[check.joint_relation] && <p>Referencia IPF (cadera por debajo de la parte superior de la rodilla): en el fondo observado, {RELATION[check.joint_relation]}. Son centros articulares estimados, no las superficies que mira un juez.</p>}
    <small>Información para tu revisión. No cambia el resultado ni sustituye a un juez.</small></section>;
}

export function depthTitle(result) {
  if (result?.task === 'rehab26_correct_vs_explicit_shallow') {
    if (result.class_prediction === 'correct_reference') return 'Recorrido compatible con la referencia académica';
    if (result.class_prediction === 'shallow_reference') return 'Posible sentadilla superficial según la referencia académica';
    return result.label === 'No concluyente' ? 'No concluyente' : 'No evaluable';
  }
  if (result?.label?.includes('«válida»')) return 'Profundidad suficiente según el modelo';
  if (result?.label?.includes('«inválida»')) return 'Profundidad insuficiente según el modelo';
  return result?.label === 'No concluyente' ? 'No concluyente' : 'No evaluable';
}

export default function DepthReview() {
  const [inputMode, setInputMode] = useState('video');
  const [file, setFile] = useState(null);
  const [url, setUrl] = useState('');
  const [stream, setStream] = useState(null);
  const [recording, setRecording] = useState(false);
  const [busy, setBusy] = useState(false);
  const [confirmed, setConfirmed] = useState(false);
  const [start, setStart] = useState('0');
  const [end, setEnd] = useState('');
  const [result, setResult] = useState(null);
  const [decisionMode, setDecisionMode] = useState('sequence');
  const [error, setError] = useState('');
  const [bottomShot, setBottomShot] = useState('');
  const camera = useRef(null);
  const preview = useRef(null);
  const capture = useRef(null);
  const recorder = useRef(null);
  const timer = useRef(null);
  const pending = useRef(null);
  const active = useRef(true);
  const cameraRequest = useRef(null);
  useEffect(() => {
    const alive = active, media = capture, rec = recorder, timeout = timer, requestRef = pending, opening = cameraRequest;
    alive.current = true;
    return () => {alive.current = false; opening.current = null; clearTimeout(timeout.current); requestRef.current?.abort();
      if (rec.current?.state === 'recording') rec.current.stop();
      media.current?.getTracks().forEach(track => track.stop()); window.speechSynthesis?.cancel();};
  }, []);
  useEffect(() => {
    if (!file) return;
    const preview = URL.createObjectURL(file);
    setUrl(preview);
    return () => URL.revokeObjectURL(preview);
  }, [file]);
  useEffect(() => {if (camera.current) camera.current.srcObject = stream;}, [stream]);
  const bottomSeconds = result?.bottom?.timestamp_seconds;
  useEffect(() => {
    setBottomShot('');
    if (!url || !Number.isFinite(bottomSeconds)) return;
    let current = true;
    grabVideoFrame(url, bottomSeconds).then(image => {if (current) setBottomShot(image);}).catch(() => {});
    return () => {current = false;};
  }, [url, bottomSeconds]);
  function choose(next) {
    setError(''); setResult(null); setConfirmed(false); setStart('0'); setEnd('');
    if (next.size > 100*1024*1024) {setError('El límite local es 100 MB. Recorta una sola repetición.'); return;}
    setFile(next);
  }
  async function openCamera() {
    if (cameraRequest.current) return;
    const opening = {};
    cameraRequest.current = opening;
    setError('');
    try {
      if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) throw new Error('Este navegador no permite grabar aquí. Carga un vídeo del dispositivo.');
      const media = await navigator.mediaDevices.getUserMedia({audio: false, video: {facingMode: {ideal: 'environment'}, width: {ideal: 640}, height: {ideal: 480}}});
      if (!active.current || cameraRequest.current !== opening) {media.getTracks().forEach(track => track.stop()); return;}
      capture.current = media; setStream(media);
    } catch (error) {if (active.current && cameraRequest.current === opening) setError(`${cameraProblem(error)} También puedes cargar un vídeo.`);}
    finally {if (cameraRequest.current === opening) cameraRequest.current = null;}
  }
  function closeCamera() {cameraRequest.current = null; capture.current?.getTracks().forEach(track => track.stop()); capture.current = null; setStream(null);}
  function finish() {clearTimeout(timer.current); if (recorder.current?.state === 'recording') recorder.current.stop();}
  function record() {
    setError(''); setResult(null);
    try {
      const type = ['video/mp4', 'video/webm;codecs=vp8', 'video/webm'].find(t => MediaRecorder.isTypeSupported(t));
      if (!type) throw new Error('Formato no compatible.');
      const rec = new MediaRecorder(capture.current, {mimeType: type});
      const parts = []; let size = 0, failed = false;
      rec.ondataavailable = e => {if (e.data.size) {size += e.data.size; parts.push(e.data); if (size > 100*1024*1024) {failed = true; finish();}}};
      rec.onerror = () => {failed = true; finish(); if (active.current) setError('La grabación falló. Carga un vídeo original.');};
      rec.onstop = () => {clearTimeout(timer.current); if (active.current) {setRecording(false); closeCamera();
        if (failed || !parts.length) setError('Grabación incompleta o demasiado grande. Repite con un clip corto.');
        else choose(new File(parts, type.startsWith('video/mp4') ? 'repeticion.mp4' : 'repeticion.webm', {type}));}};
      recorder.current = rec; rec.start(1000); setRecording(true);
      timer.current = setTimeout(finish, 60000);
    } catch {setError('No se pudo iniciar la grabación. Carga un vídeo del dispositivo.');}
  }
  async function evaluate(compareCandidate = false) {
    const compare = compareCandidate === true;
    cameraRequest.current = null;
    setBusy(true); setError(''); if (!compare) setResult(null);
    const controller = new AbortController(); pending.current = controller;
    try {
      const body = new FormData(); body.append('file', file); body.append('confirmed', String(confirmed));
      body.append('compare_candidate', String(compare));
      body.append('decision_mode', decisionMode);
      body.append('start', String(parseNumber(start, 'Inicio', {max: 120})));
      if (end.trim()) body.append('end', String(parseNumber(end, 'Final', {min: Number.MIN_VALUE, max: 120})));
      const response = await request('/api/depth/evaluate', {method: 'POST', body, signal: controller.signal});
      if (active.current) setResult(response);
    } catch (e) {if (active.current && e.name !== 'AbortError') setError(e.message);}
    finally {if (active.current) setBusy(false);}
  }
  function speak() {
    const synth = window.speechSynthesis;
    const voice = synth?.getVoices().find(v => v.localService && /^es(?:-|_)/i.test(v.lang));
    if (!voice) {setError('No hay una voz local en castellano disponible. El resultado sigue visible en pantalla.'); return;}
    const message = new SpeechSynthesisUtterance(`${result?.cross_check?.agreement === 'disagree' ? 'Lecturas contradictorias' : depthTitle(result)}.${aboveKnee ? ' Tómalo como dudoso: la cadera queda por encima de la rodilla en el fondo observado.' : ''} Resultado experimental. Revisión humana necesaria.`);
    message.lang = 'es-ES'; message.voice = voice; synth.cancel(); synth.speak(message);
  }
  const currentStep = result ? 2 : file ? 1 : 0;
  const contradicted = result?.cross_check?.agreement === 'disagree';
  const favourable = result?.label?.includes('«válida»') || result?.class_prediction === 'correct_reference';
  // El modelo puede dar por suficiente una sentadilla en la que la cadera queda claramente por encima de la rodilla.
  // No se cambia su lectura, pero deja de presentarse como favorable y se pide mirar el punto más bajo.
  const aboveKnee = favourable && result?.cross_check?.joint_relation === 'hip_above_knee';
  const positive = !contradicted && !aboveKnee && favourable;
  const modeTabs = <div className="actions depth-mode-tabs" role="group" aria-label="Modo de entrada"><button aria-pressed={inputMode === 'video'} disabled={busy || recording} onClick={() => setInputMode('video')}>Vídeo y grabación</button><button aria-pressed={inputMode === 'live'} disabled={busy || recording} onClick={() => {closeCamera(); setInputMode('live');}}>Webcam en directo</button><button aria-pressed={inputMode === 'lift'} disabled={busy || recording} onClick={() => {closeCamera(); setInputMode('lift');}}>Press banca y peso muerto</button></div>;
  if (inputMode === 'live') return <section className="depth-review">{modeTabs}<LiveSquat/></section>;
  if (inputMode === 'lift') return <section className="depth-review">{modeTabs}<LiftRulesReview/></section>;
  return <section className="depth-review">{modeTabs}
    <ol className="evaluation-steps" aria-label="Pasos de evaluación">{['Prepara el vídeo', 'Revisa la repetición', 'Consulta el resultado'].map((step, index) => <li key={step} className={index < currentStep ? 'done' : index === currentStep ? 'current' : ''} aria-current={index === currentStep ? 'step' : undefined}><span className="step-number">{index < currentStep ? <Icon name="check" size={15}/> : index + 1}</span><span>{step}</span></li>)}</ol>
    <div className="evaluation-layout"><section className="card evaluation-media">
      <div className="card-heading"><div><p className="eyebrow">{file || stream ? 'TU REPETICIÓN' : 'EMPIEZA AQUÍ'}</p><h2>{file || stream ? 'Revisa tu vídeo' : 'Una repetición, un resultado revisable'}</h2></div><span className="format-tag">Vídeo o cámara</span></div>
      {!file && !stream && <div className="video-empty"><span className="empty-icon"><Icon name="video" size={32}/></span><h3>Todo empieza con una sentadilla</h3><p>Carga un vídeo o graba desde la cámara.<br/>Una repetición completa, de pie a pie.</p><span className="file-hint">Plano lateral · un atleta · hasta 100 MB</span></div>}
      {stream && <div className="video-stage"><video ref={camera} autoPlay muted playsInline aria-label="Vista de cámara en directo"/>{recording && <span className="recording-label"><span/>Grabando</span>}</div>}
      {file && !stream && <><div className="video-stage"><video ref={preview} src={url} controls playsInline aria-label="Repetición para revisar"/></div><div className="file-caption"><Icon name="video" size={17}/><span>{file.name}</span><small>{file.size < 104858 ? 'menos de 0,1' : (file.size / (1024 * 1024)).toLocaleString('es-ES', {maximumFractionDigits: 1})} MB</small></div></>}
      <div className="actions capture-actions"><label className={`upload upload-action${busy || recording || stream ? ' disabled' : ''}`}><Icon name="upload" size={18}/><span>{file ? 'Cambiar vídeo' : 'Cargar vídeo de una repetición'}</span><input aria-label="Vídeo para evaluar profundidad" type="file" accept="video/*" disabled={busy || recording || !!stream} onChange={e => {if (e.target.files[0]) choose(e.target.files[0]); e.target.value = '';}}/></label>
        {!stream ? <button type="button" disabled={busy} onClick={openCamera}><Icon name="camera" size={18}/>Abrir cámara</button> : <><button type="button" className="primary" disabled={recording} onClick={record}>Grabar repetición</button><button type="button" onClick={recording ? finish : closeCamera}>{recording ? 'Terminar grabación' : 'Cerrar cámara'}</button></>}</div>
      {stream && <p role="status" className="capture-note">{recording ? 'Grabando sin audio. Termina al completar la repetición; límite de 60 segundos.' : 'Cámara abierta. Apoya el dispositivo y encuadra un único atleta de lado.'}</p>}
      {file && !stream && <div className="evaluation-controls"><label className="check review-confirmation"><input type="checkbox" disabled={busy} checked={confirmed} onChange={e => {setConfirmed(e.target.checked); setResult(null);}}/>He revisado que hay una repetición completa, un atleta y un plano lateral con cadera y rodilla visibles</label>
        <label className="field">Método de valoración<select disabled={busy} value={decisionMode} onChange={e => {setDecisionMode(e.target.value); setResult(null);}}><option value="sequence">Recorrido completo · modelo actual</option><option value="bottom">Punto más bajo · experimental</option></select></label>
        <details className="interval-options"><summary>Seleccionar un intervalo del vídeo (opcional)</summary><p>Si el vídeo incluye varias repeticiones, delimita una sola. El final vacío usa el final del clip.</p><div className="grid">
          <label className="field">Inicio (segundos)<input disabled={busy} value={start} inputMode="decimal" onChange={e => {setStart(e.target.value); setResult(null);}}/></label>
          <label className="field">Final (segundos, opcional)<input disabled={busy} value={end} inputMode="decimal" onChange={e => {setEnd(e.target.value); setResult(null);}}/></label></div></details>
        <button className="primary evaluate-button" disabled={busy || !confirmed} onClick={evaluate}>{busy ? <span className="spinner" aria-hidden="true"/> : <Icon name="analysis" size={18}/>}<span>{busy ? 'Analizando en este equipo…' : 'Evaluar repetición'}</span>{!busy && <Icon name="arrow" size={18}/>}</button>
        {!confirmed && <small>Confirma el encuadre y la repetición para continuar.</small>}
      </div>}
      {busy && <div className="analysis-progress" role="status"><strong>Analizando la postura y el recorrido</strong><p>Puede tardar varios minutos. El resultado aparecerá aquí al terminar.</p></div>}
      {error && <p role="alert" className="notice danger">{error}</p>}
      {result && <section className={`depth-result ${positive ? 'result-positive' : 'result-review'}`} role="status"><p className="eyebrow">RESULTADO DEL ANÁLISIS</p><h3>{contradicted ? 'Lecturas contradictorias: revisa el punto más bajo' : depthTitle(result)}</h3><p>{result.status === 'No evaluable' ? result.reason : contradicted ? 'Los dos modelos locales se contradicen en este clip. Tómalo como dudoso y revisa el punto más bajo del vídeo.' : 'Estimación automática de profundidad. Confírmala revisando el punto más bajo del vídeo.'}</p>
        {aboveKnee && !contradicted && <p className="notice warning">Tómalo como dudoso: en el fondo observado, el centro de la cadera queda por encima del de la rodilla, y eso no encaja con una profundidad suficiente. Revisa el punto más bajo del vídeo.</p>}<button type="button" onClick={speak}>Escuchar resultado</button>
        {Number.isFinite(result.bottom?.timestamp_seconds) && <section aria-label="Punto más bajo observado"><h4>Punto más bajo observado · {result.bottom.timestamp_seconds.toLocaleString('es-ES', {maximumFractionDigits: 2})} s</h4><p>Instante localizado por la posición de la cadera, con fotogramas vecinos para reducir el ruido.</p><BottomSnapshot src={bottomShot} seconds={bottomSeconds}/><button type="button" onClick={() => {if (preview.current) {preview.current.pause(); preview.current.currentTime = result.bottom.timestamp_seconds;}}}>Ir al punto más bajo</button>{!result.bottom.fully_observed_interior && <p>Hay pérdidas de seguimiento durante el movimiento; el fondo real podría no haberse observado.</p>}<small>{result.decision_basis === 'bottom_features' ? 'Esta valoración utiliza solo la postura del fondo. El resto del vídeo localiza el instante y comprueba el seguimiento.' : 'Este marcador localiza el fondo. La clasificación actual sigue usando el recorrido completo; los centros articulares no son las superficies anatómicas de la IPF.'}</small></section>}
        {result.cross_check && <CrossCheck check={result.cross_check}/>}
        <details><summary>Datos del análisis y límites del modelo</summary><p>{result.status}</p><p>{result.reason}</p>{result.quality && <p>{result.task === 'bottom_standard_vs_shallow' ? 'Modelo del punto más bajo: postura estática en el fondo observado. Experimental.' : result.task === 'rehab26_correct_vs_explicit_shallow' ? 'Referencia REHAB26: sentadilla sin barra. Candidata experimental v5.' : result.quality.scale_normalized ? 'Modelo v4: escala del cuerpo normalizada.' : 'Modelo anterior: escala del cuerpo sin normalizar.'}</p>}<p>El modelo compara con etiquetas del conjunto de entrenamiento; no mide directamente las superficies anatómicas que especifica la IPF ni comprueba todos los criterios arbitrales.</p><p>Lado seguido: {result.quality?.visible_side === 'left' ? 'izquierdo' : result.quality?.visible_side === 'right' ? 'derecho' : 'No disponible'}.</p><p>No se ha guardado el vídeo ni añadido datos a la calibración del atleta.</p></details>
        {result.candidate_available !== false && result.quality?.scale_normalized && !result.task && !result.comparison && <div className="comparison-entry"><p>Contrasta esta repetición con la candidata entrenada con las nuevas fuentes.</p><button type="button" disabled={busy} onClick={() => evaluate(true)}>Comparar con candidata nueva</button><small>Comparación experimental sobre la misma postura. No cambia el modelo principal.</small></div>}
        {result.comparison && <section className="model-comparison" aria-label="Comparación experimental de modelos"><p className="eyebrow">CANDIDATA MIXTA · EXPERIMENTAL</p><h4>{({standard_reference: 'Recorrido estándar según las referencias académicas', shallow_reference: 'Posible recorrido superficial según las referencias académicas', uncertain: 'No concluyente'})[result.comparison.class_prediction] || 'Comparación no disponible'}</h4>
          <p className={result.comparison.agreement === 'disagree' ? 'comparison-disagreement' : ''}>{({agree: 'Los dos modelos dan lecturas compatibles.', disagree: 'Los modelos discrepan. Revisa el punto más bajo del vídeo antes de sacar conclusiones.', inconclusive: 'Al menos uno de los modelos no da una respuesta concluyente.'})[result.comparison.agreement] || result.comparison.reason}</p>
          {result.comparison.same_pose_sequence && <small>Ambos modelos han utilizado la misma secuencia de postura. La coincidencia no confirma la validez del levantamiento.</small>}<p>La candidata usa referencias académicas de ejecución estándar y superficial; todavía no tiene una prueba nueva de profundidad IPF.</p></section>}
      </section>}
    </section><div className="evaluation-guidance"><section className="card filming-guide"><p className="eyebrow">UN BUEN ENCUADRE IMPORTA</p><h2>Graba de lado</h2>
      <svg className="framing-illustration" viewBox="0 0 260 160" role="img" aria-label="Guía de encuadre: atleta de perfil, con cadera y rodilla visibles"><rect x="20" y="12" width="220" height="136" rx="8" fill="none" stroke="currentColor" strokeDasharray="4 5" opacity=".3"/><path d="M45 126h170" stroke="currentColor" opacity=".2"/><g fill="none" stroke="currentColor" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round"><circle cx="150" cy="41" r="10"/><path d="m145 55-25 34 35 11-21 26h-19m30-69 20 18 20-3"/></g><circle cx="120" cy="89" r="5" fill="var(--accent)"/><circle cx="155" cy="100" r="5" fill="var(--accent)"/><path d="M70 89h43m49 11h36" stroke="var(--accent)" strokeWidth="1.5"/><text x="38" y="84">Cadera</text><text x="180" y="94">Rodilla</text></svg>
      <ul className="filming-checklist"><li><Icon name="check" size={16}/>Cadera y rodilla siempre visibles</li><li><Icon name="check" size={16}/>Cámara fija, a un lado del atleta</li><li><Icon name="check" size={16}/>Bajada y subida completas</li></ul><p className="helper-note">Aquí no necesitas marcar la barra ni medir el disco.</p></section>
      <aside className="card ipf-reference" aria-label="Criterio de profundidad IPF"><p className="eyebrow">REFERENCIA DE PROFUNDIDAD</p><h2>El criterio de la IPF</h2><p>En el punto más bajo, la parte superior de la pierna a la altura de la articulación de la cadera debe quedar por debajo de la parte superior de la rodilla.</p><small>Cumplir la profundidad es uno de los requisitos de un intento válido.</small><a href="https://www.powerlifting.sport/fileadmin/ipf/data/rules/technical-rules/english/2026_IPF_Technical_Rulebook__effective_01_March_2026__v3.pdf" target="_blank" rel="noreferrer">Reglamento oficial IPF 2026 <span aria-hidden="true">↗</span></a><small>Apartado 4.1 · regla 3 · página 21</small></aside>
    </div></div><p className="depth-privacy"><Icon name="shield" size={16}/>Procesamiento local, cámara sin audio y valoración experimental de profundidad. El análisis se realiza después de grabar.</p>
  </section>;
}
