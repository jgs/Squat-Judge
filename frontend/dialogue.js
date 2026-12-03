// Gestor de diálogo local y determinista: reglas y huecos, sin modelo de lenguaje ni envío de datos.
// Prepara acciones sobre el borrador y responde con datos del historial; nunca guarda por sí mismo.
import {parseCommand} from './Commands.jsx';

const UNITS = {cero: 0, un: 1, uno: 1, una: 1, dos: 2, tres: 3, cuatro: 4, cinco: 5, seis: 6, siete: 7, ocho: 8, nueve: 9, diez: 10, once: 11, doce: 12, trece: 13,
  catorce: 14, quince: 15, dieciseis: 16, diecisiete: 17, dieciocho: 18, diecinueve: 19, veinte: 20, veintiuno: 21, veintidos: 22, veintitres: 23, veinticuatro: 24,
  veinticinco: 25, veintiseis: 26, veintisiete: 27, veintiocho: 28, veintinueve: 29};
const TENS = {treinta: 30, cuarenta: 40, cincuenta: 50, sesenta: 60, setenta: 70, ochenta: 80, noventa: 90};
const HUNDREDS = {cien: 100, ciento: 100, doscientos: 200, trescientos: 300, cuatrocientos: 400, quinientos: 500};
const WORD = Object.keys({...UNITS, ...TENS, ...HUNDREDS}).join('|');

export const normalize = text => text.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[¿?¡!.]+/g, ' ').replace(/\s+/g, ' ').trim();

// «ciento veinte» → «120», «dos y medio» → «2,5». El reconocimiento de voz suele dar cifras, pero no siempre.
export function digits(text) {
  const run = new RegExp(`\\b(?:${WORD})(?: (?:y )?(?:${WORD}))*\\b`, 'g');
  return text.replace(run, words => String(words.split(' ').filter(w => w !== 'y').reduce((sum, w) => sum+(UNITS[w] ?? TENS[w] ?? HUNDREDS[w]), 0)))
    .replace(/(\d+) y medio/g, '$1,5');
}

const amount = value => Number(String(value).replace(',', '.'));
const kg = value => `${amount(value).toLocaleString('es-ES')} kg`;
const HELP = 'Puedo preparar una serie («prepara una serie de 100 kilos y 5 repeticiones»), cambiar el descanso, abrir una sección, decirte tu última serie, ' +
  'la recomendación para la siguiente o cómo va el modelo. Solo preparo el borrador: guardar sigue siendo cosa tuya.';

function slots(s) {
  const found = {};
  const pair = s.match(/(\d+(?:[.,]\d+)?) ?(?:kilos|kilo|kg)? ?(?:x|por) ?(\d+)\b/);
  const load = s.match(/(\d+(?:[.,]\d+)?) ?(?:kilos|kilo|kg)\b/);
  const reps = s.match(/(\d+) ?(?:repeticiones|repeticion|reps|rep|veces)\b/);
  const rest = s.match(/descans\w* (?:de |en |a )?(\d+) ?(segundos|segundo|minutos|minuto|s|min)\b/);
  if (pair) {found.load = pair[1]; found.reps = pair[2];}
  if (load) found.load = load[1];
  if (reps) found.reps = reps[1];
  if (rest) found.rest = String(Number(rest[1])*(rest[2].startsWith('min') ? 60 : 1));
  return found;
}

function validate(set) {
  if (set.load != null && !(amount(set.load) > 0 && amount(set.load) <= 1000)) return 'La carga tiene que estar entre 0 y 1000 kilos. ¿Con cuántos kilos?';
  if (set.reps != null && !(Number.isInteger(Number(set.reps)) && set.reps >= 1 && set.reps <= 100)) return 'Las repeticiones tienen que ser un número entre 1 y 100. ¿Cuántas repeticiones?';
  if (set.rest != null && !(set.rest > 0 && set.rest <= 3600)) return 'El descanso tiene que estar entre 1 segundo y 60 minutos. ¿Cuánto descanso?';
  return '';
}

function advance(set) {
  const problem = validate(set);
  if (problem) {
    const cleared = {...set};
    if (problem.includes('carga')) delete cleared.load; else if (problem.includes('repeticiones')) delete cleared.reps; else delete cleared.rest;
    return {state: {pending: {...cleared, awaiting: problem.includes('carga') ? 'load' : problem.includes('repeticiones') ? 'reps' : 'rest'}}, reply: problem};
  }
  if (set.load == null && set.rest != null && set.reps == null && set.only === 'rest')
    return {state: {pending: {...set, awaiting: 'confirm'}}, reply: `Pongo el descanso en ${set.rest} segundos. ¿Lo aplico?`};
  if (set.load == null) return {state: {pending: {...set, awaiting: 'load'}}, reply: '¿Con cuántos kilos?'};
  if (set.reps == null) return {state: {pending: {...set, awaiting: 'reps'}}, reply: `${kg(set.load)}. ¿Cuántas repeticiones?`};
  return {state: {pending: {...set, awaiting: 'confirm'}},
    reply: `Preparo ${kg(set.load)} × ${set.reps} ${Number(set.reps) === 1 ? 'repetición' : 'repeticiones'}${set.rest ? ` con ${set.rest} segundos de descanso` : ''}. ¿Lo aplico?`};
}

function command(set) {
  const patch = {};
  if (set.load != null) patch.load = String(set.load).replace('.', ',');
  if (set.reps != null) patch.reps = String(Number(set.reps));
  if (set.rest != null) patch.rest = String(set.rest);
  return {patch, section: 'Sesión actual', label: 'Preparar serie conversada'};
}

const mean = values => values.reduce((a, b) => a+b, 0)/values.length;

/** «60 kg × 3, sin medición de velocidad»: identifica la serie de la que parte una recomendación. */
export const setLabel = set => `${kg(set.load)} × ${set.reps}` +
  (set.velocities?.length ? `, velocidad media ${mean(set.velocities).toLocaleString('es-ES', {maximumFractionDigits: 2})} m/s` : ', sin medición de velocidad');

/** Devuelve {state, reply, command?}. `command` solo aparece cuando la persona ha confirmado o la acción es inocua. */
export function respond(state, text, context = {}) {
  const s = digits(normalize(text));
  const pending = state?.pending;
  if (!s) return {state: state || {}, reply: 'No he recibido nada. Escribe o di una instrucción, o pide «ayuda».'};
  if (/^(cancela|cancelar|dejalo|olvidalo|nada)\b/.test(s) || pending && /^no$/.test(s))
    return {state: {}, reply: pending ? 'Cancelado. No he cambiado nada.' : 'No había nada pendiente.'};
  if (pending) {
    const given = slots(s);
    const bare = s.match(/^(?:no )?(?:mejor )?(?:son |con |a )?(\d+(?:[.,]\d+)?)$/);
    if (pending.awaiting === 'confirm' && /^(si|vale|ok|okay|de acuerdo|correcto|adelante|aplicalo|aplica|hazlo|confirmo|perfecto)\b/.test(s))
      return {state: {}, command: command(pending), reply: 'Hecho. Lo he dejado preparado en el borrador de la serie; no se ha guardado nada. Revísalo y pulsa «Guardar serie» cuando la termines.'};
    if (bare && ['load', 'reps', 'rest'].includes(pending.awaiting)) given[pending.awaiting] = bare[1];
    if (Object.keys(given).length) return advance({...pending, ...given});
    if (pending.awaiting === 'confirm') return {state, reply: 'Dime «sí» para aplicarlo, «no» para cancelar, o corrige un dato: por ejemplo «6 repeticiones».'};
    return {state, reply: pending.awaiting === 'load' ? 'Necesito la carga en kilos, por ejemplo «100 kilos».' : pending.awaiting === 'reps' ? 'Necesito el número de repeticiones, por ejemplo «5».' : 'Necesito el descanso, por ejemplo «3 minutos».'};
  }
  if (/\b(ayuda|que puedes hacer|que sabes hacer|que comandos|como funciona esto)\b/.test(s)) return {state: {}, reply: HELP};
  if (/^(hola|buenas|buenos dias|buenas tardes)\b/.test(s)) return {state: {}, reply: `Hola. ${HELP}`};
  if (/^(gracias|muchas gracias)\b/.test(s)) return {state: {}, reply: 'De nada.'};
  if (/\b(ultima serie|serie anterior|que hice (antes|la ultima vez))\b/.test(s)) {
    const last = context.last;
    if (!last) return {state: {}, reply: 'Todavía no hay ninguna serie realizada en esta sesión.'};
    return {state: {}, reply: `Tu última serie fue de ${kg(last.load)} × ${last.reps}, con ${last.rest} segundos de descanso` +
      (last.velocities?.length ? ` y una velocidad media de ${mean(last.velocities).toLocaleString('es-ES', {maximumFractionDigits: 2})} m/s.` : ', sin medición de velocidad.')};
  }
  if (/\b(recomiend\w*|que hago ahora|siguiente serie|proxima serie|que carga (pongo|uso|toca)|subo o bajo)\b/.test(s)) {
    const r = context.recommendation;
    if (!r) return {state: {}, reply: 'Aún no puedo recomendar nada: registra primero una serie realizada en esta sesión.'};
    const about = context.last ? `Sobre tu última serie realizada (${setLabel(context.last)}): ` : '';
    const why = r.reasons?.[0] ? ` Motivo: ${r.reasons[0].replace(/[. ]+$/, '')}.` : '';
    if (r.load == null) return {state: {}, reply: `${about}${r.action}.${why} No propongo una carga concreta; la decisión es tuya.`};
    return {state: {pending: {load: r.load, rest: r.rest, reps: context.last?.reps, awaiting: 'confirm'}},
      reply: `${about}${r.action}: ${kg(r.load)} con ${r.rest} segundos de descanso.${why} Es una regla del prototipo, no una prescripción. ¿Preparo esa serie?`};
  }
  if (/\b(como va|estado de|que le falta|que falta|esta calibrado)\b.*\b(modelo|gemelo|calibra\w*)\b|\besta calibrado\b/.test(s)) {
    const missing = (context.wizard?.checks || []).filter(([, ok]) => !ok).map(([label, , hint]) => hint || label);
    if (context.model?.calibrated) return {state: {}, reply: `El modelo de esta sesión está calibrado con ${context.model.count} series válidas. Es experimental y solo interpola entre las cargas medidas.`};
    return {state: {}, reply: missing.length ? `El modelo todavía no está calibrado. Falta: ${missing.join('; ')}.` : 'El modelo todavía no está calibrado. Selecciona una sesión para ver qué falta.'};
  }
  const given = slots(s);
  const wantsSet = /\b(serie|series)\b/.test(s) && /\b(prepara\w*|apunta\w*|anota\w*|registra\w*|quiero|voy a|ponme|pon|hacer|hago|toca)\b/.test(s);
  if (wantsSet || given.load != null || given.reps != null) {
    if (!context.session) return {state: {}, reply: 'Primero crea o selecciona una sesión en «Sesión actual»; después te preparo la serie.'};
    return advance(given);
  }
  if (given.rest != null) {
    if (!context.session) return {state: {}, reply: 'Primero crea o selecciona una sesión en «Sesión actual».'};
    return advance({...given, only: 'rest'});
  }
  const direct = parseCommand(text) || parseCommand(s);
  if (direct) return {state: {}, command: direct, reply: `${direct.label}.`};
  return {state: {}, reply: 'No te he entendido. Prueba con «prepara una serie de 100 kilos y 5 repeticiones», «¿qué me recomiendas?» o «ayuda».'};
}
