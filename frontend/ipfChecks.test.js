import {describe, expect, it} from 'vitest';
import {barRuleChecks} from './ipfChecks.js';

const times = Array.from({length: 60}, (_, i) => i/10);
const path = ys => ys.map((y, frame) => ({frame, y, valid: true}));
const find = (rows, id) => rows[0].checks.find(c => c.id === id);
// Banca: baja de 100 a 300, pausa, sube a 100 y se queda arriba.
const bench = pause => path([...Array.from({length: 11}, (_, i) => 100+20*i), ...Array(pause).fill(300), ...Array.from({length: 10}, (_, i) => 280-20*i), ...Array(8).fill(100)]);

describe('Referencia IPF en la trayectoria de la barra', () => {
  it('en banca distingue pausa en el pecho de tocar y subir', () => {
    const paused = bench(6), interval = [{start: 0, bottom: 13, end: 26}];
    expect(find(barRuleChecks(paused, interval, times, 'Press banca'), 'pause').state).toBe('ok');
    expect(find(barRuleChecks(bench(0), [{start: 0, bottom: 10, end: 20}], times, 'Press banca'), 'pause').state).toBe('warn');
  });
  it('en banca comprueba la barra inmóvil al final y avisa si no hay puntos posteriores', () => {
    const interval = [{start: 0, bottom: 13, end: 26}];
    expect(find(barRuleChecks(bench(6), interval, times, 'Press banca'), 'lockout').state).toBe('ok');
    expect(find(barRuleChecks(bench(6).slice(0, 27), interval, times, 'Press banca'), 'lockout').state).toBe('unknown');
  });
  it('detecta una bajada de la barra durante la subida', () => {
    const dipped = bench(6).map(p => p.frame === 22 ? {...p, y: p.y+60} : p);
    expect(find(barRuleChecks(dipped, [{start: 0, bottom: 13, end: 26}], times, 'Press banca'), 'reversal').state).toBe('warn');
    expect(find(barRuleChecks(bench(6), [{start: 0, bottom: 13, end: 26}], times, 'Press banca'), 'reversal').state).toBe('ok');
  });
  it('en peso muerto mide el bloqueo mantenido y la bajada antes del bloqueo', () => {
    const lift = hold => path([...Array.from({length: 11}, (_, i) => 300-20*i), ...Array(hold).fill(100), ...Array.from({length: 10}, (_, i) => 120+20*i)]);
    const held = barRuleChecks(lift(6), [{start: 0, bottom: 13, end: 26}], times, 'Peso muerto');
    expect(find(held, 'lockout').state).toBe('ok');
    expect(find(held, 'reversal').state).toBe('ok');
    expect(held[0].checks.some(c => c.id === 'pause')).toBe(false);
    expect(find(barRuleChecks(lift(0), [{start: 0, bottom: 10, end: 20}], times, 'Peso muerto'), 'lockout').state).toBe('warn');
    const hitched = lift(6).map(p => p.frame === 6 ? {...p, y: p.y+50} : p);
    expect(find(barRuleChecks(hitched, [{start: 0, bottom: 13, end: 26}], times, 'Peso muerto'), 'reversal').state).toBe('warn');
  });
  it('en peso muerto cuenta el bloqueo aunque el intervalo termine justo después', () => {
    const held = path([...Array.from({length: 11}, (_, i) => 300-20*i), ...Array(20).fill(100)]);
    expect(find(barRuleChecks(held, [{start: 0, bottom: 10, end: 12}], times, 'Peso muerto'), 'lockout').state).toBe('ok');
  });
  it('no da por observada una pausa ni una subida limpia con puntos sueltos', () => {
    const sparse = [0, 3, 10, 13, 16, 20, 26].map(frame => ({frame, y: bench(6)[frame].y, valid: true}));
    const rows = barRuleChecks(sparse, [{start: 0, bottom: 13, end: 26}], times, 'Press banca');
    expect(find(rows, 'pause').state).toBe('unknown');
    expect(find(rows, 'reversal').state).toBe('unknown');
  });
  it('no señala una parada corta cuando lo que se acaba es el seguimiento', () => {
    const cut = bench(6).slice(0, 28);
    expect(find(barRuleChecks(cut, [{start: 0, bottom: 13, end: 26}], times, 'Press banca'), 'lockout').state).toBe('unknown');
    const lift = path([...Array.from({length: 11}, (_, i) => 300-20*i), 100, 100]);
    const rows = barRuleChecks(lift, [{start: 0, bottom: 10, end: 12}], times, 'Peso muerto');
    expect(find(rows, 'lockout').state).toBe('unknown');
    expect(find(rows, 'lockout').text).toMatch(/todavía quieta/);
    const moved = path([...Array.from({length: 11}, (_, i) => 300-20*i), 100, 160, 220]);
    expect(find(barRuleChecks(moved, [{start: 0, bottom: 10, end: 13}], times, 'Peso muerto'), 'lockout').state).toBe('warn');
  });
  it('se abstiene con oclusiones, extremos ausentes o fases invertidas', () => {
    const hidden = bench(6).map(p => p.frame === 5 ? {...p, valid: false} : p);
    expect(barRuleChecks(hidden, [{start: 0, bottom: 13, end: 26}], times, 'Press banca')[0].valid).toBe(false);
    expect(barRuleChecks(bench(6), [{start: 0, bottom: 13, end: 99}], times, 'Press banca')[0].valid).toBe(false);
    expect(barRuleChecks(bench(6), [{start: 0, bottom: 13, end: 26}], times, 'Peso muerto')[0].valid).toBe(false);
  });
});
