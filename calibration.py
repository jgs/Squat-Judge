"""Asistente de calibración y comparación de mediciones independientes."""
from datetime import datetime
from statistics import mean
import math

from twin import analyse, finite, fit, identifier, now, validate_reference


def calibration_status(data, session):
    model = fit(data, session) if session else None
    count = model['count'] if model else 0
    loads = len(model['references']) if model else 0
    checks = [
        ('Perfil individual', bool(data['athlete']['name'].strip()), 'Guarde un nombre o alias en Resumen.'),
        ('Sesión y protocolo comparable', session is not None, 'Cree una sesión y defina variante, técnica y equipamiento.'),
        ('Seis series medidas válidas', count >= 6, ('Falta 1 serie válida' if count == 5 else f'Faltan {max(0, 6-count)} series válidas') + ' del mismo grupo.'),
        ('Tres cargas distintas', loads >= 3, ('Falta 1 carga distinta' if loads == 2 else f'Faltan {max(0, 3-loads)} cargas distintas') + ' dentro de un protocolo comparable.'),
        ('Relación carga–velocidad descendente', bool(model and model['calibrated']),
         'Cuando haya datos suficientes, se comprobará que la pendiente sea negativa. Si no lo es, revise mediciones y comparabilidad.'),
    ]
    return dict(checks=checks, count=count, loads=loads, ready=bool(model and model['calibrated']),
                pending=[tip for _, complete, tip in checks if not complete])


def video_measurement(record, mode):
    """La calidad de medición es independiente de dolor o del ajuste predictivo."""
    if (record.get('status') != 'done' or record.get('quality') != 'valid' or
            record.get('source') != ('synthetic' if mode == 'demo' else 'video')):
        return False
    evidence = record.get('evidence')
    if not isinstance(evidence, dict):
        return False
    try:
        validate_reference(evidence.get('reference'))
        result = analyse(evidence['points'], evidence['intervals'], evidence['calibration'], bool(evidence.get('timing')),
                         evidence.get('movement') == 'concentric_first')
    except (ValueError, KeyError, TypeError):
        return False
    return (all(r['valid'] for r in result['rows']) and result['velocities'] == record.get('velocities')
            and len(result['velocities']) == record['reps'])


def check_comparisons(data):
    comparisons = data.get('comparisons', [])
    if not isinstance(comparisons, list):
        raise ValueError('Las comparaciones de medición deben ser una lista.')
    seen_ids, seen_sets = set(), set()
    sets = {r['id']: r for r in data['sets']}
    for c in comparisons:
        if not isinstance(c, dict) or not isinstance(c.get('id'), str) or c['id'] in seen_ids:
            raise ValueError('Comparación de medición sin identificador único.')
        seen_ids.add(c['id'])
        if c.get('set_id') not in sets or c['set_id'] in seen_sets:
            raise ValueError('Cada serie solo puede tener una referencia independiente activa.')
        seen_sets.add(c['set_id'])
        record = sets[c['set_id']]
        if not video_measurement(record, data['mode']) or c.get('mode') != data['mode']:
            raise ValueError('Comparación sin medición de vídeo válida del mismo modo.')
        values = c.get('reference_velocities')
        if not isinstance(values, list) or len(values) != record['reps'] or any(not finite(v) or v <= 0 for v in values):
            raise ValueError('La referencia necesita una velocidad positiva por cada repetición del vídeo.')
        if any(v > 5 for v in values):
            raise ValueError('Velocidad de referencia fuera de un rango plausible: se admiten hasta 5 m/s por repetición. Revise la coma decimal.')
        if not isinstance(c.get('device'), str) or not c['device'].strip() or not isinstance(c.get('protocol'), str) or not c['protocol'].strip():
            raise ValueError('Identifique el dispositivo y el protocolo independiente.')
        if c.get('paired') is not True or c.get('independent') is not True:
            raise ValueError('Confirme las mismas repeticiones y una referencia independiente del vídeo.')
        for key, label in (('created', 'Fecha de la comparación'), ('reference_date', 'Fecha de la referencia')):
            try:
                datetime.fromisoformat(c[key])
            except (TypeError, ValueError) as error:
                raise ValueError(f'{label} no válida: se espera el formato AAAA-MM-DD.') from error


def add_comparison(data, record, velocities, device, protocol, reference_date, paired, independent):
    if any(c['set_id'] == record['id'] for c in data.get('comparisons', [])):
        raise ValueError('Esta serie ya tiene una referencia. No se duplican observaciones de medición.')
    comparison = dict(id=identifier(), created=now(), set_id=record['id'], mode=data['mode'],
                      reference_velocities=velocities, device=device.strip(), protocol=protocol.strip(),
                      reference_date=reference_date, paired=paired, independent=independent)
    candidate = dict(data, comparisons=[*data.get('comparisons', []), comparison])
    check_comparisons(candidate)
    data['comparisons'] = candidate['comparisons']
    return comparison


def measurement_report(data, set_id=None, device=None, protocol=None):
    check_comparisons(data)
    sets = {r['id']: r for r in data['sets']}
    rows = []
    for c in data.get('comparisons', []):
        if set_id is not None and c['set_id'] != set_id:
            continue
        if (device is not None and c['device'] != device) or (protocol is not None and c['protocol'] != protocol):
            continue
        record = sets[c['set_id']]
        for i, (video, reference) in enumerate(zip(record['velocities'], c['reference_velocities'])):
            difference = video-reference
            rows.append(dict(set_id=record['id'], repetition=i+1, video=video, reference=reference,
                             difference=difference, absolute_error=abs(difference), device=c['device']))
    errors = [r['difference'] for r in rows]
    return dict(rows=rows, n=len(rows), sets=len({r['set_id'] for r in rows}),
                mae=mean(abs(e) for e in errors) if errors else None,
                bias=mean(errors) if errors else None,
                rmse=math.sqrt(mean(e*e for e in errors)) if errors else None,
                within_goal=sum(abs(e) <= .05+1e-12 for e in errors), synthetic=data['mode'] == 'demo')


def click_coordinates(payload, width, height):
    if not isinstance(payload, dict) or not all(finite(payload.get(k)) for k in ('x', 'y')):
        raise ValueError('Coordenadas del clic no válidas.')
    x, y = payload['x'], payload['y']
    if not 0 <= x < width or not 0 <= y < height:
        raise ValueError('El clic debe estar dentro del fotograma original.')
    return min(width-1, round(x)), min(height-1, round(y))
