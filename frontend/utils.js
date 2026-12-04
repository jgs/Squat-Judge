// Utilidades compartidas: formato numérico y de fechas en castellano, lectura tolerante de entradas,
// llamadas a la API local y construcción del borrador de una serie.
export const number = (value, digits = 2) => value == null ? 'Datos insuficientes' : new Intl.NumberFormat('es-ES', {maximumFractionDigits: digits, minimumFractionDigits: digits}).format(value);
export const decimal = value => value == null ? '' : String(value).replace('.', ',');
export const today = () => new Intl.DateTimeFormat('sv-SE', {timeZone: 'Europe/Madrid'}).format(new Date());
export const dateLabel = value => {
  const parsed = new Date(String(value).length === 10 ? `${value}T12:00:00` : value);
  // Un historial importado puede traer una fecha que el servidor acepta y el navegador no sabe leer:
  // se muestra tal cual en lugar de dejar la pantalla en blanco.
  if (Number.isNaN(parsed.getTime())) return String(value);
  return new Intl.DateTimeFormat('es-ES', {timeZone: 'Europe/Madrid', year: 'numeric', month: '2-digit', day: '2-digit',
    ...(String(value).length > 10 ? {hour: '2-digit', minute: '2-digit'} : {})}).format(parsed);
};
export function parseNumber(value, label, {min = 0, max = Infinity, integer = false} = {}) {
  const raw = String(value).trim();
  if (!/^[+-]?\d+(?:[.,]\d+)?$/.test(raw)) throw new Error(`${label}: introduzca un número válido (se admite coma decimal).`);
  const parsed = Number(raw.replace(',', '.'));
  if (!Number.isFinite(parsed) || parsed < min || parsed > max || (integer && !Number.isInteger(parsed))) throw new Error(`${label}: valor fuera de rango${Number.isFinite(max) && !integer ? ` (entre ${decimal(min)} y ${decimal(max)})` : ''}.`);
  return parsed;
}
// Un punto y coma sobrante al final («0,60;0,56;») no es un dato: se ignora en lugar de rechazar toda la lista.
export const velocities = text => text.trim() ? text.trim().replace(/;\s*$/, '').split(';').map(x => {
  if (/\d[.,]\d+\s*[, ]\s*\d/.test(x)) throw new Error('Velocidad: separe las repeticiones con punto y coma, por ejemplo 0,62; 0,58; 0,55.');
  return parseNumber(x, 'Velocidad', {min: Number.MIN_VALUE, max: 5});
}) : [];
// Los navegadores describen en inglés por qué no abre la cámara; aquí se dice en castellano.
export function cameraProblem(error) {
  return {NotAllowedError: 'No se ha permitido la cámara. Revisa el permiso del navegador.',
    NotFoundError: 'No se ha encontrado ninguna cámara en este equipo.',
    NotReadableError: 'La cámara está ocupada por otro programa o no responde.',
    OverconstrainedError: 'La cámara no admite la resolución pedida.'}[error?.name] || 'No se pudo abrir la cámara.';
}
// «Calibrado» solo dice que hay datos para una recta. Esta frase añade si esa recta predice bien.
export function fitLabel(model) {
  if (!model?.calibrated) return '';
  if (!Number.isFinite(model.r2)) return 'Recta disponible · experimental';
  const share = Math.round(model.r2*100);
  return model.r2 >= .5 ? `Recta disponible · explica el ${share} % de la variación entre series` : `Recta disponible, pero poco fiable · explica solo el ${share} % de la variación entre series`;
}
// El borrador de la serie sobrevive a una recarga de la pestaña. Solo texto del formulario: nunca vídeo ni marcas.
const DRAFTS = 'gemelo-borradores';
export function readDrafts() {
  try {
    const stored = JSON.parse(sessionStorage.getItem(DRAFTS) || '{}');
    if (!stored || typeof stored !== 'object' || Array.isArray(stored)) return {};
    // Una medición de vídeo depende de un análisis que no sobrevive a la recarga: vuelve a «Sin medición».
    return Object.fromEntries(Object.entries(stored).filter(([, d]) => d && typeof d === 'object')
      .map(([key, d]) => [key, {...blankSeries(), ...d, retain_video: false, ...(d.source === 'video' ? {source: 'manual', velocities: ''} : {})}]));
  } catch {return {};}
}
export function writeDrafts(drafts) {
  try {sessionStorage.setItem(DRAFTS, JSON.stringify(drafts));} catch {/* almacenamiento no disponible: se sigue sin recordar */}
}
export const blankSeries = () => ({status: 'done', load: '60', reps: '3', rest: '180', rpe: '', rir: '', pain: false, incident: '', notes: '', source: 'manual', device: '', velocities: '', quality: 'valid', plan_id: '', retain_video: false});
export const resetAfterSet = draft => ({...draft, status: 'done', source: 'manual', velocities: '', pain: false, incident: '', notes: '', rpe: '', rir: '', plan_id: '', retain_video: false});
// Solo «Dispositivo independiente» envía las velocidades escritas a mano: con «Sin medición» el campo se oculta
// y lo que quedara escrito en él no debe viajar al servidor, que rechazaría la serie.
export function seriesPayload(draft, sessionId, workspace) {
  const measured = draft.source === 'video';
  if (measured && (!workspace?.analysis?.analysis_id || workspace.used || workspace.dirty)) throw new Error('Revise y confirme el vídeo antes de guardar la medición.');
  return {session_id: sessionId, status: draft.status,
    load: parseNumber(draft.load, 'Carga', {max: 1000}), reps: parseNumber(draft.reps, 'Repeticiones', {min: 1, max: 100, integer: true}),
    rest: parseNumber(draft.rest, 'Descanso', {max: 3600, integer: true}),
    rpe: draft.rpe.trim() ? parseNumber(draft.rpe, 'RPE', {min: 1, max: 10}) : null,
    rir: draft.rir.trim() ? parseNumber(draft.rir, 'RIR', {max: 10, integer: true}) : null,
    pain: draft.pain, incident: draft.incident, notes: draft.notes, source: draft.source, device: draft.device,
    quality: draft.quality, velocities: draft.source === 'device' ? velocities(draft.velocities) : [], plan_id: draft.plan_id || null,
    video_token: workspace?.video?.token || null, analysis_id: measured ? workspace.analysis.analysis_id : null,
    retain_video: draft.retain_video};
}
export function coordinates(clientX, clientY, rect, width, height) {
  if (!rect.width || !rect.height) throw new Error('El fotograma aún no está disponible.');
  return {x: Math.max(0, Math.min(width-1, Math.round((clientX-rect.left)*width/rect.width))),
    y: Math.max(0, Math.min(height-1, Math.round((clientY-rect.top)*height/rect.height)))};
}
export function scenarioRows(scenarios, explore, gain) {
  return scenarios.flatMap(row => [120, 240].map(rest => ({...row, rest,
    simulated: explore && row.velocity != null ? row.velocity * (1+gain/100*(rest-120)/120) : null})));
}
export async function request(url, {method = 'GET', body, revision, signal} = {}) {
  const headers = {};
  if (revision) headers['If-Match'] = revision;
  if (body && !(body instanceof FormData)) headers['Content-Type'] = 'application/json';
  let response;
  try {response = await fetch(url, {method, headers, credentials: 'same-origin', signal,
    body: body instanceof FormData ? body : body ? JSON.stringify(body) : undefined});}
  catch (error) {if (error.name === 'AbortError') throw error; throw new Error('No se pudo conectar con el servidor local. Compruebe que esté en marcha.');}
  if (!response.ok) {
    let detail;
    try { detail = (await response.json()).detail; } catch { /* Error sin cuerpo JSON. */ }
    throw new Error(typeof detail === 'string' ? detail : 'No se pudo completar la operación. Compruebe que el servidor local esté en marcha.');
  }
  try {return await response.json();} catch {throw new Error('No se recibió una respuesta válida del servidor local.');}
}

// Las sesiones anteriores a la ampliación no guardan ejercicio: son de sentadilla.
export const exerciseOf = session => session?.exercise || 'Sentadilla';
export const sessionName = session => `${exerciseOf(session)} · ${session.variant}`;
// Fases que se marcan en el vídeo. En el peso muerto la barra sube primero y el punto de giro es el bloqueo.
export function phaseLabels(exercise) {
  if (exercise === 'Peso muerto') return {concentricFirst: true, turn: 'Bloqueo', start: 'Inicio de subida', bottom: 'Bloqueo / final de subida', end: 'Final de bajada o del intervalo'};
  const turn = exercise === 'Press banca' ? 'Pecho' : 'Fondo';
  return {concentricFirst: false, turn, start: 'Inicio de bajada', bottom: `${turn} / inicio de subida`, end: 'Final de subida'};
}
