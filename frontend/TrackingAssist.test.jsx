import {afterEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import TrackingAssist from './TrackingAssist.jsx';
import TempoReview from './TempoReview.jsx';

afterEach(() => {cleanup(); vi.unstubAllGlobals();});
const video = {token: 'v', width: 100, height: 100, times: [0, .1, .4, 1, 1.9]};
const points = [{frame: 0, x: 30, y: 10, valid: true}, {frame: 2, x: 32, y: 50, valid: false}];
const response = {points: [{frame: 0, x: 50, y: 40, valid: false}, {frame: 1, x: 51, y: 42, valid: false}, {frame: 2, x: 52, y: 44, valid: false}], elapsed_ms: 34, reason: 'Tramo completado.', stopped_frame: null};

describe('Seguimiento revisable y ritmo multimodal', () => {
  it('requiere revisión y conserva correcciones y oclusiones existentes al incorporar', async () => {
    const fetch = vi.fn(async () => ({ok: true, json: async () => response})); vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(), merge = vi.fn(), inspect = vi.fn();
    render(<TrackingAssist api="/api/real" video={video} frame={0} cursor={{x: 50, y: 40}} ready points={points} merge={merge} inspect={inspect}/>);
    await user.type(screen.getByLabelText('Seguir hasta el fotograma'), '2');
    await user.click(screen.getByRole('button', {name: 'Proponer seguimiento visual'}));
    await screen.findByRole('button', {name: 'Incorporar puntos revisados'});
    expect(merge).not.toHaveBeenCalled();
    const state = screen.getByRole('group', {name: 'Estado del seguimiento'});
    expect(state.querySelector('[aria-current=step]').textContent).toContain('Propuesta');
    expect(state.textContent).toContain('No forman parte de la medición');
    expect(screen.getByRole('button', {name: 'Incorporar puntos revisados'}).disabled).toBe(true);
    await user.selectOptions(screen.getByLabelText('Revisar punto propuesto'), '1');
    expect(inspect).toHaveBeenCalledWith(response.points[1]);
    await user.click(screen.getByRole('checkbox'));
    expect(state.querySelector('[aria-current=step]').textContent).toContain('Revisada');
    await user.click(screen.getByRole('button', {name: 'Incorporar puntos revisados'}));
    expect(merge).toHaveBeenCalledWith([points[0], {frame: 1, x: 51, y: 42, valid: true}, points[1]]);
    expect(JSON.parse(fetch.mock.calls[0][1].body)).toEqual({start: 0, end: 2, x: 50, y: 40});
  });
  it('permite recuperarse de un fallo y descartar sin modificar puntos', async () => {
    const fetch = vi.fn().mockResolvedValueOnce({ok: false, json: async () => ({detail: 'Zona sin textura suficiente.'})})
      .mockResolvedValue({ok: true, json: async () => response}); vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(), merge = vi.fn();
    render(<TrackingAssist api="/api/real" video={video} frame={0} cursor={{x: 50, y: 40}} ready points={points} merge={merge} inspect={() => {}}/>);
    await user.type(screen.getByLabelText('Seguir hasta el fotograma'), '2');
    await user.click(screen.getByRole('button', {name: 'Proponer seguimiento visual'}));
    expect(await screen.findByRole('alert')).toHaveProperty('textContent', 'Zona sin textura suficiente.');
    // Sesión U01: tras el fallo se enseña qué detalle conviene marcar, no solo que se reintente.
    expect(screen.getByRole('group', {name: 'Ejemplos de detalle difícil y fácil de seguir'}).textContent).toContain('Borde liso del disco');
    expect(screen.getByText('Prueba con otro detalle, no con el mismo sitio.')).toBeTruthy();
    await user.click(screen.getByRole('button', {name: 'Proponer seguimiento visual'}));
    await user.click(await screen.findByRole('button', {name: 'Descartar propuestas'}));
    expect(merge).not.toHaveBeenCalled();
  });
  it('cancela la petición al salir y bloquea el seguimiento sin imagen lista', async () => {
    const fetch = vi.fn(() => new Promise(() => {})); vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(), props = {api: '/api/real', video, frame: 0, cursor: {x: 50, y: 40}, points, merge: vi.fn(), inspect: vi.fn()};
    const view = render(<TrackingAssist {...props} ready={false}/>);
    expect(screen.getByRole('button', {name: 'Proponer seguimiento visual'}).disabled).toBe(true);
    view.rerender(<TrackingAssist {...props} ready/>);
    await user.type(screen.getByLabelText('Seguir hasta el fotograma'), '2');
    await user.click(screen.getByRole('button', {name: 'Proponer seguimiento visual'}));
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1)); view.unmount();
    expect(fetch.mock.calls[0][1].signal.aborted).toBe(true);
  });
  it('bloquea tiempos no confirmados y comunica discrepancias sin cambiar datos', async () => {
    const user = userEvent.setup();
    const reviewed = [{frame: 0, y: 10, valid: true}, {frame: 2, y: 50, valid: true}, {frame: 4, y: 10, valid: true}];
    const props = {points: reviewed, intervals: [{start: 0, bottom: 2, end: 4}], video};
    const view = render(<TempoReview {...props} originalTiming={false}/>);
    expect(screen.queryByRole('status')).toBe(null);
    expect(screen.queryByRole('table')).toBe(null);
    view.rerender(<TempoReview {...props} originalTiming/>);
    // Sesión U02: se dice de qué fotograma a cuál va la subida, para no sumarle la bajada.
    expect(screen.getByRole('list', {name: 'Tramo de subida que se mide en cada repetición'}).textContent).toContain('la subida se mide del fotograma 2 (0,40 s) al 4 (1,90 s). La bajada anterior no entra en ese tiempo.');
    await user.selectOptions(screen.getByLabelText('Cómo has sentido la subida respecto al objetivo'), 'rápida');
    expect(screen.getByRole('status').textContent).toContain('pero tu percepción es rápida');
    await user.click(screen.getByRole('button', {name: 'Escuchar revisión del ritmo'}));
    expect(screen.getByRole('alert').textContent).toContain('No hay voz local');
    expect(reviewed).toEqual(props.points);
  });
});
