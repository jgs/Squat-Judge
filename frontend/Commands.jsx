// Comandos por voz o texto: interpreta una instrucción en castellano y la convierte en una acción revisable
// sobre el borrador. Nada se guarda sin que la persona pulse el botón de aplicar.
import {useEffect, useRef, useState} from 'react';
import {respond} from './dialogue.js';

export function parseCommand(text) {
  const s = text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim().replace(/[.!?]+$/, '');
  const sections = {'resumen': 'Resumen', 'evaluar sentadilla': 'Evaluar sentadilla', 'sesion': 'Sesión actual', 'sesion actual': 'Sesión actual', 'analisis': 'Análisis de series', 'gemelo digital': 'Gemelo digital', 'simulacion': 'Simulación de escenarios', 'historial': 'Historial y validación'};
  const nav = s.match(/^(?:abre|abrir|ir a) (?:el |la )?(.+)$/);
  if (nav && sections[nav[1]]) return {section: sections[nav[1]], label: `Abrir ${sections[nav[1]]}`};
  const frame = s.match(/^(?:ve|ir) al fotograma (\d+)$/);
  if (frame) return {section: 'Análisis de series', review: {frame: Number(frame[1])}, label: `Revisar fotograma ${Number(frame[1])}`};
  const perception = s.match(/^(?:he sentido|senti) (?:la )?subida (lenta|rapida|dentro del objetivo)$/);
  if (perception) return {section: 'Análisis de series', tempo: {perception: perception[1] === 'rapida' ? 'rápida' : perception[1]}, label: `Preparar percepción de subida: ${perception[1]}`};
  const tempo = s.match(/^(?:pon|poner) (?:el )?objetivo de subida (?:en|a) (\d+(?:[.,]\d+)?) segundos?$/);
  if (tempo && Number(tempo[1].replace(',', '.')) > 0 && Number(tempo[1].replace(',', '.')) <= 60)
    return {section: 'Análisis de series', tempo: {target: tempo[1].replace('.', ',')}, label: `Preparar objetivo de subida: ${tempo[1]} segundos`};
  const set = s.match(/^prepara (?:una )?serie de (\d+(?:[.,]\d+)?) (?:kilos|kg) (?:y|con) (\d+) repeticion(?:es)?$/);
  if (set) {
    const load = Number(set[1].replace(',', '.')), reps = Number(set[2]);
    if (load > 0 && load <= 1000 && reps >= 1 && reps <= 100) return {patch: {load: set[1].replace('.', ','), reps: String(reps)}, section: 'Sesión actual', label: `Preparar ${load.toLocaleString('es-ES')} kg × ${reps} repeticiones`};
  }
  const rest = s.match(/^(?:pon|poner) (?:el )?descanso (?:en|de) (\d+) (segundos|minutos)$/);
  if (rest) {
    const seconds = Number(rest[1]) * (rest[2] === 'minutos' ? 60 : 1);
    if (seconds > 0 && seconds <= 3600) return {patch: {rest: String(seconds)}, section: 'Sesión actual', label: `Preparar descanso de ${seconds} segundos`};
  }
  return null;
}

export default function Commands({apply, disabled, context, assistant}) {
  const [text, setText] = useState('');
  const [dialogue, setDialogue] = useState({});
  const [turns, setTurns] = useState([]);
  const [aloud, setAloud] = useState(false);
  const [status, setStatus] = useState('');
  const [listening, setListening] = useState(false);
  const [installable, setInstallable] = useState(false);
  const recognition = useRef(null);
  const generation = useRef(0);
  const command = parseCommand(text);
  useEffect(() => {
    const token = generation;
    const engine = recognition;
    return () => {token.current++; if (engine.current) engine.current.abort(); window.speechSynthesis?.cancel();};
  }, [context]);
  function say(reply) {
    if (!aloud) return;
    const synth = window.speechSynthesis;
    const voice = synth?.getVoices().find(v => v.localService && /^es(?:-|_)/i.test(v.lang));
    if (!voice) {setStatus('No hay voz local en castellano; la respuesta queda por escrito.'); return;}
    const message = new SpeechSynthesisUtterance(reply); message.voice = voice; message.lang = 'es-ES';
    synth.cancel(); synth.speak(message);
  }
  function send(event) {
    event.preventDefault();
    if (!text.trim() || disabled || listening) return;
    const result = respond(dialogue, text, assistant);
    let reply = result.reply;
    if (result.command && apply(result.command) === false) reply = 'No he podido aplicarlo. Revisa el aviso de la página: puede faltar una sesión o un vídeo cargado.';
    setDialogue(result.state); setTurns(old => [...old, {who: 'Tú', text: text.trim()}, {who: 'Asistente', text: reply}].slice(-8));
    setText(''); setStatus(''); say(reply);
  }
  async function start() {
    const run = ++generation.current;
    setListening(true); setText(''); setStatus('Comprobando reconocimiento local en castellano…');
    try {
      const Engine = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!Engine || !Engine.available) throw new Error('Este navegador no ofrece reconocimiento local. Prueba los mismos comandos por escrito.');
      const available = await Engine.available({langs: ['es-ES'], processLocally: true});
      if (generation.current !== run) return;
      setInstallable((available === 'downloadable' || available === 'downloading') && typeof Engine.install === 'function');
      if (available !== 'available') throw new Error(available === 'downloadable' || available === 'downloading' ? 'Falta descargar el paquete local de castellano. Puedes instalarlo con el botón inferior; el audio seguirá procesándose en este equipo.' : 'El paquete local de castellano no está disponible en este navegador. Usa el campo de comandos; no se enviará audio a terceros.');
      const rec = new Engine();
      if (!('processLocally' in rec)) throw new Error('No se puede garantizar el procesamiento local en este navegador. Usa comandos escritos.');
      rec.processLocally = true; rec.lang = 'es-ES'; rec.continuous = false; rec.interimResults = false;
      recognition.current = rec;
      rec.onresult = event => {if (generation.current === run) {setText(event.results[0][0].transcript); setStatus('Revisa lo entendido antes de aplicarlo.');}};
      rec.onerror = () => {if (generation.current === run) {setStatus('No se pudo reconocer la voz. Comprueba el permiso de micrófono o escribe el comando.'); setListening(false);}};
      rec.onend = () => {if (generation.current === run) setListening(false);};
      rec.start(); setStatus('Escuchando una instrucción en castellano…');
    } catch (e) {if (generation.current === run) {setStatus(e.message); setListening(false);}}
  }
  function stop() {generation.current++; recognition.current?.abort(); setListening(false); setStatus('Escucha cancelada.');}
  async function install() {
    const run = ++generation.current;
    setListening(true); setStatus('Descargando el paquete de castellano del navegador. No se está grabando audio…');
    try {
      const Engine = window.SpeechRecognition || window.webkitSpeechRecognition;
      const success = await Engine.install({langs: ['es-ES'], processLocally: true});
      if (generation.current !== run) return;
      setStatus(success ? 'Paquete instalado. Pulsa Hablar en castellano para probarlo.' : 'El navegador no pudo instalar el paquete. Puedes seguir usando comandos escritos.');
      if (success) setInstallable(false);
    } catch {if (generation.current === run) setStatus('No se pudo descargar el paquete. Comprueba la conexión y la compatibilidad del navegador.');}
    finally {if (generation.current === run) setListening(false);}
  }
  return <details className="card command-tools"><summary>Comandos por voz o texto</summary>
    <p>Conversa para preparar acciones y revísalas antes de aplicarlas: si falta un dato, el asistente lo pregunta y pide confirmación. Guardar una serie requiere su botón habitual. La voz solo se activa con procesamiento local compatible.</p>
    {turns.length > 0 && <ol className="dialogue" role="log" aria-label="Conversación con el asistente">{turns.map((turn, index) => <li key={index} className={turn.who === 'Tú' ? 'from-user' : 'from-assistant'}><strong>{turn.who}:</strong> {turn.text}</li>)}</ol>}
    <form onSubmit={send}><label className="field"><span>Instrucción</span><input value={text} disabled={disabled || listening} onChange={e => setText(e.target.value)} placeholder="Prepara una serie de 150 kilos y 3 repeticiones"/></label>
    <div className="actions"><button type="submit" className="primary" disabled={disabled || listening || !text.trim()}>Enviar</button><button type="button" disabled={disabled || listening} onClick={start}>Hablar en castellano</button>{listening && <button type="button" onClick={stop}>Cancelar escucha</button>}
      {installable && <button type="button" disabled={disabled || listening} onClick={install}>Descargar castellano para voz local</button>}
      <button type="button" disabled={disabled || listening || !command} onClick={() => {if (apply(command) === false) {setStatus('No se ha aplicado. Revisa el aviso y corrige la instrucción o el contexto.'); return;} setText(''); setStatus('Acción aplicada al borrador. No se ha guardado ninguna serie.');}}>Aplicar comando revisado</button></div></form>
    <label className="check"><input type="checkbox" checked={aloud} onChange={e => {setAloud(e.target.checked); if (!e.target.checked) window.speechSynthesis?.cancel();}}/> <span>Leer las respuestas en voz alta (voz local)</span></label>
    <p aria-live="polite">{command ? `Acción propuesta: ${command.label}.` : text && !dialogue.pending ? 'Pulsa Enviar para conversar, o escribe un comando completo para aplicarlo directamente.' : ''} {status}</p>
    <small>Ejemplos: «Prepara una serie» (te preguntará kilos y repeticiones), «¿Qué me recomiendas?», «¿Cuál fue mi última serie?», «¿Cómo va el modelo?», «Abre el análisis», «Prepara una serie de 150 kilos y 3 repeticiones», «Pon el descanso en 4 minutos», «Ve al fotograma 30», «Pon el objetivo de subida en 1,5 segundos», «He sentido la subida rápida». Los comandos de revisión requieren un vídeo cargado; no confirman visibilidad ni guardan mediciones.</small>
  </details>;
}
