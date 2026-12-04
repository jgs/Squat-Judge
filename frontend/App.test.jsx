import {afterEach, describe, expect, it, vi} from 'vitest';
import {cleanup, fireEvent, render, screen, waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {useState} from 'react';
import App, {VideoAnalysis} from './App.jsx';

afterEach(() => {cleanup(); localStorage.clear(); sessionStorage.clear(); vi.unstubAllGlobals();});

describe('Comandos conectados a la revisión visual', () => {
  it('recuerda solo preferencias de interfaz y ofrece un salto de teclado al contenido', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => fixture()})));
    const user = userEvent.setup(); const view = render(<App/>);
    await screen.findByText('Perfil individual');
    await user.click(screen.getByText('Lectura y guía de uso'));
    await user.click(screen.getByLabelText('Texto más grande'));
    await user.click(screen.getByLabelText('Contraste alto'));
    expect(JSON.parse(localStorage.getItem('gemelo-interface'))).toEqual({largeText: true, highContrast: true, guided: true});
    expect(view.container.querySelector('.app-shell').className).toContain('high-contrast');
    expect(screen.getByRole('link', {name: 'Saltar al contenido principal'}).getAttribute('href')).toBe('#main-content');
    view.unmount(); render(<App/>);
    await screen.findByText('Perfil individual');
    await user.click(screen.getByText('Lectura y guía de uso'));
    expect(screen.getByLabelText('Texto más grande').checked).toBe(true);
    expect(screen.getByLabelText('Contraste alto').checked).toBe(true);
  });
  it('prepara ritmo y fotograma en el vídeo actual y rechaza índices ajenos sin guardar', async () => {
    const fetch = vi.fn(async (url, options) => ({ok: true, json: async () => url.endsWith('/videos') && options.method === 'POST'
      ? {token: 'review-video', name: 'Prueba', width: 100, height: 100, times: [0, .5, 1]}
      : fixture()}));
    vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(); render(<App/>);
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s'));
    await user.click(screen.getByRole('button', {name: 'Análisis de series', exact: true}));
    await user.upload(screen.getByLabelText('Cargar vídeo lateral (máximo 100 MB)'), new File(['clip'], 'prueba.mp4', {type: 'video/mp4'}));
    await screen.findByText(/Prueba · 3 fotogramas/);
    await user.click(screen.getByText('Comandos por voz o texto'));
    async function command(value) {
      const field = screen.getByRole('textbox', {name: 'Instrucción'});
      await user.clear(field); await user.type(field, value);
      await user.click(screen.getByRole('button', {name: 'Aplicar comando revisado'}));
    }
    await command('Pon el objetivo de subida en 1,5 segundos');
    expect(screen.getByLabelText('Objetivo personal de subida (segundos)').value).toBe('1,5');
    await command('He sentido la subida rápida');
    expect(screen.getByLabelText('Cómo has sentido la subida respecto al objetivo').value).toBe('rápida');
    await command('Ve al fotograma 2');
    expect(screen.getByRole('slider').value).toBe('2');
    await command('Ve al fotograma 999');
    expect(screen.getByRole('alert').textContent).toContain('Ese fotograma no existe');
    expect(screen.getByRole('slider').value).toBe('2');
    expect(screen.getByRole('textbox', {name: 'Instrucción'}).value).toBe('Ve al fotograma 999');
    expect(fetch.mock.calls.some(([url]) => url.endsWith('/sets') || url.endsWith('/analysis'))).toBe(false);
    await user.click(screen.getByRole('button', {name: 'Resumen', exact: true}));
    await user.click(screen.getByRole('button', {name: 'Análisis de series', exact: true}));
    expect(screen.getByLabelText('Objetivo personal de subida (segundos)').value).toBe('1,5');
  });
});

function fixture() {
  return {data: {mode: 'real', athlete: {name: 'Prueba', weight: 75}, sessions: [{id: 's', date: '2026-10-02', variant: 'Barra alta', context: 'Habitual', notes: ''}], sets: [], decisions: [], comparisons: [], rules: {loss: 20, step: 2.5}},
    revision: 'revision', variants: ['Barra alta'], model: null, wizard: {checks: [['Perfil', true, ''], ['Seis series', false, 'Datos insuficientes']], count: 0, loads: 0, ready: false},
    scenarios: [], validation: {n: 0, mae: null}, measurement_groups: [], fatigue: []};
}

describe('Navegación React y borradores', () => {
  it('prepara por comandos una serie sin guardarla y conserva el borrador al navegar', async () => {
    const fetch = vi.fn(async () => ({ok: true, json: async () => fixture()}));
    vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(); render(<App/>);
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s'));
    await user.click(screen.getByText('Comandos por voz o texto'));
    await user.type(screen.getByRole('textbox', {name: 'Instrucción'}), 'Prepara una serie de 150 kilos y 3 repeticiones');
    await user.click(screen.getByRole('button', {name: 'Aplicar comando revisado'}));
    expect(screen.getByLabelText('Carga aplicada (kg)').value).toBe('150');
    expect(screen.getByLabelText('Repeticiones').value).toBe('3');
    await user.click(screen.getByRole('button', {name: 'Resumen', exact: true}));
    await user.click(screen.getByRole('button', {name: 'Sesión actual', exact: true}));
    expect(screen.getByLabelText('Carga aplicada (kg)').value).toBe('150');
    expect(fetch.mock.calls.some(([, options]) => options?.method === 'POST')).toBe(false);
  });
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
    expect(screen.getByText('Validez de la sentadilla: revisión humana necesaria.')).toBeTruthy();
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
  it('en el historial indica a qué sesión pertenece cada serie y numera dentro de cada sesión', async () => {
    const data = fixture();
    data.data.sessions.push({id: 't', date: '2026-10-05', variant: 'Barra alta', context: 'Habitual', notes: ''});
    const serie = (id, session_id, load) => ({id, session_id, load, reps: 3, rest: 180, status: 'done', velocities: [], source: 'manual', quality: 'valid'});
    data.data.sets = [serie('a', 's', 80), serie('b', 's', 85), serie('c', 't', 90)];
    vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => data})));
    const user = userEvent.setup(); render(<App/>);
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).not.toBe(''));
    await user.click(screen.getByRole('button', {name: /Historial y validación/}));
    expect(screen.getByText(/series de todas las sesiones guardadas/)).toBeTruthy();
    const rows = screen.getByRole('columnheader', {name: 'Sesión'}).closest('table').querySelectorAll('tbody tr');
    expect([...rows].map(row => row.children[1].textContent)).toEqual(['1', '2', '1']);
    expect(rows[2].children[0].textContent).toMatch(/2026|oct|10/);
    expect(rows[0].children[0].textContent).not.toBe(rows[2].children[0].textContent);
  });
  it('marca la serie como guardada y deja claro que el formulario es un borrador nuevo', async () => {
    vi.stubGlobal('fetch', vi.fn(async (_url, options) => ({ok: true, json: async () => options?.method === 'POST' ? {id: 'nueva', session_id: 's', load: 80, reps: 3, rest: 180, status: 'done', velocities: []} : fixture()})));
    const user = userEvent.setup();
    render(<App/>);
    await screen.findByText('Perfil individual');
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s'));
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    expect(screen.queryByRole('group', {name: 'Estado de la serie'})).toBeNull();
    const load = screen.getByLabelText('Carga aplicada (kg)');
    await user.clear(load); await user.type(load, '80');
    await user.click(screen.getByRole('button', {name: 'Guardar serie'}));
    const state = await screen.findByRole('group', {name: 'Estado de la serie'});
    expect(state.querySelector('[aria-current=step]').textContent).toContain('Guardada');
    expect(state.textContent).toContain('80,0 kg × 3 queda registrada, sin medición de velocidad');
    await user.type(screen.getByLabelText('Carga aplicada (kg)'), '5');
    expect(screen.queryByRole('group', {name: 'Estado de la serie'})).toBeNull();
  });
  it('devuelve el foco al botón pulsado cuando termina la operación', async () => {
    // El navegador retira el foco de un control que queda deshabilitado; aquí se reproduce durante la petición.
    vi.stubGlobal('fetch', vi.fn(async (_url, options) => {
      if (options?.method === 'PUT') document.activeElement.blur();
      return {ok: true, json: async () => options?.method === 'PUT' ? {saved: true} : fixture()};
    }));
    const user = userEvent.setup();
    render(<App/>);
    await screen.findByText('Perfil individual');
    const save = screen.getByRole('button', {name: 'Guardar perfil individual'});
    await user.click(save);
    await screen.findByText('Perfil guardado.');
    await waitFor(() => expect(document.activeElement).toBe(save));
  });
  it('permite recorrer con el teclado las tablas que no caben a lo ancho', async () => {
    const data = fixture();
    data.data.sets = [{id: 'a', session_id: 's', status: 'done', load: 60, reps: 3, rest: 180, velocities: [], source: 'manual', quality: 'valid', pain: false, incident: ''}];
    vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => data})));
    const user = userEvent.setup();
    render(<App/>);
    await screen.findByText('Perfil individual');
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s'));
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    const region = screen.getByRole('region', {name: /Tabla: Serie, Estado/});
    expect(region.getAttribute('tabindex')).toBe('0');
    region.focus();
    expect(document.activeElement).toBe(region);
  });
  it('avisa antes de cerrar la pestaña solo si hay marcas de vídeo sin guardar', async () => {
    const video = {token: 'v', name: 'serie.mp4', times: [0, .1, .2], width: 64, height: 64, hash: 'h'};
    vi.stubGlobal('fetch', vi.fn(async (url, options) => ({ok: true, blob: async () => new Blob(), json: async () => String(url).endsWith('/videos') && options?.method === 'POST' ? video : fixture()})));
    const closing = () => {const event = new Event('beforeunload', {cancelable: true}); window.dispatchEvent(event); return event.defaultPrevented;};
    const user = userEvent.setup();
    render(<App/>);
    await screen.findByText('Perfil individual');
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s'));
    await user.click(screen.getByRole('button', {name: /Análisis de series/}));
    expect(closing()).toBe(false);
    await user.upload(screen.getByLabelText('Cargar vídeo lateral (máximo 100 MB)'), new File(['x'], 'serie.mp4', {type: 'video/mp4'}));
    const image = await screen.findByAltText(/Fotograma 0 del vídeo lateral/);
    expect(closing()).toBe(false);
    fireEvent.load(image);
    await user.click(screen.getByRole('button', {name: 'Guardar o corregir punto'}));
    await waitFor(() => expect(closing()).toBe(true));
    // Cambiar de sesión con marcas sin guardar pide confirmación; al cancelar no se pierde nada.
    const confirm = vi.fn(() => false); vi.stubGlobal('confirm', confirm);
    expect([...screen.getByLabelText('Sesión seleccionada').options].map(o => o.textContent)).not.toContain('Sin sesión');
    await user.click(screen.getByLabelText(/Modo demostración/));
    expect(confirm).toHaveBeenCalledTimes(1);
    expect(confirm.mock.calls[0][0]).toContain('la marca que has puesto');
    expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s');
    expect(closing()).toBe(true);
    confirm.mockReturnValue(true);
    await user.click(screen.getByLabelText(/Modo demostración/));
    await waitFor(() => expect(closing()).toBe(false));
  });
  it('dice en la confirmación de dónde viene la velocidad guardada y destaca registrar una serie en la portada', async () => {
    vi.stubGlobal('fetch', vi.fn(async (_url, options) => ({ok: true, json: async () => options?.method === 'POST' ? {id: 'nueva', session_id: 's', load: 80, reps: 1, rest: 180, status: 'done', source: 'device', velocities: [.5]} : fixture()})));
    const user = userEvent.setup();
    render(<App/>);
    await screen.findByText('Perfil individual');
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s'));
    expect(screen.getByRole('button', {name: 'Registrar una serie'}).className).toContain('primary');
    expect(screen.getByRole('button', {name: 'Evaluar una sentadilla'}).className).not.toContain('primary');
    await user.click(screen.getByRole('button', {name: 'Registrar una serie'}));
    await user.click(screen.getByRole('button', {name: 'Guardar serie'}));
    const state = await screen.findByRole('group', {name: 'Estado de la serie'});
    expect(state.textContent).toContain('con la medición del dispositivo');
    expect(state.textContent).not.toContain('vídeo');
  });
  it('orienta a quien llega por primera vez y deja probar con datos de ejemplo', async () => {
    const empty = fixture(); empty.data.sessions = []; empty.data.athlete.name = '';
    const fetch = vi.fn(async url => ({ok: true, json: async () => String(url).includes('/api/demo/') ? {...fixture(), data: {...fixture().data, mode: 'demo'}} : empty}));
    vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup();
    render(<App/>);
    const steps = await screen.findByRole('region', {name: 'Primeros pasos'});
    expect(steps.textContent).toContain('crea la sesión de hoy');
    expect(screen.getByText(/Para revisar un vídeo necesitas antes una sesión/)).toBeTruthy();
    await user.click(screen.getByText('Qué significa cada término'));
    expect(screen.getByText(/Repeticiones que crees que te quedaban en reserva/)).toBeTruthy();
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    expect(screen.getByRole('button', {name: 'Crear sesión'}).closest('details').open).toBe(true);
    await user.click(screen.getByRole('button', {name: 'Resumen', exact: true}));
    await user.click(screen.getByRole('button', {name: 'Probar con datos de ejemplo'}));
    await waitFor(() => expect(screen.getByLabelText('Modo demostración · datos sintéticos').checked).toBe(true));
    expect(screen.queryByRole('region', {name: 'Primeros pasos'})).toBeNull();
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

describe('Trabajo sin guardar, errores y copias', () => {
  const ready = async () => {await screen.findByText('Perfil individual'); await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s'));};
  it('conserva el borrador de la serie al recargar la pestaña', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => fixture()})));
    const user = userEvent.setup(); const view = render(<App/>);
    await ready();
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    const load = screen.getByLabelText('Carga aplicada (kg)');
    await user.clear(load); await user.type(load, '72,5');
    await user.type(screen.getByLabelText('Notas de la serie'), 'Última seria');
    view.unmount(); render(<App/>);
    await ready();
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    expect(screen.getByLabelText('Carga aplicada (kg)').value).toBe('72,5');
    expect(screen.getByLabelText('Notas de la serie').value).toBe('Última seria');
  });
  it('muestra el error junto al botón, enfoca el campo y no envía nada', async () => {
    const fetch = vi.fn(async () => ({ok: true, json: async () => fixture()}));
    vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(); render(<App/>);
    await ready();
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    const load = screen.getByLabelText('Carga aplicada (kg)');
    await user.clear(load); await user.type(load, 'abc');
    const calls = fetch.mock.calls.length;
    await user.click(screen.getByRole('button', {name: 'Guardar serie'}));
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('Carga: introduzca un número válido');
    expect(alert.closest('label').textContent).toContain('Carga aplicada (kg)');
    expect(load.getAttribute('aria-invalid')).toBe('true');
    expect(document.activeElement).toBe(load);
    expect(fetch.mock.calls.length).toBe(calls);
    await user.clear(load); await user.type(load, '80');
    expect(screen.queryByRole('alert')).toBeNull();
  });
  it('lleva el foco al título de la sección al navegar con el menú', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => fixture()})));
    const user = userEvent.setup(); render(<App/>);
    await ready();
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    await waitFor(() => expect(document.activeElement).toBe(screen.getByRole('heading', {level: 1, name: 'Sesión actual'})));
  });
  it('olvida el historial leído y su confirmación en cuanto se elige otro archivo', async () => {
    const fetch = vi.fn(async () => ({ok: true, json: async () => fixture()}));
    vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(); render(<App/>);
    await ready();
    await user.click(screen.getByRole('button', {name: /Historial y validación/}));
    const picker = screen.getByLabelText('Importar historial JSON del mismo modo');
    // jsdom no implementa File.text(): se añade para leer el contenido como hace el navegador.
    const jsonFile = (content, name) => Object.assign(new File([content], name, {type: 'application/json'}), {text: async () => content});
    await user.upload(picker, jsonFile(JSON.stringify({mode: 'real', sessions: [], sets: []}), 'a.json'));
    await user.click(await screen.findByLabelText('He revisado el archivo y quiero sustituir este historial'));
    expect(screen.getByRole('button', {name: 'Importar historial revisado'}).disabled).toBe(false);
    await user.upload(picker, jsonFile('esto no es JSON', 'b.json'));
    expect((await screen.findByRole('alert')).textContent).toContain('no contiene un historial JSON válido');
    expect(screen.queryByRole('button', {name: 'Importar historial revisado'})).toBeNull();
    expect(fetch.mock.calls.some(([url, options]) => String(url).endsWith('/import') && options?.method === 'POST')).toBe(false);
  });
});

describe('Recuperación y demostración', () => {
  it('ofrece recuperar desde una copia cuando el historial guardado está dañado', async () => {
    const detail = 'El historial local está dañado o no es un JSON válido. Puede recuperarlo aquí mismo desde una exportación anterior; el archivo dañado se conserva aparte.';
    let repaired = false;
    const fetch = vi.fn(async (url, options) => {
      if (String(url).endsWith('/recover') && options?.method === 'POST') {repaired = true; return {ok: true, json: async () => ({saved: true})};}
      return repaired ? {ok: true, json: async () => fixture()} : {ok: false, json: async () => ({detail})};
    });
    vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(); render(<App/>);
    await screen.findByRole('heading', {name: 'Recuperar desde una copia'});
    const content = JSON.stringify({mode: 'real', sessions: [], sets: []});
    await user.upload(screen.getByLabelText('Elegir una copia exportada (JSON)'), Object.assign(new File([content], 'copia.json', {type: 'application/json'}), {text: async () => content}));
    const button = await screen.findByRole('button', {name: 'Recuperar el historial'});
    expect(button.disabled).toBe(true);
    await user.click(screen.getByLabelText('He revisado la copia y quiero recuperar el historial desde ella'));
    await user.click(button);
    await screen.findByText('Perfil individual');
    const sent = fetch.mock.calls.find(([url, options]) => String(url).endsWith('/api/real/recover') && options?.method === 'POST');
    expect(JSON.parse(sent[1].body)).toMatchObject({confirmed: true, data: {mode: 'real'}});
  });
  it('abre directamente los datos de ejemplo cuando la dirección pide la demostración', async () => {
    const fetch = vi.fn(async () => ({ok: true, json: async () => ({...fixture(), data: {...fixture().data, mode: 'demo'}})}));
    vi.stubGlobal('fetch', fetch);
    window.history.replaceState(null, '', '/?modo=demo');
    try {
      render(<App/>);
      await waitFor(() => expect(screen.getByLabelText(/Modo demostración/).checked).toBe(true));
      expect(String(fetch.mock.calls[0][0])).toContain('/api/demo/state');
    } finally {window.history.replaceState(null, '', '/');}
  });
});

describe('Ejercicios', () => {
  const exercises = {Sentadilla: ['Barra alta'], 'Press banca': ['Agarre cerrado'], 'Peso muerto': ['Convencional', 'Sumo']};
  it('crea una sesión de peso muerto con sus variantes y muestra el ejercicio', async () => {
    const lift = {id: 'd', date: '2026-10-03', exercise: 'Peso muerto', variant: 'Sumo', context: 'Habitual', notes: ''};
    const fetch = vi.fn(async (url, options) => ({ok: true, json: async () => options?.method === 'POST' ? lift
      : {...fixture(), exercises, ...(String(url).includes('session_id=d') ? {data: {...fixture().data, sessions: [...fixture().data.sessions, lift]}} : {})}}));
    vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(); render(<App/>);
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('s'));
    expect(screen.getByRole('option', {name: /Sentadilla · Barra alta · Habitual/})).toBeTruthy();
    await user.click(screen.getByRole('button', {name: /Sesión actual/}));
    await user.click(screen.getByText('Crear sesión', {selector: 'summary'}));
    await user.selectOptions(screen.getByLabelText('Ejercicio'), 'Peso muerto');
    expect(screen.getByLabelText('Variante').value).toBe('Convencional');
    expect(screen.getByText(/La evaluación de profundidad y la webcam son solo para sentadilla/)).toBeTruthy();
    await user.selectOptions(screen.getByLabelText('Variante'), 'Sumo');
    await user.click(screen.getByRole('button', {name: 'Crear sesión'}));
    const sent = fetch.mock.calls.find(([, options]) => options?.method === 'POST');
    expect(JSON.parse(sent[1].body)).toMatchObject({exercise: 'Peso muerto', variant: 'Sumo'});
    await waitFor(() => expect(screen.getByLabelText('Sesión seleccionada').value).toBe('d'));
    await user.click(screen.getByRole('button', {name: 'Analizar el vídeo de esta serie'}));
    expect(screen.getByText('Peso muerto: solo se mide la barra.')).toBeTruthy();
    expect(screen.queryByText('Validez de la sentadilla: revisión humana necesaria.')).toBeNull();
  });
});

describe('Revisión de vídeo sin recargas', () => {
  function Preview({confirm, exercise}) {
    const [error, setError] = useState('');
    const [workspace, setWorkspace] = useState({video: {token: 'video', name: 'Sintético', width: 640, height: 360, times: [0, .1, .2, .3, .4]}, frame: 0,
      cursor: {x: 320, y: 180}, target: 'bar', visible: true, points: [{frame: 0, x: 20, y: 10, valid: true}, {frame: 2, x: 20, y: 50, valid: true}, {frame: 4, x: 20, y: 10, valid: true}],
      intervals: [{start: 0, bottom: 2, end: 4}], calibration: {y1: '0', y2: '50', meters: '0,5'}, spatial: true,
      reference: {method: 'measured', description: 'Regla medida', original_timing: true},
      analysis: {analysis_id: 'valid', result: {velocities: [2], rows: [{repetition: 1, valid: true, velocity: 2, loss: 0}], loss: 0}}, reviewed: false, dirty: false});
    return <>{error && <div role="alert">{error}</div>}<VideoAnalysis api="/api/real" workspace={workspace} patch={value => setWorkspace(old => ({...old, ...value}))} confirm={confirm}
      run={async action => {try {setError(''); await action();} catch (e) {setError(e.message);}}} upload={() => {}} release={() => {}} back={() => {}} exercise={exercise}/></>;
  }
  it('adapta las fases y el ritmo al ejercicio de la sesión', () => {
    const squat = render(<Preview confirm={() => {}}/>);
    expect(screen.getByLabelText('Fondo / inicio de subida')).toBeTruthy();
    expect(screen.getByRole('columnheader', {name: 'Bajada hasta inicio de subida (s)'})).toBeTruthy();
    squat.unmount();
    const bench = render(<Preview confirm={() => {}} exercise="Press banca"/>);
    expect(screen.getByLabelText('Pecho / inicio de subida')).toBeTruthy();
    bench.unmount();
    render(<Preview confirm={() => {}} exercise="Peso muerto"/>);
    expect(screen.getByLabelText('Inicio de subida')).toBeTruthy();
    expect(screen.getByLabelText('Bloqueo / final de subida')).toBeTruthy();
    expect(screen.getByRole('columnheader', {name: 'Subida hasta el bloqueo (s)'})).toBeTruthy();
    // La trayectoria del ejemplo baja primero: como peso muerto no es una repetición válida.
    expect(screen.getAllByText('Revisar intervalo o visibilidad').length).toBe(3);
  });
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
