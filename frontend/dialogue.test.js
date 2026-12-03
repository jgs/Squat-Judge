import {describe, expect, it} from 'vitest';
import {digits, normalize, respond} from './dialogue.js';

const session = {id: 's', variant: 'Barra alta'};
const talk = (lines, context = {session}) => lines.reduce((acc, line) => {
  const result = respond(acc.state, line, context);
  return {state: result.state, replies: [...acc.replies, result.reply], command: result.command};
}, {state: {}, replies: []});

describe('Diálogo local por huecos', () => {
  it('convierte números hablados en cifras', () => {
    expect(digits(normalize('Ciento veinte kilos y cinco repeticiones'))).toBe('120 kilos y 5 repeticiones');
    expect(digits(normalize('treinta y cinco kilos'))).toBe('35 kilos');
    expect(digits(normalize('descanso de dos y medio minutos'))).toBe('descanso de 2,5 minutos');
    expect(digits(normalize('¿Qué me recomiendas?'))).toBe('que me recomiendas');
  });
  it('pregunta lo que falta, confirma y solo entonces devuelve la acción', () => {
    const asked = talk(['Prepara una serie']);
    expect(asked.replies[0]).toBe('¿Con cuántos kilos?');
    expect(asked.command).toBeUndefined();
    const done = talk(['Prepara una serie', 'cien', '5', 'sí']);
    expect(done.replies[1]).toBe('100 kg. ¿Cuántas repeticiones?');
    expect(done.replies[2]).toBe('Preparo 100 kg × 5 repeticiones. ¿Lo aplico?');
    expect(done.command).toEqual({patch: {load: '100', reps: '5'}, section: 'Sesión actual', label: 'Preparar serie conversada'});
    expect(done.state).toEqual({});
  });
  it('acepta todo en una frase, correcciones y cancelaciones', () => {
    const corrected = talk(['Quiero hacer una serie de 72,5 kilos por 3 con descanso de 4 minutos', 'no, 4 repeticiones', 'vale']);
    expect(corrected.replies[0]).toBe('Preparo 72,5 kg × 3 repeticiones con 240 segundos de descanso. ¿Lo aplico?');
    expect(corrected.replies[1]).toContain('× 4 repeticiones');
    expect(corrected.command.patch).toEqual({load: '72,5', reps: '4', rest: '240'});
    const cancelled = talk(['Prepara una serie de 100 kilos y 5 repeticiones', 'no']);
    expect(cancelled.replies[1]).toBe('Cancelado. No he cambiado nada.');
    expect(cancelled.command).toBeUndefined();
  });
  it('rechaza valores imposibles y vuelve a preguntar ese dato', () => {
    const result = talk(['Prepara una serie de 5000 kilos y 5 repeticiones', '120']);
    expect(result.replies[0]).toContain('entre 0 y 1000');
    expect(result.replies[1]).toBe('Preparo 120 kg × 5 repeticiones. ¿Lo aplico?');
    expect(talk(['Prepara una serie', 'patata']).replies[1]).toContain('Necesito la carga');
  });
  it('no prepara series sin sesión y cambia solo el descanso si es lo único que se pide', () => {
    expect(talk(['Prepara una serie de 100 kilos y 5 repeticiones'], {}).replies[0]).toContain('crea o selecciona una sesión');
    const rest = talk(['Pon el descanso en 3 minutos', 'sí']);
    expect(rest.replies[0]).toBe('Pongo el descanso en 180 segundos. ¿Lo aplico?');
    expect(rest.command.patch).toEqual({rest: '180'});
  });
  it('responde con datos del historial y ofrece preparar la recomendación', () => {
    const context = {session, last: {load: 60, reps: 3, rest: 180, velocities: [.6, .5]},
      recommendation: {action: 'Mantener la carga', load: 60, rest: 180, reasons: ['La pérdida está por debajo del umbral.']},
      model: {calibrated: false}, wizard: {checks: [['Perfil', true, ''], ['Seis series', false, 'Faltan 5 series válidas']]}};
    expect(talk(['¿Cuál fue mi última serie?'], context).replies[0]).toBe('Tu última serie fue de 60 kg × 3, con 180 segundos de descanso y una velocidad media de 0,55 m/s.');
    expect(talk(['¿Cómo va el modelo?'], context).replies[0]).toBe('El modelo todavía no está calibrado. Falta: Faltan 5 series válidas.');
    const recommended = talk(['¿Qué me recomiendas?', 'sí'], context);
    expect(recommended.replies[0]).toMatch(/^Sobre tu última serie realizada \(60 kg × 3, velocidad media 0,55 m\/s\): Mantener la carga/);
    expect(talk(['¿Qué me recomiendas?'], {session, last: {load: 60, reps: 3, rest: 180}, recommendation: {action: 'Decidir sin propuesta de carga', load: null, reasons: ['Faltan velocidades válidas']}}).replies[0])
      .toBe('Sobre tu última serie realizada (60 kg × 3, sin medición de velocidad): Decidir sin propuesta de carga. Motivo: Faltan velocidades válidas. No propongo una carga concreta; la decisión es tuya.');
    expect(recommended.replies[0]).toContain('Mantener la carga: 60 kg con 180 segundos de descanso. Motivo: La pérdida está por debajo del umbral.');
    expect(recommended.command.patch).toEqual({load: '60', reps: '3', rest: '180'});
    expect(talk(['¿Qué me recomiendas?'], {session}).replies[0]).toContain('registra primero una serie');
  });
  it('mantiene los comandos directos y explica lo que no entiende', () => {
    expect(talk(['Abre el análisis']).command).toMatchObject({section: 'Análisis de series'});
    expect(talk(['Ve al fotograma 30']).command).toMatchObject({review: {frame: 30}});
    expect(talk(['cuéntame un chiste']).replies[0]).toContain('No te he entendido');
    expect(talk(['ayuda']).replies[0]).toContain('Solo preparo el borrador');
  });
});
