import {afterEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {useState} from 'react';
import App, {VideoAnalysis} from './App.jsx';

afterEach(cleanup);

function fixture() {
  return {data: {mode: 'real', athlete: {name: 'Prueba', weight: 75}, sessions: [{id: 's', date: '2026-10-02', variant: 'Barra alta', context: 'Habitual', notes: ''}], sets: [], decisions: [], comparisons: [], rules: {loss: 20, step: 2.5}},
    revision: 'revision', variants: ['Barra alta'], model: null, wizard: {checks: [['Perfil', true, ''], ['Seis series', false, 'Datos insuficientes']], count: 0, loads: 0, ready: false},
    scenarios: [], validation: {n: 0, mae: null}, measurement_groups: [], fatigue: []};
}

describe('Navegación React y borradores', () => {
  it('conserva carga, descanso e incidencias al ir al análisis y volver', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => fixture()})));
    const user = userEvent.setup();
    render(<App/>);
    await screen.findByText('Perfil individual');
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s'));
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    const load = screen.getByLabelText('Carga aplicada (kg)');
    await user.clear(load); await user.type(load, '72,5');
    const rest = screen.getByLabelText('Descanso realmente aplicado antes de esta serie (segundos)');
    await user.clear(rest); await user.type(rest, '240');
    await user.click(screen.getByLabelText('Dolor declarado'));
    await user.type(screen.getByLabelText('Incidencia técnica relevante (vacío si no existe)'), 'Revisar');
    await user.click(screen.getByRole('button', {name: 'Analizar el vídeo de esta serie'}));
    await user.click(screen.getByRole('button', {name: 'Volver al registro de la serie'}));
    expect(screen.getByLabelText('Carga aplicada (kg)').value).toBe('72,5');
    expect(screen.getByLabelText('Descanso realmente aplicado antes de esta serie (segundos)').value).toBe('240');
    expect(screen.getByLabelText('Dolor declarado').checked).toBe(true);
    expect(screen.getByLabelText('Incidencia técnica relevante (vacío si no existe)').value).toBe('Revisar');
    await user.click(screen.getByRole('button', {name: /Historial y validación/}));
    expect(screen.getByText('Observaciones de predicción válidas')).toBeTruthy();
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    expect(screen.getByLabelText('Carga aplicada (kg)').value).toBe('72,5');
  });
  it('muestra errores del servidor y conserva el borrador tras un guardado fallido', async () => {
    vi.stubGlobal('fetch', vi.fn(async (_url, options) => options.method === 'POST' ? {ok: false, json: async () => ({detail: 'El historial ha cambiado.'})} : {ok: true, json: async () => fixture()}));
    const user = userEvent.setup();
    render(<App/>);
    await screen.findByText('Perfil individual');
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s'));
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    const load = screen.getByLabelText('Carga aplicada (kg)');
    await user.clear(load); await user.type(load, '80');
    await user.click(screen.getByRole('button', {name: 'Guardar serie'}));
    expect(await screen.findByRole('alert')).toHaveProperty('textContent', expect.stringContaining('El historial ha cambiado.'));
    expect(screen.getByLabelText('Carga aplicada (kg)').value).toBe('80');
  });
});

describe('Revisión de vídeo sin recargas', () => {
  function Preview({confirm}) {
    const [error, setError] = useState('');
    const [workspace, setWorkspace] = useState({video: {token: 'video', name: 'Sintético', width: 640, height: 360, times: [0, .1, .2, .3, .4]}, frame: 0,
      cursor: {x: 320, y: 180}, target: 'bar', visible: true, points: [{frame: 0, x: 20, y: 10, valid: true}, {frame: 2, x: 20, y: 50, valid: true}, {frame: 4, x: 20, y: 10, valid: true}],
      intervals: [{start: 0, bottom: 2, end: 4}], calibration: {y1: '0', y2: '50', meters: '0,5'}, spatial: true,
      reference: {method: 'measured', description: 'Regla medida', original_timing: true},
      analysis: {analysis_id: 'valid', result: {velocities: [2], rows: [{repetition: 1, valid: true, velocity: 2, loss: 0}], loss: 0}}, reviewed: false, dirty: false});
    return <>{error && <div role="alert">{error}</div>}<VideoAnalysis api="/api/real" workspace={workspace} patch={value => setWorkspace(old => ({...old, ...value}))} confirm={confirm}
      run={async action => {try {setError(''); await action();} catch (e) {setError(e.message);}}} upload={() => {}} release={() => {}} back={() => {}}/></>;
  }
  it('actualiza la cruz y ajusta por teclado sin peticiones al servidor', async () => {
    const fetch = vi.fn(); vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(); render(<Preview confirm={() => {}}/>);
    fireEvent.load(screen.getByRole('img', {name: /Fotograma 0/}));
    const picker = screen.getByRole('group', {name: /Fotograma interactivo/});
    picker.getBoundingClientRect = () => ({left: 10, top: 20, width: 320, height: 180});
    await user.pointer({keys: '[MouseLeft]', target: picker, coords: {clientX: 106, clientY: 119}});
    expect(screen.getByLabelText('Centro de la barra X (píxeles)').value).toBe('192');
    expect(screen.getByLabelText('Centro de la barra Y (píxeles)').value).toBe('198');
    picker.focus(); await user.keyboard('{Shift>}{ArrowRight}{/Shift}');
    expect(screen.getByLabelText('Centro de la barra X (píxeles)').value).toBe('202');
    expect(fetch).not.toHaveBeenCalled();
  });
  it('requiere revisión humana y la invalida al corregir la calibración', async () => {
    const confirm = vi.fn(), user = userEvent.setup(); render(<Preview confirm={confirm}/>);
    fireEvent.load(screen.getByRole('img', {name: /Fotograma 0/}));
    expect(screen.getByRole('button', {name: 'Confirmar revisión y registrar serie'}).disabled).toBe(true);
    await user.click(screen.getByLabelText('He revisado trayectoria, fases y todas las repeticiones'));
    await user.click(screen.getByRole('button', {name: 'Confirmar revisión y registrar serie'}));
    expect(confirm).toHaveBeenCalledTimes(1);
    await user.clear(screen.getByLabelText('Longitud conocida (metros)'));
    await user.type(screen.getByLabelText('Longitud conocida (metros)'), '0,4');
    expect(screen.queryByRole('button', {name: 'Confirmar revisión y registrar serie'})).toBeNull();
    expect(screen.queryByText('2,000')).toBeNull();
  });
  it('impide guardar una marca mientras carga el fotograma y si la imagen falla', async () => {
    const user = userEvent.setup(); render(<Preview confirm={() => {}}/>);
    const button = screen.getByRole('button', {name: 'Guardar o corregir punto'});
    expect(button.disabled).toBe(true);
    fireEvent.load(screen.getByRole('img', {name: /Fotograma 0/}));
    expect(button.disabled).toBe(false);
    await user.click(screen.getByRole('button', {name: 'Fotograma siguiente'}));
    expect(button.disabled).toBe(true);
    fireEvent.error(screen.getByRole('img', {name: /Fotograma 1/}));
    expect(button.disabled).toBe(true);
    expect(screen.getByText(/No se pudo cargar este fotograma/)).toBeTruthy();
  });
  it('bloquea escalas supuestas y guarda la ficha declarada solo tras confirmar el tiempo', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => ({analysis_id: 'revised', result: {velocities: [2], rows: [{repetition: 1, valid: true, velocity: 2, loss: 0}], loss: 0}})})));
    const user = userEvent.setup(); render(<Preview confirm={() => {}}/>);
    await user.selectOptions(screen.getByLabelText('Procedencia de la longitud de referencia'), 'assumed');
    expect(screen.queryByRole('button', {name: 'Confirmar revisión y registrar serie'})).toBeNull();
    await user.click(screen.getByRole('button', {name: 'Calcular y revisar resultados'}));
    expect(screen.getByRole('alert').textContent).toContain('Una escala supuesta');
    expect(fetch).not.toHaveBeenCalled();
    await user.selectOptions(screen.getByLabelText('Procedencia de la longitud de referencia'), 'manufacturer');
    await user.type(screen.getByLabelText('Detalle de la referencia'), 'Marca · modelo · 25 kg · ficha');
    await user.click(screen.getByLabelText('El archivo conserva el tiempo original, sin cámara lenta ni aceleración'));
    await user.click(screen.getByRole('button', {name: 'Calcular y revisar resultados'}));
    expect(screen.getByRole('alert').textContent).toContain('Confirme que el vídeo');
    expect(fetch).not.toHaveBeenCalled();
    await user.click(screen.getByLabelText('El archivo conserva el tiempo original, sin cámara lenta ni aceleración'));
    await user.click(screen.getByLabelText('He confirmado la longitud; cámara fija y referencia en el mismo plano que la barra'));
    await user.click(screen.getByRole('button', {name: 'Calcular y revisar resultados'}));
    const payload = JSON.parse(fetch.mock.calls[0][1].body);
    expect(payload.reference).toEqual({method: 'manufacturer', description: 'Marca · modelo · 25 kg · ficha', original_timing: true});
    expect(payload.spatial_confirmed).toBe(true);
  });
});
