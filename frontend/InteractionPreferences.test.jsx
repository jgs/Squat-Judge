import {afterEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import InteractionPreferences, {defaultPreferences, readPreferences} from './InteractionPreferences.jsx';
import ReviewGuide from './ReviewGuide.jsx';
import {reviewSteps} from './reviewGuide.js';
import {parseCommand} from './Commands.jsx';

afterEach(() => {cleanup(); localStorage.clear(); vi.restoreAllMocks();});

describe('Adaptación explícita y revisión guiada', () => {
  it('recupera solo opciones booleanas y tolera almacenamiento corrupto o bloqueado', () => {
    localStorage.setItem('gemelo-interface', '{incorrecto');
    expect(readPreferences()).toEqual(defaultPreferences);
    localStorage.setItem('gemelo-interface', JSON.stringify({largeText: true, highContrast: 'sí', guided: false, video: 'privado'}));
    expect(readPreferences()).toEqual({largeText: true, highContrast: false, guided: false});
    vi.spyOn(Storage.prototype, 'getItem').mockImplementation(() => {throw Error('Bloqueado');});
    expect(readPreferences()).toEqual(defaultPreferences);
  });
  it('propone preferencias solo después de una acción de la persona', async () => {
    const change = vi.fn(), user = userEvent.setup();
    render(<InteractionPreferences value={defaultPreferences} change={change}/>);
    await user.click(screen.getByText('Lectura y guía de uso'));
    expect(change).not.toHaveBeenCalled();
    await user.click(screen.getByLabelText('Texto más grande'));
    expect(change).toHaveBeenCalledWith({...defaultPreferences, largeText: true});
  });
  it('no confunde haber cargado vídeo con una medición revisada', () => {
    expect(reviewSteps({}).filter(s => s.done)).toHaveLength(0);
    const workspace = {video: {}, points: [{valid: true}, {valid: false}, {valid: true}], intervals: [{}],
      spatial: true, reference: {method: 'assumed', description: 'Supuesto', original_timing: true}, calibration: {meters: '0,5'},
      analysis: {analysis_id: 'old'}, dirty: true, reviewed: true};
    const steps = reviewSteps(workspace);
    expect(steps.map(s => s.done)).toEqual([true, false, true, false, false]);
    render(<ReviewGuide workspace={workspace}/>);
    expect(screen.getByText(/Revisar la trayectoria\. Marca al menos/)).toBeTruthy();
  });
  it('solo enlaza pasos disponibles cuando aún no hay vídeo', () => {
    render(<ReviewGuide workspace={{}}/>);
    expect(screen.getAllByRole('link')).toHaveLength(1);
    expect(screen.getByRole('link').getAttribute('href')).toBe('#review-video');
  });
  it('interpreta órdenes de revisión sin permitir confirmar ni guardar', () => {
    expect(parseCommand('Ve al fotograma 30').review).toEqual({frame: 30});
    expect(parseCommand('Pon el objetivo de subida en 1,5 segundos').tempo).toEqual({target: '1,5'});
    expect(parseCommand('He sentido la subida rápida').tempo).toEqual({perception: 'rápida'});
    expect(parseCommand('Prepara una serie de 60 kilos y 1 repetición').patch.reps).toBe('1');
    for (const text of ['Confirma todos los puntos', 'Guarda la medición', 'Ve al fotograma -1', 'Pon el objetivo de subida en 0 segundos', 'Pon el objetivo de subida en 99 segundos']) expect(parseCommand(text)).toBe(null);
  });
});
