import {describe, expect, it} from 'vitest';
import {phaseTimings, tempoFeedback} from './tempo.js';

const times = [0, .1, .4, 1, 1.9];
const points = [{frame: 0, y: 10, valid: true}, {frame: 2, y: 50, valid: true}, {frame: 4, y: 10, valid: true}];
const intervals = [{start: 0, bottom: 2, end: 4}];

describe('Fases y fusión de percepción con tiempos', () => {
  it('utiliza tiempos no uniformes sin deducir FPS', () => {
    expect(phaseTimings(points, intervals, times)[0]).toEqual({repetition: 1, valid: true, descent: .4, ascent: 1.5, total: 1.9});
  });
  it('en peso muerto mide la subida del inicio al bloqueo y la bajada después', () => {
    const lift = [{frame: 0, y: 50, valid: true}, {frame: 2, y: 10, valid: true}, {frame: 4, y: 50, valid: true}];
    expect(phaseTimings(lift, intervals, times, true)[0]).toEqual({repetition: 1, valid: true, descent: 1.5, ascent: .4, total: 1.9});
    expect(phaseTimings(lift, intervals, times)[0].valid).toBe(false);
    expect(phaseTimings(points, intervals, times, true)[0].valid).toBe(false);
  });
  it('bloquea oclusiones, extremos ausentes, fases invertidas y solapamientos', () => {
    expect(phaseTimings([...points, {frame: 3, y: 25, valid: false}], intervals, times)[0].valid).toBe(false);
    expect(phaseTimings(points.slice(1), intervals, times)[0].valid).toBe(false);
    expect(phaseTimings(points, [{start: 2, bottom: 0, end: 4}], times)[0].valid).toBe(false);
    expect(phaseTimings(points, [...intervals, ...intervals], times)[1].valid).toBe(false);
    expect(phaseTimings(points, [{start: 0, bottom: 2, end: 99}], times)[0].valid).toBe(false);
  });
  it('expone conflicto sin sustituir el dato objetivo o subjetivo', () => {
    const rows = phaseTimings(points, intervals, times);
    expect(tempoFeedback(rows, 1, 'rápida')).toMatchObject({mean: 1.5, category: 'lenta', conflict: true});
    expect(tempoFeedback(rows, 1, 'lenta').conflict).toBe(false);
    expect(tempoFeedback(rows, 1, 'sin indicar').conflict).toBe(false);
    expect(tempoFeedback(rows, 1.5, 'dentro del objetivo').category).toBe('dentro del objetivo');
    expect(tempoFeedback(rows, 0, 'rápida')).toBe(null);
    expect(tempoFeedback([{valid: false}], 1, 'rápida')).toBe(null);
  });
});
