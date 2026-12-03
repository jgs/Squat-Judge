// Señales de la trayectoria revisada de la barra frente a la referencia del reglamento IPF.
// No oyen las órdenes del juez: comprueban los estados que esas órdenes exigen (barra inmóvil, sin bajadas en la subida).
export const PAUSE_SEEN = .3, PAUSE_MISSING = .15;

const tolerance = range => Math.max(2, .04*range);

const MAX_GAP = 2;
const adjacent = (a, b) => Math.abs(a.frame-b.frame) <= MAX_GAP;

// Tiempo que la barra permanece dentro de la tolerancia alrededor de un punto, sin saltar oclusiones ni huecos sin anotar.
// Devuelve null si el punto no tiene vecinos contiguos: sin ellos no se ha observado nada.
// «cut» indica que la parada no termina porque la barra se mueva, sino porque se acaban los puntos seguidos.
function dwell(list, index, times, tol) {
  const y = list[index].y, near = i => list[i].valid && Number.isFinite(times[list[i].frame]) && Math.abs(list[i].y-y) <= tol;
  let first = index, last = index;
  while (first > 0 && adjacent(list[first-1], list[first]) && near(first-1)) first--;
  while (last < list.length-1 && adjacent(list[last+1], list[last]) && near(last+1)) last++;
  const observed = (index > 0 && adjacent(list[index-1], list[index])) || (index < list.length-1 && adjacent(list[index+1], list[index]));
  const following = list[last+1];
  const cut = !following || !adjacent(following, list[last]) || !following.valid || !Number.isFinite(times[following.frame]);
  return observed ? {value: times[list[last].frame]-times[list[first].frame], cut} : null;
}
const dense = list => list.every((p, i) => !i || adjacent(list[i-1], p));
const SPARSE = {state: 'unknown', text: 'Hay pocos puntos seguidos en este tramo. Usa el seguimiento de la barra para verlo.'};

// Mayor bajada de la barra durante la fase de subida (la Y de imagen crece hacia abajo).
function reversal(points) {
  let top = Infinity, drop = 0;
  for (const p of points) {top = Math.min(top, p.y); drop = Math.max(drop, p.y-top);}
  return drop;
}

const seconds = value => `${value.toLocaleString('es-ES', {minimumFractionDigits: 2, maximumFractionDigits: 2})} s`;
const CUT = {state: 'unknown', text: 'El seguimiento termina con la barra todavía quieta. Sigue la barra un poco más para ver cuánto dura.'};
const held = (dwelt, yes, no, short) => dwelt === null ? SPARSE : heldFor(dwelt.value, dwelt.cut, yes, no, short);
const heldFor = (value, cut, yes, no, short) => value >= PAUSE_SEEN ? {state: 'ok', text: `${yes} (${seconds(value)}).`}
  : cut ? CUT : value < PAUSE_MISSING ? {state: 'warn', text: `${no} (${seconds(value)}).`} : {state: 'unknown', text: `${short} (${seconds(value)}). Revisa el vídeo.`};

export function barRuleChecks(points, intervals, times, exercise) {
  const sorted = points.filter(p => Number.isFinite(p.y)).sort((a, b) => a.frame-b.frame);
  const concentricFirst = exercise === 'Peso muerto';
  return intervals.map((interval, index) => {
    const {start, bottom: turn, end} = interval;
    const segment = sorted.filter(p => start <= p.frame && p.frame <= end);
    const at = frame => segment.findIndex(p => p.frame === frame);
    const [iStart, iTurn, iEnd] = [at(start), at(turn), at(end)];
    const usable = start < turn && turn < end && [iStart, iTurn, iEnd].every(i => i >= 0) && segment.every(p => p.valid) && segment.length >= 5 &&
      segment.every(p => Number.isFinite(times[p.frame])) &&
      (concentricFirst ? segment[iTurn].y < segment[iStart].y : segment[iTurn].y > segment[iStart].y && segment[iTurn].y > segment[iEnd].y);
    if (!usable) return {repetition: index+1, valid: false, checks: []};
    const range = Math.abs(segment[iStart].y-segment[iTurn].y), tol = tolerance(range);
    const rising = concentricFirst ? segment.slice(iStart, iTurn+1) : segment.slice(iTurn);
    const drop = reversal(rising), checks = [];
    if (exercise === 'Press banca') {
      checks.push({id: 'pause', label: 'Pausa en el pecho (orden «Press»)', ...held(dwell(segment, iTurn, times, tol),
        'La barra queda inmóvil en el pecho', 'No se aprecia pausa: la barra toca y sube', 'Pausa muy breve')});
    }
    checks.push({id: 'reversal', label: 'Sin bajada de la barra durante la subida', ...(!dense(rising) ? SPARSE : drop > Math.max(3, .05*range)
      ? {state: 'warn', text: `La barra baja durante la subida (unos ${Math.round(drop/range*100)} % del recorrido). En competición es motivo de nulo.`}
      : {state: 'ok', text: 'La barra no baja durante la subida.'})});
    // Lo que ocurre tras el intervalo también cuenta: el bloqueo y la parada final siguen hasta la repetición siguiente.
    const next = intervals[index+1]?.start ?? Infinity;
    const until = sorted.filter(p => p.frame >= start && p.frame < Math.max(next, end+1));
    if (exercise === 'Peso muerto') {
      checks.push({id: 'lockout', label: 'Bloqueo mantenido arriba (orden «Tierra»)', ...held(dwell(until, until.findIndex(p => p.frame === turn), times, tol),
        'La barra queda inmóvil en lo alto', 'No se aprecia la barra inmóvil en lo alto', 'Bloqueo muy breve')});
    }
    if (exercise === 'Press banca') {
      const last = until.findIndex(p => p.frame === end);
      checks.push({id: 'lockout', label: 'Brazos bloqueados e inmóviles al final (orden «Rack»)', ...(last === until.length-1 || !adjacent(until[last], until[last+1])
        ? {state: 'unknown', text: 'No hay puntos después del final de la subida. Sigue la barra un poco más para verlo.'}
        : held(dwell(until.slice(last), 0, times, tol), 'La barra queda inmóvil arriba', 'La barra no se detiene arriba', 'Parada muy breve'))});
    }
    return {repetition: index+1, valid: true, checks};
  });
}
