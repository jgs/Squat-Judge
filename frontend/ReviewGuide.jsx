// Tarjeta «Tu siguiente paso»: muestra en qué punto de la revisión del vídeo está el borrador.
import {reviewSteps} from './reviewGuide.js';

export default function ReviewGuide({workspace}) {
  const steps = reviewSteps(workspace);
  const next = steps.find(step => !step.done);
  return <section className="card review-guide" aria-label="Guía del análisis">
    <h3>Tu siguiente paso</h3>
    <p>{next ? `${next.label}. ${next.help}` : 'Revisión preparada. Confirma y vuelve al formulario; guardar la serie sigue siendo una acción separada.'}</p>
    <ol>{steps.map(step => <li key={step.target}>{workspace?.video || step.target === 'review-video' ? <a href={`#${step.target}`}>{step.label}</a> : <span>{step.label}</span>}<span> · {step.done ? 'Preparado' : 'Pendiente'}</span></li>)}</ol>
    {workspace?.invalid && <p className="notice warning">Has marcado el vídeo como inválido. Corrige el problema o utiliza otra grabación antes de registrar una medición.</p>}
    <small>Esta guía refleja el estado del borrador. No certifica que la grabación ni la medida sean correctas.</small>
  </section>;
}
