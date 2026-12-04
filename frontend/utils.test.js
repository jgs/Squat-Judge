import {describe, expect, it} from 'vitest';
import {blankSeries, fitLabel, coordinates, dateLabel, exerciseOf, parseNumber, phaseLabels, resetAfterSet, scenarioRows, seriesPayload, sessionName, velocities} from './utils.js';

describe('Ejercicios', () => {
  it('trata las sesiones antiguas como sentadilla y cambia las fases en peso muerto', () => {
    expect(exerciseOf({variant: 'Barra alta'})).toBe('Sentadilla');
    expect(sessionName({exercise: 'Press banca', variant: 'Con pausa'})).toBe('Press banca · Con pausa');
    expect(phaseLabels('Sentadilla')).toMatchObject({concentricFirst: false, turn: 'Fondo', end: 'Final de subida'});
    expect(phaseLabels('Press banca').bottom).toBe('Pecho / inicio de subida');
    expect(phaseLabels('Peso muerto')).toMatchObject({concentricFirst: true, turn: 'Bloqueo', start: 'Inicio de subida'});
  });
});

describe('Formato y contratos de registro', () => {
  it('acepta coma decimal y rechaza entradas vacías o fuera de rango', () => {
    expect(parseNumber('72,5', 'Carga')).toBe(72.5);
    expect(velocities('0,60;0,56;0,52')).toEqual([.6, .56, .52]);
    expect(() => velocities('60')).toThrow('fuera de rango');
    for (const value of ['', 'NaN', 'Infinity', '-1', '2,5,1']) expect(() => parseNumber(value, 'Carga')).toThrow();
    expect(() => parseNumber('2,5', 'Repeticiones', {integer: true})).toThrow();
  });
  it('mantiene esfuerzo e incidencias al preparar una serie y separa valores opcionales', () => {
    const draft = {...blankSeries(), load: '72,5', rest: '240', rpe: '8,5', pain: true, incident: 'Revisar'};
    const payload = seriesPayload(draft, 'session', {});
    expect(payload).toMatchObject({load: 72.5, rest: 240, rpe: 8.5, rir: null, pain: true, incident: 'Revisar', source: 'manual'});
    expect(draft.pain).toBe(true);
  });
  it('no traslada mediciones ni incidencias a la siguiente serie', () => {
    const reset = resetAfterSet({...blankSeries(), source: 'device', velocities: '0,6', pain: true, incident: 'Revisar', rpe: '9', retain_video: true});
    expect(reset).toMatchObject({source: 'manual', velocities: '', pain: false, incident: '', rpe: '', retain_video: false});
  });
  it('no envía velocidades escritas antes si después se elige «Sin medición»', () => {
    const written = {...blankSeries(), source: 'device', device: 'Encoder', velocities: '0,62; 0,58'};
    expect(seriesPayload(written, 's', {}).velocities).toEqual([.62, .58]);
    expect(seriesPayload({...written, source: 'manual'}, 's', {}).velocities).toEqual([]);
  });
  it('impide guardar vídeo sin revisión vigente', () => {
    const draft = {...blankSeries(), source: 'video'};
    for (const workspace of [{}, {analysis: {analysis_id: 'a'}, dirty: true}, {analysis: {analysis_id: 'a'}, used: true}]) expect(() => seriesPayload(draft, 's', workspace)).toThrow();
    expect(seriesPayload(draft, 's', {video: {token: 'v'}, analysis: {analysis_id: 'a'}})).toMatchObject({analysis_id: 'a', video_token: 'v', velocities: []});
  });
});
describe('Calidad del ajuste', () => {
  it('distingue tener una recta de que la recta prediga bien', () => {
    expect(fitLabel({calibrated: false})).toBe('');
    expect(fitLabel({calibrated: true, r2: .93})).toBe('Recta disponible · explica el 93 % de la variación entre series');
    expect(fitLabel({calibrated: true, r2: .0003})).toContain('poco fiable · explica solo el 0 %');
    expect(fitLabel({calibrated: true})).toBe('Recta disponible · experimental');
  });
});
describe('Marcación y escenarios', () => {
  it('convierte el clic en coordenadas originales y respeta límites', () => {
    const rect = {left: 10, top: 20, width: 320, height: 180};
    expect(coordinates(170, 110, rect, 640, 360)).toEqual({x: 320, y: 180});
    expect(coordinates(1000, -5, rect, 640, 360)).toEqual({x: 639, y: 0});
  });
  it('no inventa predicción ni recuperación fuera de los datos', () => {
    const scenarios = [{velocity: null}, {velocity: .5}];
    expect(scenarioRows(scenarios, false, 5).every(r => r.simulated === null)).toBe(true);
    const rows = scenarioRows(scenarios, true, 5);
    expect(rows[0].simulated).toBeNull();
    expect(rows[3].simulated).toBe(.525);
    expect(rows[3].velocity).toBe(.5);
  });
});

describe('Entradas tolerantes', () => {
  it('ignora un punto y coma sobrante al final de las velocidades y sigue rechazando huecos intermedios', () => {
    expect(velocities('0,60;0,56; ')).toEqual([.6, .56]);
    expect(velocities(' 0,60 ; 0,56 ;')).toEqual([.6, .56]);
    expect(() => velocities('0,60;;0,56')).toThrow('número válido');
  });
  it('muestra tal cual una fecha que el navegador no sabe leer en lugar de fallar', () => {
    expect(dateLabel('2026-10-02')).toBe('02/10/2026');
    expect(dateLabel('20261002')).toBe('20261002');
    expect(dateLabel('2026-W40-5T10:00:00')).toBe('2026-W40-5T10:00:00');
  });
});
import {cameraProblem} from './utils.js';
describe('Mensajes propios', () => {
  it('explica que las velocidades se separan con punto y coma', () => {
    expect(() => velocities('0,90, 0,88, 0,85')).toThrow('punto y coma');
  });
  it('describe en castellano por qué no abre la cámara', () => {
    expect(cameraProblem({name: 'NotFoundError', message: 'Requested device not found'})).toContain('ninguna cámara');
    expect(cameraProblem(new Error('x'))).toBe('No se pudo abrir la cámara.');
  });
});
