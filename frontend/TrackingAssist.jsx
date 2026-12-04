// Asistente de seguimiento de la barra: la persona marca un punto, el servidor propone el recorrido y cada
// propuesta se acepta o se corrige a mano antes de usarse.
import {useEffect, useRef, useState} from 'react';
import {ReviewState} from './ReviewState.jsx';
import {number, parseNumber, request} from './utils.js';

// Ejemplo visual de qué detalle conviene marcar. Sale de la sesión U01 de la evaluación con usuarios: tras una parada,
// la persona volvió a marcar el mismo borde liso del disco porque el aviso no enseñaba qué buscar.
export function TextureHint() {
  return <div className="texture-hint" role="group" aria-label="Ejemplos de detalle difícil y fácil de seguir">
    <figure><svg viewBox="0 0 64 64" role="img" aria-label="Borde liso de un disco, sin detalles"><rect width="64" height="64" fill="#2b3338"/><path d="M6 70 A64 64 0 0 1 70 6" fill="none" stroke="#8a969c" strokeWidth="16"/></svg>
      <figcaption><strong>Difícil de seguir.</strong> Borde liso del disco o tramo liso de la barra: todo el borde se parece y la marca resbala.</figcaption></figure>
    <figure><svg viewBox="0 0 64 64" role="img" aria-label="Detalle con contraste: letras y un tornillo"><rect width="64" height="64" fill="#2b3338"/><circle cx="20" cy="22" r="9" fill="#e9eef0"/><circle cx="20" cy="22" r="3" fill="#2b3338"/><path d="M36 14h18M36 24h12M10 44h44M10 52h26" stroke="#e9eef0" strokeWidth="5"/></svg>
      <figcaption><strong>Fácil de seguir.</strong> Un detalle con contraste: letras o números del disco, un tornillo, el extremo de la barra o la esquina del cierre.</figcaption></figure>
  </div>;
}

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
    {(error || result?.stopped_frame != null) ? <><p><strong>Prueba con otro detalle, no con el mismo sitio.</strong> Mueve la cruz a un detalle como el de la derecha y vuelve a pedir el seguimiento; si no hay ninguno, marca los puntos a mano.</p><TextureHint/></>
      : <details><summary>Qué detalle conviene marcar</summary><TextureHint/></details>}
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
