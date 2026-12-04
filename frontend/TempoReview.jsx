// Compara el ritmo medido en el vídeo (tempo.js) con el que la persona dice haber percibido.
import {useEffect, useState} from 'react';
import {number} from './utils.js';
import {phaseTimings, tempoFeedback} from './tempo.js';

export default function TempoReview({points, intervals, video, originalTiming, invalid, settings, onSettings, concentricFirst = false}) {
  const [localSettings, setLocalSettings] = useState({target: '1', perception: 'sin indicar'});
  const {target = '1', perception = 'sin indicar'} = settings || localSettings;
  const update = patch => onSettings ? onSettings({...settings, ...patch}) : setLocalSettings(old => ({...old, ...patch}));
  const [error, setError] = useState('');
  useEffect(() => () => window.speechSynthesis?.cancel(), []);
  const rows = phaseTimings(points, intervals, video.times, concentricFirst);
  const goal = Number(target.replace(',', '.'));
  const feedback = originalTiming && !invalid ? tempoFeedback(rows, goal, perception) : null;
  function speak() {
    const synth = window.speechSynthesis;
    const voice = synth?.getVoices().find(v => v.localService && /^es(?:-|_)/i.test(v.lang));
    if (!voice) {setError('No hay voz local en castellano. Puedes leer la revisión en pantalla.'); return;}
    const message = new SpeechSynthesisUtterance(feedback.message); message.voice = voice; message.lang = 'es-ES';
    synth.cancel(); synth.speak(message); setError('');
  }
  return <section className="card" aria-label="Revisión multimodal del ritmo">
    <h3>Ritmo de las repeticiones</h3>
    <p>Compara las fases que has marcado y tu percepción del ritmo. {concentricFirst ? 'La subida va del inicio al bloqueo; la bajada posterior incluye cualquier pausa arriba y no interviene en la velocidad.' : 'La bajada incluye cualquier pausa anterior al punto elegido como inicio de subida; no se estima una pausa separada.'}</p>
    {!originalTiming || invalid ? <p className="notice">Confirma el tiempo original y revisa la calidad del vídeo para comparar duraciones.</p> : rows.length ? <div className="table-scroll"><table><caption>Tiempos según las fases revisadas</caption><thead><tr>{(concentricFirst ? ['Repetición', 'Subida hasta el bloqueo (s)', 'Bajada posterior (s)', 'Total (s)'] : ['Repetición', 'Bajada hasta inicio de subida (s)', 'Subida (s)', 'Total (s)']).map(label => <th key={label}>{label}</th>)}</tr></thead>
      <tbody>{rows.map(row => <tr key={row.repetition}><td>{row.repetition}</td>{(concentricFirst ? [row.ascent, row.descent, row.total] : [row.descent, row.ascent, row.total]).map((value, index) => <td key={index}>{row.valid ? number(value, 2) : 'Revisar intervalo o visibilidad'}</td>)}</tr>)}</tbody></table>
      <ul className="ascent-spans" aria-label="Tramo de subida que se mide en cada repetición">{rows.map((row, index) => {const span = intervals[index], from = concentricFirst ? span.start : span.bottom, to = concentricFirst ? span.bottom : span.end;
        return row.valid && <li key={row.repetition}>Repetición {row.repetition}: la subida se mide del fotograma {from} ({number(video.times[from], 2)} s) al {to} ({number(video.times[to], 2)} s). {concentricFirst ? 'Lo que pasa después del bloqueo no entra en ese tiempo.' : 'La bajada anterior no entra en ese tiempo.'}</li>;})}</ul></div> : <p>Añade un intervalo de repetición para ver sus fases.</p>}
    <div className="grid"><label className="field"><span>Objetivo personal de subida (segundos)</span><input aria-label="Objetivo personal de subida (segundos)" inputMode="decimal" value={target} onChange={e => update({target: e.target.value})}/></label>
      <label className="field"><span>Cómo has sentido la subida respecto al objetivo</span><select aria-label="Cómo has sentido la subida respecto al objetivo" value={perception} onChange={e => update({perception: e.target.value})}>
        {['sin indicar', 'lenta', 'dentro del objetivo', 'rápida'].map(value => <option key={value}>{value}</option>)}
      </select></label></div>
    {(!Number.isFinite(goal) || goal <= 0) && <p role="alert">Introduce un objetivo mayor que cero.</p>}
    {feedback && <><p role="status" className={`notice ${feedback.conflict ? 'warning' : ''}`}>Media de subida: {number(feedback.mean, 2)} s. {feedback.message}</p><button type="button" onClick={speak}>Escuchar revisión del ritmo</button></>}
    {error && <p role="alert">{error}</p>}
    <small>El margen del objetivo es ±20 %, una regla de interfaz configurable mediante tu objetivo, sin validación deportiva. No mide esfuerzo, fatiga ni profundidad y no modifica carga o descanso. Objetivo y percepción se conservan con el borrador de este vídeo en memoria; no se guardan en disco ni sobreviven a una recarga.</small>
  </section>;
}
