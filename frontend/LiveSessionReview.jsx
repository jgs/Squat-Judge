// Avisos de calidad de la captura en directo y resumen exportable de la sesión de webcam.
import {sessionExport} from './liveSession.js';

export function LiveCaptureFeedback({quality,running}){
  return running?<aside className={`live-capture-feedback ${quality?.usable?'capture-good':''}`} aria-label="Calidad del seguimiento"><strong>{quality?.title || 'Preparando seguimiento'}</strong><p>{quality?.hint || 'Espera a que aparezcan las articulaciones.'}</p><small>{quality?.samples?`${quality.valid} de ${quality.samples} lecturas recientes con las cuatro articulaciones visibles. Esto mide disponibilidad, no precisión del veredicto.`:'Sin lecturas todavía.'}</small></aside>:null;
}

export default function LiveSessionReview({entries,startedAt,count,onReview}){
  const summary=sessionExport(entries,startedAt,count);
  function download(){
    const data=new Blob([JSON.stringify(summary,null,2)],{type:'application/json'});
    const url=URL.createObjectURL(data),link=document.createElement('a');
    link.href=url;link.download=`resumen-webcam-${new Date().toISOString().slice(0,10)}.json`;
    link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  return <>
    {!!entries.length && <section className="live-session-review" aria-label="Resumen de la captura"><div className="card-heading"><div><p className="eyebrow">ESTA CAPTURA · EN MEMORIA</p><h3>Revisa tus repeticiones</h3></div><button onClick={download}>Descargar resumen JSON</button></div>
      <div className="live-session-totals"><span>Suficientes: <b>{summary.totals.sufficient}</b></span><span>Insuficientes: <b>{summary.totals.insufficient}</b></span><span>Por revisar: <b>{summary.totals.uncertain+summary.totals.not_evaluable}</b></span><span>Pendientes: <b>{summary.totals.pending}</b></span></div>
      <div className="table-scroll"><table><thead><tr><th>Repetición</th><th>Tiempo observado</th><th>Lectura al analizar</th><th>Tu revisión</th></tr></thead><tbody>{[...entries].reverse().map(row=><tr key={row.id}><td>{row.rep}</td><td>{row.duration_seconds==null?'—':`${row.duration_seconds.toLocaleString('es-ES')} s`}</td><td>{row.title}{row.method==='session_references' && <small> · según tus referencias</small>}</td><td>{row.calibration_reference?<span>Referencia de calibración · excluida</span>:<select aria-label={`Tu revisión de la repetición ${row.rep}`} disabled={row.verdict==='pending' || !onReview} value={row.human_label || ''} onChange={event=>onReview(row.id,event.target.value)}><option value="">Sin revisar</option><option value="sufficient">Suficiente</option><option value="insufficient">Superficial</option><option value="uncertain">Dudosa</option><option value="not_evaluable">No se aprecia</option></select>}</td></tr>)}</tbody></table></div>
      <section aria-label="Comparación con tu revisión"><h4>Resultado de la prueba</h4><p>{summary.comparison.reviewed} de {summary.comparison.eligible} repeticiones revisadas · {summary.comparison.calibration_excluded} referencias excluidas.</p><div className="live-session-totals"><span>Coincidencias: <b>{summary.comparison.correct}</b></span><span>Superficiales aceptadas: <b>{summary.comparison.false_acceptance}</b></span><span>Buenas rechazadas: <b>{summary.comparison.false_rejection}</b></span><span>Sin conclusión: <b>{summary.comparison.abstained}</b></span></div><small>Los fallos se calculan solo con tus revisiones «Suficiente» o «Superficial». Las dudosas quedan separadas. Es un contraste personal con el resultado del modelo visible, no una validación independiente.</small></section>
      <p>Últimos 50 resultados recibidos. Los cambios posteriores de referencias no reescriben estas lecturas. El tiempo va desde el inicio detectado hasta la vuelta a la posición de pie; no mide velocidad de la barra. Al abrir otra captura o reiniciar el contador se vacía este resumen.</p>
      <small>La exportación es voluntaria e incluye solo resultados y tiempos, sin imágenes ni vídeo. Son estimaciones experimentales, no etiquetas verificadas.</small>
    </section>}
  </>;
}
