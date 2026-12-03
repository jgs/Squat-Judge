// Pasos de la revisión de un vídeo y su estado, calculados a partir del borrador de trabajo.
export function reviewSteps(workspace) {
  const w = workspace || {};
  return [
    {label: 'Cargar el vídeo', done: !!w.video, target: 'review-video', help: 'Selecciona una grabación lateral y espera a que se indexe.'},
    {label: 'Revisar la trayectoria', done: (w.points?.length || 0) >= 3 && w.points.every(p => p.valid), target: 'review-points', help: 'Marca al menos inicio, punto de giro (fondo, pecho o bloqueo) y final. Revisa las propuestas y las oclusiones; el número de puntos por sí solo no garantiza calidad.'},
    {label: 'Delimitar las repeticiones', done: (w.intervals?.length || 0) > 0, target: 'review-phases', help: 'Selecciona el inicio, el punto de giro (fondo, pecho o bloqueo) y el final de cada repetición. El cálculo comprobará el orden y la visibilidad.'},
    {label: 'Confirmar escala y tiempo', done: !!(w.spatial && w.reference?.original_timing && w.reference?.description?.trim() && w.reference.method !== 'assumed' && Number(String(w.calibration?.meters || '').replace(',', '.')) > 0), target: 'review-calibration', help: 'Indica longitud y procedencia. Confirma cámara fija, mismo plano y archivo sin cámara lenta.'},
    {label: 'Calcular y revisar', done: !!(w.analysis?.analysis_id && !w.dirty && w.reviewed && !w.invalid), target: 'review-results', help: 'Calcula y comprueba los resultados antes de confirmar y volver al registro de la serie.'},
  ];
}
