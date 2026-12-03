// Asistente de seguimiento de la barra: la persona marca un punto, el servidor propone el recorrido y cada
// propuesta se acepta o se corrige a mano antes de usarse.
import {useEffect, useRef, useState} from 'react';
import {ReviewState} from './ReviewState.jsx';
import {number, parseNumber, request} from './utils.js';

export default function TrackingAssist({api, video, frame, cursor, ready, points, merge, inspect}) {
  const [end, setEnd] = useState('');
  const [result, setResult] = useState(null);
  const [reviewed, setReviewed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const pending = useRef(null);
  const active = useRef(true);
  useEffect(() => {
    const alive = active, controller = pending;
    alive.current = true;
    return () => {alive.current = false; controller.current?.abort();};
  }, []);
  async function track() {
    if (pending.current) return;
    const controller = new AbortController(); pending.current = controller;
    setBusy(true); setError(''); setResult(null); setReviewed(false);
    try {
      const finish = parseNumber(end, 'Fotograma final', {min: frame+1, max: Math.min(video.times.length-1, frame+240), integer: true});
      const response = await request(`${api}/videos/${video.token}/tracking`, {method: 'POST', signal: controller.signal,
        body: {start: frame, end: finish, x: parseNumber(cursor.x, 'X', {max: video.width-1}), y: parseNumber(cursor.y, 'Y', {max: video.height-1})}});
      if (active.current) setResult(response);
    } catch (e) {if (active.current && e.name !== 'AbortError') setError(e.message);}
    finally {pending.current = null; if (active.current) setBusy(false);}
  }
  function accept() {
    // Las correcciones existentes tienen prioridad sobre cualquier propuesta.
    const existing = new Set(points.map(p => p.frame));
    merge([...points, ...result.points.filter(p => !existing.has(p.frame)).map(p => ({frame: p.frame, x: p.x, y: p.y, valid: true}))].sort((a, b) => a.frame-b.frame));
    setResult(null); setReviewed(false);
  }
  return <section className="card" aria-label="Asistente de seguimiento visual">
    <h3>Seguir la barra desde la cruz</h3>
    <p>Coloca la cruz en un detalle contrastado de la barra. El asistente sigue esa textura en el servidor local y se detiene si la pierde. No reconoce objetos ni corrige movimiento de cámara.</p>
    <label className="field"><span>Seguir hasta el fotograma</span><input aria-label="Seguir hasta el fotograma" inputMode="numeric" value={end} onChange={e => setEnd(e.target.value)} disabled={busy}/></label>
    <p>Inicio actual: {frame}. Máximo 240 fotogramas y 10 segundos por tramo. Las propuestas requieren tu revisión.</p>
    <button type="button" disabled={!ready || busy || frame >= video.times.length-1} onClick={track}>{busy ? 'Buscando la textura…' : 'Proponer seguimiento visual'}</button>
    {error && <p role="alert" className="notice danger">{error}</p>}
    {result && <><p role="status">{result.reason} {result.points.length} puntos propuestos en {number(result.elapsed_ms, 0)} ms.{result.stopped_frame != null && ` Detenido antes del fotograma ${result.stopped_frame}.`}</p>
      <ReviewState current={reviewed ? 1 : 0} label="Estado del seguimiento" note={reviewed ? 'Falta incorporarlos: pulsa «Incorporar puntos revisados». Después tendrás que calcular y guardar la serie.' : `${result.points.length} puntos propuestos. No forman parte de la medición hasta que los compruebes y los incorpores.`}/>
      <p>La correlación expresa similitud de textura, no probabilidad de estar siguiendo la barra. Puedes revisar cada propuesta en el visor antes de incorporarla.</p>
      <label className="field"><span>Revisar punto propuesto</span><select aria-label="Revisar punto propuesto" defaultValue="" onChange={e => {if (e.target.value !== '') inspect(result.points[Number(e.target.value)]);}}>
        <option value="">Seleccione un fotograma</option>{result.points.map((p, index) => <option key={p.frame} value={index}>{p.frame} · {number(video.times[p.frame], 3)} s · X {number(p.x, 1)}, Y {number(p.y, 1)}</option>)}
      </select></label>
      <label className="check"><input type="checkbox" checked={reviewed} onChange={e => setReviewed(e.target.checked)}/>He comprobado las propuestas y la textura permanece en la barra</label>
      <div className="actions"><button type="button" disabled={!reviewed || result.points.length < 2} onClick={accept}>Incorporar puntos revisados</button><button type="button" onClick={() => {setResult(null); setReviewed(false);}}>Descartar propuestas</button></div>
      <small>Se conservan los puntos ya anotados, incluso las oclusiones. Incorporar puntos obliga a calcular y revisar de nuevo la medición.</small>
    </>}
  </section>;
}
