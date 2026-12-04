// Lectura experimental de postura en press banca y peso muerto sobre un vídeo, con sus avisos y límites.
import {useEffect, useRef, useState} from 'react';
import {parseNumber, request} from './utils.js';
import Icon from './Icon.jsx';

const GUIDE = {
  'Press banca': {title: 'Glúteos en el banco', rule: 'La IPF exige cabeza, hombros y glúteos en contacto con el banco y los pies apoyados durante todo el levantamiento. Las órdenes del juez son «Start», «Press» y «Rack».',
    film: 'Graba de lado, a la altura del banco, con hombro, cadera y rodilla a la vista y sin nadie delante.', measures: 'Mide cuánto sube la cadera respecto al hombro durante la repetición.'},
  'Peso muerto': {title: 'Bloqueo final', rule: 'La IPF exige terminar con las rodillas bloqueadas, el cuerpo erguido y los hombros atrás, y mantener la barra hasta la orden «Tierra». La barra no puede bajar antes del bloqueo.',
    film: 'Graba de lado, con el cuerpo entero: hombro, cadera, rodilla y tobillo del mismo perfil.', measures: 'Mide la extensión de rodilla y cadera en el punto más alto y cuánto se mantiene.'}};
const POSITIVE = ['hips_stay', 'locked'];
const STATE = {ok: 'Correcto', warn: 'Revisar', unknown: 'Sin datos claros'};

// Órdenes del juez oídas en el audio y su relación con el movimiento. Informa; no cambia la lectura de la postura.
export function JudgeCommands({commands}) {
  const moment = time => `${time.toLocaleString('es-ES', {minimumFractionDigits: 1, maximumFractionDigits: 1})} s`;
  return <section className="cross-check" aria-label="Órdenes del juez"><h4>Órdenes del juez en el audio · experimental</h4>
    {!commands.available ? <p>{commands.reason || 'No se pudo analizar el audio.'}</p> : <>
      <p>{commands.heard.length ? `Se oye: ${commands.heard.map(item => `«${item.command}» en ${moment(item.time)}`).join(', ')}.` : 'No se oye ninguna orden aislada en este tramo.'}</p>
      {commands.checks.length > 0 && <ul className="ipf-bar-checks-list">{commands.checks.map(check => <li key={check.command} className={`ipf-check ipf-${check.state}`}><strong>{STATE[check.state]} · «{check.command}».</strong> {check.text}</li>)}</ul>}</>}
    <small>{commands.scope || 'Reconocimiento de voz local.'} Los tiempos tienen un margen de unas décimas de segundo. Función experimental: solo se ha comprobado con voz sintética y puede no reconocer las órdenes en una grabación real de competición.</small></section>;
}

/** Señales de postura y órdenes oídas para press banca y peso muerto. Experimental: no certifica el levantamiento. */
export default function LiftRulesReview() {
  const [exercise, setExercise] = useState('Press banca');
  const [file, setFile] = useState(null);
  const [url, setUrl] = useState('');
  const [confirmed, setConfirmed] = useState(false);
  const [start, setStart] = useState('0');
  const [end, setEnd] = useState('');
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const preview = useRef(null), pending = useRef(null), active = useRef(true);
  useEffect(() => {const alive = active, requestRef = pending; alive.current = true; return () => {alive.current = false; requestRef.current?.abort();};}, []);
  useEffect(() => {
    if (!file) return;
    const next = URL.createObjectURL(file);
    setUrl(next);
    return () => URL.revokeObjectURL(next);
  }, [file]);
  function choose(next) {
    setError(''); setResult(null); setConfirmed(false); setStart('0'); setEnd('');
    if (next.size > 100*1024*1024) {setError('El límite local es 100 MB. Recorta una sola repetición.'); return;}
    setFile(next);
  }
  async function evaluate() {
    setBusy(true); setError(''); setResult(null);
    const controller = new AbortController(); pending.current = controller;
    try {
      const body = new FormData(); body.append('file', file); body.append('exercise', exercise); body.append('confirmed', String(confirmed));
      body.append('start', String(parseNumber(start, 'Inicio', {max: 120})));
      if (end.trim()) body.append('end', String(parseNumber(end, 'Final', {min: Number.MIN_VALUE, max: 120})));
      const response = await request('/api/lift/evaluate', {method: 'POST', body, signal: controller.signal});
      if (active.current) setResult(response);
    } catch (e) {if (active.current && e.name !== 'AbortError') setError(e.message);}
    finally {if (active.current) setBusy(false);}
  }
  const guide = GUIDE[exercise], moment = result?.peak_time ?? result?.top_time;
  return <div className="evaluation-layout"><section className="card evaluation-media" aria-label="Postura en press banca y peso muerto">
    <div className="card-heading"><div><p className="eyebrow">REFERENCIA IPF · EXPERIMENTAL</p><h2>{guide.title}</h2></div><span className="format-tag">Vídeo lateral</span></div>
    <label className="field">Ejercicio<select aria-label="Ejercicio que se valora" disabled={busy} value={exercise} onChange={e => {setExercise(e.target.value); setResult(null);}}>{Object.keys(GUIDE).map(name => <option key={name}>{name}</option>)}</select></label>
    <p>{guide.measures} {guide.film}</p>
    {file && <><div className="video-stage"><video ref={preview} src={url} controls playsInline aria-label="Repetición para revisar"/></div><div className="file-caption"><Icon name="video" size={17}/><span>{file.name}</span></div></>}
    <div className="actions capture-actions"><label className={`upload upload-action${busy ? ' disabled' : ''}`}><Icon name="upload" size={18}/><span>{file ? 'Cambiar vídeo' : 'Cargar vídeo de una repetición'}</span><input aria-label="Vídeo para valorar la postura" type="file" accept="video/*" disabled={busy} onChange={e => {if (e.target.files[0]) choose(e.target.files[0]); e.target.value = '';}}/></label></div>
    {file && <div className="evaluation-controls"><label className="check review-confirmation"><input type="checkbox" disabled={busy} checked={confirmed} onChange={e => {setConfirmed(e.target.checked); setResult(null);}}/>He revisado que hay una repetición completa, un atleta y un plano lateral</label>
      <div className="grid"><label className="field">Inicio (segundos)<input disabled={busy} value={start} inputMode="decimal" onChange={e => {setStart(e.target.value); setResult(null);}}/></label>
        <label className="field">Final (segundos, opcional)<input disabled={busy} value={end} inputMode="decimal" onChange={e => {setEnd(e.target.value); setResult(null);}}/></label></div>
      <button className="primary evaluate-button" disabled={busy || !confirmed} onClick={evaluate}>{busy ? <span className="spinner" aria-hidden="true"/> : <Icon name="analysis" size={18}/>}<span>{busy ? 'Analizando en este equipo…' : 'Valorar postura'}</span></button>
      {!confirmed && <small>Confirma el encuadre y la repetición para continuar.</small>}</div>}
    {busy && <div className="analysis-progress" role="status"><strong>Analizando la postura</strong><p>Puede tardar algún minuto. El resultado aparecerá aquí al terminar.</p></div>}
    {error && <p role="alert" className="notice danger">{error}</p>}
    {result && <section className={`depth-result ${POSITIVE.includes(result.reading) && !result.note && !result.commands?.checks?.some(check => check.state === 'warn') ? 'result-positive' : 'result-review'}`} role="status"><p className="eyebrow">RESULTADO DEL ANÁLISIS</p>
      <h3>{result.status === 'No evaluable' ? 'No evaluable' : result.label}</h3><p>{result.status === 'No evaluable' ? result.reason : result.detail}</p>
      {result.status !== 'No evaluable' && Number.isFinite(result.held_seconds) && <p>Rodilla y cadera extendidas a la vez durante {result.held_seconds.toLocaleString('es-ES', {maximumFractionDigits: 1})} s. La IPF pide mantener el bloqueo hasta la orden «Tierra».</p>}
      {Number.isFinite(moment) && <button type="button" onClick={() => {if (preview.current) {preview.current.pause(); preview.current.currentTime = moment;}}}>Ir al instante que decide</button>}
      {result.note && <p className="notice warning">{result.note}</p>}
      {result.commands && <JudgeCommands commands={result.commands}/>}
      {result.rule && <p><strong>Referencia.</strong> {result.rule}</p>}
      <small>{result.scope || 'Estimación experimental. No certifica el levantamiento ni sustituye a un juez.'}</small></section>}
  </section><div className="evaluation-guidance"><aside className="card ipf-reference" aria-label="Referencia del reglamento IPF"><p className="eyebrow">REFERENCIA DEL REGLAMENTO</p><h2>{exercise}</h2><p>{guide.rule}</p>
    <small>La pausa en el pecho, las bajadas de la barra y el bloqueo mantenido se leen en la trayectoria, en «Análisis de series». Aquí se mira la postura y, si el vídeo tiene audio, se buscan las órdenes del juez dichas en inglés.</small></aside></div></div>;
}
