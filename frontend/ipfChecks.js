// Señales de la trayectoria revisada de la barra frente a la referencia del reglamento IPF.
// No oyen las órdenes del juez: comprueban los estados que esas órdenes exigen (barra inmóvil, sin bajadas en la subida).
export const PAUSE_SEEN = .3, PAUSE_MISSING = .15;

const tolerance = range => Math.max(2, .04*range);

// Tiempo que la barra permanece dentro de la tolerancia alrededor de un fotograma, sin saltar oclusiones.
function dwell(segment, index, times, tol) {
  const y = segment[index].y;
  let first = index, last = index;
  while (first > 0 && segment[first-1].valid && Math.abs(segment[first-1].y-y) <= tol) first--;
  while (last < segment.length-1 && segment[last+1].valid && Math.abs(segment[last+1].y-y) <= tol) last++;
  return times[segment[last].frame]-times[segment[first].frame];
}

// Mayor bajada de la barra durante la fase de subida (la Y de imagen crece hacia abajo).
function reversal(points) {
  let top = Infinity, drop = 0;
  for (const p of points) {top = Math.min(top, p.y); drop = Math.max(drop, p.y-top);}
  return drop;
}

const seconds = value => `${value.toLocaleString('es-ES', {minimumFractionDigits: 2, maximumFractionDigits: 2})} s`;
const held = (value, yes, no, short) => value >= PAUSE_SEEN ? {state: 'ok', text: `${yes} (${seconds(value)}).`}
  : value < PAUSE_MISSING ? {state: 'warn', text: `${no} (${seconds(value)}).`} : {state: 'unknown', text: `${short} (${seconds(value)}). Revisa el vídeo.`};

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
    checks.push({id: 'reversal', label: 'Sin bajada de la barra durante la subida', ...(drop > Math.max(3, .05*range)
      ? {state: 'warn', text: `La barra baja durante la subida (unos ${Math.round(drop/range*100)} % del recorrido). En competición es motivo de nulo.`}
      : {state: 'ok', text: 'La barra no baja durante la subida.'})});
    if (exercise === 'Peso muerto') {
      checks.push({id: 'lockout', label: 'Bloqueo mantenido arriba (orden «Tierra»)', ...held(dwell(segment, iTurn, times, tol),
        'La barra queda inmóvil en lo alto', 'No se aprecia la barra inmóvil en lo alto', 'Bloqueo muy breve')});
    }
    if (exercise === 'Press banca') {
      const next = intervals[index+1]?.start ?? Infinity;
      const after = sorted.filter(p => p.frame >= end && p.frame < next);
      const stop = after.findIndex(p => !p.valid || Math.abs(p.y-after[0].y) > tol);
      const still = after.slice(0, stop < 0 ? after.length : stop);
      checks.push({id: 'lockout', label: 'Brazos bloqueados e inmóviles al final (orden «Rack»)', ...(after.length < 2
        ? {state: 'unknown', text: 'No hay puntos después del final de la subida. Sigue la barra un poco más para verlo.'}
        : held(times[still.at(-1).frame]-times[after[0].frame], 'La barra queda inmóvil arriba', 'La barra no se detiene arriba', 'Parada muy breve'))});
    }
    return {repetition: index+1, valid: true, checks};
  });
}
