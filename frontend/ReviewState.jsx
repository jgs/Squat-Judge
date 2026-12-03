// Indicador común de en qué punto está un dato: lo propone la aplicación, lo ha revisado la persona o ya está en el historial.
import Icon from './Icon.jsx';

export const REVIEW_STATES = ['Propuesta', 'Revisada', 'Guardada'];
const MEANING = ['La aplicación lo propone. Todavía no cuenta.', 'Lo has comprobado tú. Aún no está en el historial.', 'Está en el historial de la sesión.'];

/** `current` es el índice del estado actual (0 propuesta, 1 revisada, 2 guardada). `note` explica qué falta para avanzar. */
export function ReviewState({current, note, label = 'Estado de la medición'}) {
  return <div className="review-state" role="group" aria-label={label}>
    <ol className="evaluation-steps">{REVIEW_STATES.map((name, index) => <li key={name} className={index < current ? 'done' : index === current ? 'current' : ''} aria-current={index === current ? 'step' : undefined}>
      <span className="step-number">{index < current ? <Icon name="check" size={15}/> : index+1}</span><span><strong>{name}</strong><small>{MEANING[index]}</small></span></li>)}</ol>
    <p role="status"><strong>Estado actual: {REVIEW_STATES[current].toLowerCase()}.</strong> {note}</p>
  </div>;
}
