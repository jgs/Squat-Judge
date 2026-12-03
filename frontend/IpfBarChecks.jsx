// Tabla de comprobaciones de la trayectoria de la barra frente a la referencia IPF (ipfChecks.js).
import {barRuleChecks} from './ipfChecks.js';

const STATE = {ok: 'Correcto', warn: 'Revisar', unknown: 'Sin datos claros'};
const NOTE = {
  'Press banca': 'La IPF exige la barra inmóvil en el pecho antes de la orden «Press», sin bajadas durante la subida, y brazos bloqueados e inmóviles hasta la orden «Rack».',
  'Peso muerto': 'La IPF exige que la barra no baje antes del bloqueo y mantenerla arriba, con rodillas bloqueadas y hombros atrás, hasta la orden «Tierra».',
  Sentadilla: 'La IPF no permite que la barra baje durante la subida.'};

/** Señales IPF que se pueden leer en la trayectoria revisada. La postura (glúteos, rodillas) se valora en «Evaluar sentadilla → Press banca y peso muerto». */
export default function IpfBarChecks({points, intervals, video, exercise, ready}) {
  const rows = ready ? barRuleChecks(points, intervals, video.times, exercise) : [];
  return <section className="card ipf-bar-checks" aria-label="Referencia IPF en la trayectoria">
    <h3>Referencia IPF en la trayectoria de la barra</h3>
    <p>{NOTE[exercise] || NOTE.Sentadilla} Aquí se comprueba lo que se puede ver en los puntos que has revisado.</p>
    {!ready ? <p className="notice">Confirma el tiempo original y revisa la calidad del vídeo para ver estas comprobaciones.</p>
      : !rows.length ? <p>Añade un intervalo de repetición para ver sus comprobaciones.</p>
        : rows.map(row => <div key={row.repetition} className="ipf-rep"><h4>Repetición {row.repetition}</h4>
          {row.valid ? <ul>{row.checks.map(check => <li key={check.id} className={`ipf-check ipf-${check.state}`}><strong>{STATE[check.state]} · {check.label}.</strong> {check.text}</li>)}</ul>
            : <p>Revisa el intervalo o la visibilidad de los puntos de esta repetición.</p>}</div>)}
    <small>Lectura experimental de la trayectoria. Aquí no se oyen las órdenes del juez (eso se hace con el audio en «Evaluar sentadilla → Press banca y peso muerto»), no se ven los glúteos, los pies ni el bloqueo de codos o rodillas, y no certifica el levantamiento.</small>
  </section>;
}
