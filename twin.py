"""Modelo interpretable y almacenamiento local del gemelo atleta-barra (sentadilla, press banca y peso muerto)."""
import copy
import hashlib
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from uuid import uuid4

SCHEMA = 1
VARIANTS = ['Barra alta', 'Barra baja', 'Frontal', 'Con pausa']
# El ejercicio es opcional en el historial: las sesiones anteriores a esta ampliación son de sentadilla.
DEFAULT_EXERCISE = 'Sentadilla'
EXERCISES = {DEFAULT_EXERCISE: VARIANTS,
             'Press banca': ['Agarre de competición', 'Agarre cerrado', 'Con pausa', 'Inclinado'],
             'Peso muerto': ['Convencional', 'Sumo', 'Rumano']}
# En el peso muerto la barra sube primero: la fase concéntrica va del inicio al punto de giro.
CONCENTRIC_FIRST = {'Peso muerto'}


def exercise_of(session):
    """Ejercicio de una sesión; las sesiones antiguas sin ese campo son de sentadilla."""
    return session.get('exercise', DEFAULT_EXERCISE)


def concentric_first(session):
    """Indica si en el ejercicio de la sesión la barra sube antes de bajar (peso muerto)."""
    return exercise_of(session) in CONCENTRIC_FIRST


def now():
    """Fecha y hora actuales en UTC, en formato ISO, para sellar registros."""
    return datetime.now(timezone.utc).isoformat()


def identifier():
    """Identificador aleatorio de 32 caracteres hexadecimales."""
    return uuid4().hex


def empty(mode='real'):
    """Historial vacío con el perfil y las reglas por defecto del modo indicado («real» o «demo»)."""
    return dict(schema=SCHEMA, mode=mode, athlete={'name': '', 'weight': 75},
                sessions=[], sets=[], decisions=[], models=[], comparisons=[],
                rules={'loss': 20.0, 'step': 2.5, 'max_change': 5.0})


def finite(value):
    """Verdadero solo para números reales finitos; descarta booleanos, NaN e infinitos."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate(data, mode):
    """Comprueba el historial completo antes de leerlo, guardarlo o importarlo y lo devuelve.

    Revisa sesiones, series, modelos y decisiones; recalcula las velocidades de vídeo a partir de su anotación y
    las predicciones a partir del modelo guardado, de modo que un archivo editado a mano no pase por bueno.
    Lanza ValueError con un mensaje en castellano que la interfaz muestra tal cual.
    """
    if not isinstance(data, dict) or data.get('schema') != SCHEMA or data.get('mode') != mode:
        raise ValueError('Formato o modo incompatible. Los datos reales y sintéticos se importan por separado.')
    for key in ('sessions', 'sets', 'decisions', 'models'):
        if not isinstance(data.get(key), list):
            raise ValueError('Historial incompleto.')
        ids = [item.get('id') for item in data[key]]
        if None in ids or len(ids) != len(set(ids)):
            raise ValueError('Identificadores ausentes o duplicados.')
    session_ids = {s['id'] for s in data['sessions']}
    for session in data['sessions']:
        if exercise_of(session) not in EXERCISES or session.get('variant') not in EXERCISES[exercise_of(session)]:
            raise ValueError('Ejercicio o variante desconocidos.')
        moment(session['date'], 'Fecha de sesión')
        if not isinstance(session.get('context'), str) or not session['context'].strip() or not isinstance(session.get('notes'), str):
            raise ValueError('Sesión sin contexto comparable o notas.')
    for record in data['sets']:
        if isinstance(record, dict):
            record.setdefault('velocities', [])
        if record.get('session_id') not in session_ids or record.get('status') not in ('planned', 'done'):
            raise ValueError('Serie sin sesión o estado válido.')
        for key in ('load', 'rest', 'reps'):
            if not finite(record.get(key)) or record[key] < 0:
                raise ValueError('Carga, descanso o repeticiones no válidos.')
        if record['reps'] < 1 or int(record['reps']) != record['reps']:
            raise ValueError('Repeticiones no válidas.')
        # Los mismos topes que aplica el formulario, para que un archivo editado a mano no los esquive.
        if record['load'] > 1000 or record['reps'] > 100 or record['rest'] > 3600:
            raise ValueError('Carga, descanso o repeticiones fuera de los límites: hasta 1000 kg, 100 repeticiones y 3600 s.')
        if any(not isinstance(record.get(key, ''), str) for key in ('notes', 'device')):
            raise ValueError('Notas o dispositivo no válidos.')
        if record.get('source') not in ('manual', 'video', 'device', 'synthetic'):
            raise ValueError('Procedencia desconocida.')
        if (mode == 'demo') != (record['source'] == 'synthetic'):
            raise ValueError('No se permite mezclar registros sintéticos y reales.')
        if any(not finite(v) or v <= 0 for v in record.get('velocities', [])):
            raise ValueError('Velocidades no válidas.')
        # Una errata como «60» en lugar de «0,60» deformaría la recta carga-velocidad.
        if any(v > 5 for v in record.get('velocities', [])):
            raise ValueError('Velocidad fuera de un rango plausible: se admiten hasta 5 m/s por repetición. Revise la coma decimal.')
        if record.get('rpe') is not None and not 1 <= record['rpe'] <= 10:
            raise ValueError('RPE fuera de rango.')
        if record.get('rir') is not None and not 0 <= record['rir'] <= 10:
            raise ValueError('RIR fuera de rango.')
        if record.get('quality') not in ('valid', 'invalid') or not isinstance(record.get('pain'), bool) or not isinstance(record.get('incident'), str):
            raise ValueError('Calidad, dolor o incidencia no válidos.')
        moment(record['created'], 'Fecha de la serie')
        if record.get('video_hash') and (not isinstance(record['video_hash'], str) or len(record['video_hash']) != 64 or any(c not in '0123456789abcdef' for c in record['video_hash'])):
            raise ValueError('Huella de vídeo inválida.')
        if record['source'] == 'manual' and record.get('velocities'):
            raise ValueError('No se admiten velocidades manuales sin procedencia medida.')
        if record['source'] == 'device' and not record.get('device'):
            raise ValueError('Falta el dispositivo de medición.')
        if record['source'] == 'video':
            evidence = record.get('evidence')
            if not isinstance(evidence, dict) or not evidence.get('video_hash') or not evidence.get('timing'):
                raise ValueError('Medición de vídeo sin trazabilidad.')
            validate_reference(evidence.get('reference'))
            if evidence.get('movement', 'eccentric_first') not in ('eccentric_first', 'concentric_first'):
                raise ValueError('Orden de fases desconocido en la medición de vídeo.')
            recalculated = analyse(evidence['points'], evidence['intervals'], evidence['calibration'], True,
                                   evidence.get('movement') == 'concentric_first')
            if recalculated['velocities'] != record['velocities'] or any(not r['valid'] for r in recalculated['rows']):
                raise ValueError('Las velocidades no coinciden con la anotación de vídeo.')
    if not isinstance(data.get('athlete'), dict):
        raise ValueError('Perfil ausente.')
    if (not isinstance(data['athlete'].get('name'), str) or len(data['athlete']['name']) > 120
            or not finite(data['athlete'].get('weight')) or not 1 <= data['athlete']['weight'] <= 500):
        raise ValueError('Perfil no válido.')
    rules = data.get('rules', {})
    if not all(finite(rules.get(k)) for k in ('loss', 'step', 'max_change')):
        raise ValueError('Reglas no válidas.')
    if not 5 <= rules['loss'] <= 50 or not 0 < rules['step'] <= rules['max_change'] <= 5:
        raise ValueError('Reglas fuera de los límites del prototipo.')
    sets = {s['id']: s for s in data['sets']}
    for model in data['models']:
        check_model(model, sets, mode)
    for d in data['decisions']:
        if d.get('after_set') not in sets or d.get('outcome_id') not in (None, *sets):
            raise ValueError('Decisión con referencias inválidas.')
        if not finite(d.get('load')) or d['load'] < 0 or not finite(d.get('rest')) or d['rest'] < 0:
            raise ValueError('Decisión inválida.')
        if d.get('action') not in ('Aceptar', 'Modificar', 'Rechazar') or not isinstance(d.get('note'), str):
            raise ValueError('Acción inválida.')
        moment(d['created'], 'Fecha de la decisión')
        recommendation = d.get('recommendation', {})
        check_model(recommendation.get('model', {}), sets, mode)
        if recommendation.get('action') not in ('Revisión humana', 'Mantener', 'Reducir', 'Aumentar'):
            raise ValueError('Recomendación inválida.')
        for key in ('predicted', 'observed', 'actual_load', 'actual_rest'):
            if key not in d or (d[key] is not None and (not finite(d[key]) or d[key] < 0)):
                raise ValueError('Predicción o resultado inválido.')
        if not isinstance(d.get('retrospective', False), bool):
            raise ValueError('Decisión inválida.')
        if d['predicted'] != predict(recommendation['model'], d['load']):
            raise ValueError('Predicción incoherente con la versión guardada.')
        if d['outcome_id'] is not None:
            outcome = sets[d['outcome_id']]
            if outcome['session_id'] != sets[d['after_set']]['session_id'] or d['outcome_id'] in recommendation['model']['training_ids']:
                raise ValueError('Resultado incompatible o incluido en el ajuste predictivo.')
            expected = mean(outcome['velocities']) if valid(outcome, mode == 'demo') else None
            if d['observed'] != expected or d['actual_load'] != outcome['load'] or d['actual_rest'] != outcome['rest']:
                raise ValueError('Resultado incoherente con la serie observada.')
    # Campo opcional para poder importar historiales anteriores sin perderlos.
    from calibration import check_comparisons
    check_comparisons(data)
    return data


def moment(text, label):
    """Fecha ISO guardada en el historial; si no se entiende, lo dice en castellano en vez de con el error de Python."""
    try:
        return datetime.fromisoformat(text)
    except (TypeError, ValueError) as error:
        raise ValueError(f'{label} no válida: se espera el formato AAAA-MM-DD.') from error


def check_model(model, sets, mode):
    """Exige que un modelo guardado sea trazable: mismo modo, versión, series de ajuste existentes y pendiente negativa."""
    if (not isinstance(model, dict) or model.get('source') != mode or
            not isinstance(model.get('calibrated'), bool) or not isinstance(model.get('training_ids'), list) or
            any(k not in sets for k in model['training_ids']) or not model.get('version')):
        raise ValueError('Modelo sin trazabilidad válida.')
    if model['calibrated']:
        if not all(finite(model.get(k)) for k in ('slope', 'intercept', 'min_load', 'max_load')) or model['slope'] >= 0:
            raise ValueError('Parámetros del modelo inválidos.')
        if 'r2' in model and (not finite(model['r2']) or not 0 <= model['r2'] <= 1):
            raise ValueError('Parámetros del modelo inválidos.')


class Store:
    """Archivo JSON de un modo («real» o «demo»). Valida al leer y al escribir, y escribe de forma atómica."""
    def __init__(self, path, mode):
        self.path, self.mode = Path(path), mode

    def read(self):
        """Devuelve el historial validado, o uno vacío si el archivo aún no existe."""
        if not self.path.exists():
            return empty(self.mode)
        return validate(json.loads(self.path.read_text(encoding='utf-8-sig')), self.mode)

    def write(self, data):
        """Valida y guarda. Escribe primero en un temporal y lo renombra, para no dejar un archivo a medias."""
        validate(data, self.mode)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix('.tmp')
        temporary.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2), encoding='utf-8')
        os.replace(temporary, self.path)


def valid(record, synthetic=False):
    """Indica si una serie sirve para ajustar y validar el modelo.

    Debe estar realizada, marcada como válida, con una velocidad medida por repetición (dispositivo o vídeo; en
    la demostración, sintética) y sin dolor ni incidencia declarados.
    """
    return (record.get('status') == 'done' and record.get('quality') == 'valid'
            and record.get('source') in (('synthetic',) if synthetic else ('device', 'video'))
            and bool(record.get('velocities'))
            and len(record['velocities']) == record['reps']
            and all(finite(v) and v > 0 for v in record['velocities'])
            and not record.get('pain') and not record.get('incident'))


def loss(velocities):
    """Pérdida de velocidad de la serie en porcentaje: última repetición frente a la más rápida."""
    return 100 * (1 - velocities[-1] / max(velocities)) if velocities else None


def fit(data, session):
    """Ajusta la recta carga-velocidad del atleta para sesiones comparables a la indicada.

    Son comparables las sesiones con el mismo ejercicio, variante y contexto. El modelo solo queda calibrado con
    al menos seis series válidas en tres cargas distintas y pendiente negativa (a más carga, menos velocidad).
    «Calibrado» significa que hay datos para trazar la recta, no que prediga bien: eso lo indica r2.
    La versión es una huella del contenido: mismos datos, misma versión.
    """
    # Solo sesiones de esa fecha o anteriores: la propuesta de una sesión antigua no puede apoyarse en entrenamientos
    # posteriores, aunque ya estén en el historial (por ejemplo, al pasar a limpio una libreta atrasada).
    comparable = {s['id'] for s in data['sessions'] if
                  (exercise_of(s), s['variant'], s['context']) == (exercise_of(session), session['variant'], session['context'])
                  and s['date'][:10] <= session['date'][:10]}
    rows = [r for r in data['sets'] if r['session_id'] in comparable and valid(r, data['mode'] == 'demo')]
    model = dict(id=identifier(), created=now(), exercise=exercise_of(session), variant=session['variant'], context=session['context'],
                 training_ids=[r['id'] for r in rows], count=len(rows), calibrated=False,
                 source=data['mode'], slope=None, intercept=None, references=[])
    loads = sorted({r['load'] for r in rows})
    model['references'] = [{'load': load, 'velocity': mean(mean(r['velocities']) for r in rows if r['load'] == load),
                            'n': sum(r['load'] == load for r in rows)} for load in loads]
    if len(rows) >= 6 and len(loads) >= 3:
        xs, ys = [r['load'] for r in rows], [mean(r['velocities']) for r in rows]
        mx, my = mean(xs), mean(ys)
        slope = sum((x-mx)*(y-my) for x, y in zip(xs, ys)) / sum((x-mx)**2 for x in xs)
        if slope < 0:
            intercept = my-slope*mx
            total = sum((y-my)**2 for y in ys)
            residual = sum((y-(intercept+slope*x))**2 for x, y in zip(xs, ys))
            # r2: parte de la variación de velocidad entre series que explica la carga. «Calibrado» solo dice
            # que hay datos para trazar una recta; r2 dice si esa recta sirve para predecir.
            model.update(calibrated=True, slope=slope, intercept=intercept,
                         min_load=min(xs), max_load=max(xs), r2=max(0.0, 1-residual/total) if total else 0.0)
    digest = json.dumps({k: v for k, v in model.items() if k not in ('id', 'created')}, sort_keys=True)
    model['version'] = 'lineal-v1-' + hashlib.sha256(digest.encode()).hexdigest()[:12]
    return model


MIN_R2 = 0.5  # Decisión de diseño del prototipo: por debajo, la recta no se usa para proponer aumentos.


def predictive(model):
    """La recta explica al menos la mitad de la variación observada. Los modelos guardados antes de medirlo se respetan."""
    return bool(model.get('calibrated')) and model.get('r2', 1.0) >= MIN_R2


def predict(model, load):
    """Velocidad media esperada a una carga, o None si el modelo no está calibrado o la carga queda fuera de lo observado."""
    if not model['calibrated'] or not model['min_load'] <= load <= model['max_load']:
        return None
    velocity = model['intercept'] + model['slope'] * load
    return velocity if velocity > 0 else None


def fatigue(record, previous=None, synthetic=False):
    """Frases legibles sobre la fatiga de una serie: pérdida de velocidad, RPE y cambio frente a la serie anterior a igual carga."""
    reasons = []
    if record.get('velocities') and record.get('quality') == 'valid':
        reasons.append(f"Pérdida de velocidad: {loss(record['velocities']):.1f} %".replace('.', ','))
    if record.get('rpe') is not None:
        reasons.append(f"RPE declarado: {record['rpe']:g}".replace('.', ','))
    if previous and valid(record, synthetic) and valid(previous, synthetic) and record['load'] == previous['load']:
        change = 100 * (mean(record['velocities']) / mean(previous['velocities']) - 1)
        reasons.append(f"Evolución a la misma carga: {change:+.1f} %".replace('.', ','))
    return reasons


def recommend(record, model, rules, synthetic=False):
    """Propuesta para la siguiente serie a partir de reglas visibles; nunca decide por la persona.

    Con dolor, incidencia o datos insuficientes pide revisión humana y no propone carga. En otro caso propone
    mantener, reducir (pérdida de velocidad o esfuerzo alto) o aumentar (modelo calibrado y esfuerzo bajo), y
    guarda junto a la propuesta el modelo y las reglas usados para poder auditarla después.
    """
    result = dict(id=identifier(), created=now(), model=copy.deepcopy(model), rules=copy.deepcopy(rules),
                  action='Revisión humana', load=None, rest=None, reasons=[],
                  limitations=['Reglas experimentales; recuperación sin calibrar; decisión del atleta o entrenador.'])
    if record.get('pain') or record.get('incident'):
        result['reasons'] = ['Dolor o incidencia técnica: revisar antes de decidir. No aumentar la carga.']
        return result
    if not valid(record, synthetic):
        result['reasons'] = ['Datos insuficientes o inválidos: no se emite un ajuste automático.']
        return result
    vl = loss(record['velocities'])
    result.update(action='Mantener', load=record['load'], rest=180,
                  reasons=fatigue(record))
    step = min(rules['step'], rules['max_change'], 5)
    if vl >= rules['loss'] or (record.get('rpe') or 0) >= 9 or record.get('rir') == 0:
        result.update(action='Reducir', load=max(0, record['load']-step), rest=240)
        result['reasons'].append('Se supera el umbral de pérdida o esfuerzo alto declarado.')
    elif model['calibrated'] and not predictive(model):
        result['reasons'].append(f"Hay datos para trazar una recta, pero explica solo el {model['r2']*100:.0f} % de la variación de velocidad "
                                 'entre series: la dispersión es demasiado grande para proponer un aumento con ella.')
    elif model['calibrated'] and vl < 10 and record.get('rpe') is not None and record['rpe'] <= 7 and predict(model, record['load']+step) is not None:
        result.update(action='Aumentar', load=record['load']+step)
        result['reasons'].append('Modelo calibrado, esfuerzo bajo y pérdida inferior al 10 %.')
    else:
        result['reasons'].append('No hay evidencia suficiente para aumentar.')
    return result


def decide(data, record, recommendation, action, load, rest, note):
    """Registra la decisión humana tras una serie, con la predicción hecha en ese momento. Solo una por serie."""
    if any(d['after_set'] == record['id'] for d in data['decisions']):
        raise ValueError('Esta serie ya tiene una decisión registrada.')
    session = next((s for s in data['sessions'] if s['id'] == record['session_id']), None)
    d = dict(id=identifier(), created=now(), after_set=record['id'], recommendation=copy.deepcopy(recommendation),
             action=action, load=load, rest=rest, note=note,
             predicted=predict(recommendation['model'], load), outcome_id=None, observed=None,
             actual_load=None, actual_rest=None)
    # Una decisión apuntada días después de la sesión es una reconstrucción: se conserva, pero no es una predicción previa.
    # (La demostración usa fechas inventadas y queda fuera de esta regla.)
    d['retrospective'] = bool(data['mode'] == 'real' and session and session['date'][:10] < datetime.now().date().isoformat())
    data['decisions'].append(d)
    return d


def add_set(data, record):
    """Añade una serie y, si es realizada, la enlaza como resultado de la decisión pendiente de la serie anterior."""
    # Enlazar solo la siguiente serie realizada de la misma sesión, antes de reajustar.
    if record['status'] == 'done':
        previous = [r for r in data['sets'] if r['session_id'] == record['session_id'] and r['status'] == 'done']
        if previous:
            for d in data['decisions']:
                if d['after_set'] == previous[-1]['id'] and d['outcome_id'] is None:
                    d.update(outcome_id=record['id'], actual_load=record['load'], actual_rest=record['rest'],
                             observed=mean(record['velocities']) if valid(record, data['mode'] == 'demo') else None)
    data['sets'].append(record)


def validation(data):
    """Error absoluto medio de las predicciones previas frente a lo observado.

    Solo cuentan decisiones cuya serie siguiente aplicó la carga y el descanso decididos y no formaba parte del
    ajuste del modelo que predijo: así la comparación es prospectiva y no se evalúa con sus propios datos.
    Las decisiones reconstruidas después del día de la sesión (retrospective) tampoco cuentan.
    """
    errors = []
    for d in data['decisions']:
        model = d['recommendation']['model']
        if (d['predicted'] is not None and d['observed'] is not None and not d.get('retrospective') and
                d['outcome_id'] not in model['training_ids'] and
                d['actual_load'] == d['load'] and d['actual_rest'] == d['rest']):
            errors.append(abs(d['predicted']-d['observed']))
    return {'n': len(errors), 'mae': mean(errors) if errors else None, 'synthetic': data['mode'] == 'demo'}


def validate_reference(reference):
    """Procedencia opcional para compatibilidad con anotaciones históricas."""
    if reference is None:
        return
    if (not isinstance(reference, dict) or reference.get('method') not in ('measured', 'manufacturer')
            or not isinstance(reference.get('description'), str) or not reference['description'].strip()):
        raise ValueError('Referencia sin verificar: mida la longitud o identifique una ficha del modelo exacto. Una escala supuesta no es una medición.')
    if reference.get('original_timing') is not True:
        raise ValueError('Confirme que el vídeo conserva el tiempo original, sin cámara lenta ni aceleración.')


def analyse(points, intervals, calibration, temporal_valid, concentric_first=False):
    """Velocidad media concéntrica por repetición.

    Cada intervalo tiene inicio, punto de giro (clave histórica «bottom») y final. En sentadilla y press banca
    la barra baja hasta el giro y la subida se mide del giro al final. Con concentric_first (peso muerto) la
    barra sube del inicio al giro, que es el bloqueo, y la bajada posterior no interviene en la velocidad.
    """
    if not temporal_valid or not calibration or not finite(calibration.get('meters')) or calibration['meters'] <= 0:
        raise ValueError('Sin calibración espacial y temporal válida: no hay resultados en m/s.')
    pixels = abs(calibration['y2']-calibration['y1'])
    if not finite(pixels) or pixels < 10:
        raise ValueError('Referencia espacial demasiado corta o inválida.')
    points = sorted(points, key=lambda p: p['time'])
    if len(points) < 2 or any(not finite(p[k]) for p in points for k in ('time', 'y')) or any(p['time'] < 0 for p in points):
        raise ValueError('Puntos insuficientes o inválidos.')
    if any(b['time'] <= a['time'] for a, b in zip(points, points[1:])):
        raise ValueError('Marcas temporales duplicadas o no crecientes.')
    indexed = {p['frame']: p for p in points}
    velocities, rows, previous_end = [], [], -1
    for interval in intervals:
        start, bottom, end = (indexed.get(interval[k]) for k in ('start', 'bottom', 'end'))
        if any(p is None for p in (start, bottom, end)):
            raise ValueError('Marque inicio, fondo y final de cada repetición.')
        if not previous_end <= start['time'] < bottom['time'] < end['time']:
            raise ValueError('Intervalos solapados o fases fuera de orden.')
        previous_end = end['time']
        segment = [p for p in points if start['time'] <= p['time'] <= end['time']]
        if any(not p.get('valid', True) for p in segment):
            rows.append({'repetition': len(rows)+1, 'valid': False, 'reason': 'Oclusión o seguimiento deficiente'})
            continue
        if concentric_first:
            if bottom['y'] >= start['y'] or end['y'] < bottom['y']:
                raise ValueError('La subida debe disminuir Y hasta el bloqueo y la barra no puede terminar por encima de él.')
            velocity = (start['y']-bottom['y']) * calibration['meters']/pixels / (bottom['time']-start['time'])
        else:
            if bottom['y'] <= start['y'] or bottom['y'] <= end['y']:
                raise ValueError('La bajada debe aumentar Y y la subida disminuir Y.')
            velocity = (bottom['y']-end['y']) * calibration['meters']/pixels / (end['time']-bottom['time'])
        velocities.append(velocity)
        rows.append({'repetition': len(rows)+1, 'valid': True, 'velocity': velocity})
    if not velocities:
        raise ValueError('No hay repeticiones válidas.')
    fastest = max(velocities)
    for row in rows:
        if row['valid']:
            row['loss'] = 100*(1-row['velocity']/fastest)
    return {'velocities': velocities, 'rows': rows, 'loss': loss(velocities)}


def demo():
    """Historial sintético de demostración: tres sesiones (press banca, peso muerto y sentadilla) con seis series cada una."""
    data = empty('demo')
    data['athlete']['name'] = 'Atleta de demostración'
    # La sentadilla queda la última: es la sesión que abre la interfaz y la que recorre la demostración.
    for exercise, variant, loads, top, slope in (('Press banca', 'Agarre de competición', (40, 50, 60), .95, .009),
                                                  ('Peso muerto', 'Convencional', (80, 100, 120), 1.1, .005),
                                                  (DEFAULT_EXERCISE, VARIANTS[0], (60, 70, 80), 1, .006)):
        session = dict(id=identifier(), date='2026-10-02', exercise=exercise, variant=variant, context='Demostración', notes='Datos sintéticos')
        data['sessions'].append(session)
        for load in loads*2:
            data['sets'].append(dict(id=identifier(), created=now(), session_id=session['id'], status='done',
                                    load=load, rest=180, reps=3, rpe=7, rir=3, pain=False, incident='',
                                    source='synthetic', quality='valid',
                                    velocities=[top-load*slope, top-.02-load*slope, top-.04-load*slope]))
    return data
