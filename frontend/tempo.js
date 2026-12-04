// Los tiempos proceden exclusivamente del índice real del vídeo.
export function phaseTimings(points, intervals, times, concentricFirst = false) {
  const byFrame = new Map(points.map(p => [p.frame, p]));
  let previousEnd = -1;
  return intervals.map((interval, index) => {
    const {start, bottom, end} = interval;
    const validIndices = [start, bottom, end].every(f => Number.isInteger(f) && f >= 0 && f < times.length);
    const segment = points.filter(p => start <= p.frame && p.frame <= end);
    const valid = validIndices && previousEnd <= start && start < bottom && bottom < end &&
      [start, bottom, end].every(f => byFrame.get(f)?.valid) && segment.every(p => p.valid) &&
      [times[start], times[bottom], times[end]].every(Number.isFinite) && times[start] < times[bottom] && times[bottom] < times[end] &&
      (concentricFirst ? byFrame.get(bottom).y < byFrame.get(start).y && byFrame.get(end).y >= byFrame.get(bottom).y
        : byFrame.get(bottom).y > byFrame.get(start).y && byFrame.get(bottom).y > byFrame.get(end).y);
    // Con concentricFirst (peso muerto) la subida va del inicio al bloqueo y la bajada es el tramo posterior.
    const first = valid ? times[bottom]-times[start] : null, second = valid ? times[end]-times[bottom] : null;
    previousEnd = Math.max(previousEnd, end);
    return {repetition: index+1, valid, descent: concentricFirst ? second : first,
      ascent: concentricFirst ? first : second, total: valid ? times[end]-times[start] : null};
  });
}

export function tempoFeedback(rows, target, perception) {
  const valid = rows.filter(row => row.valid);
  if (!valid.length || !Number.isFinite(target) || target <= 0) return null;
  const mean = valid.reduce((sum, row) => sum+row.ascent, 0)/valid.length;
  const category = mean > target*1.2 ? 'lenta' : mean < target*.8 ? 'rápida' : 'dentro del objetivo';
  const conflict = perception !== 'sin indicar' && perception !== category;
  const verb = text => text === 'dentro del objetivo' ? 'está' : 'es';
  return {mean, category, conflict, message: conflict
    ? `La subida medida ${verb(category)} ${category}, pero tu percepción ${verb(perception)} ${perception}. Revisa los límites de fase y el tiempo original; ambas fuentes se conservan sin sustituirse.`
    : `La subida medida ${verb(category)} ${category}.${perception === 'sin indicar' ? ' Puedes añadir tu percepción para contrastarla.' : ' Coincide con tu percepción.'}`};
}
