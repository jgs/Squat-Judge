import {afterEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Commands, {parseCommand} from './Commands.jsx';

afterEach(() => {cleanup(); vi.unstubAllGlobals();});
describe('Comandos revisados', () => {
  it('interpreta navegación, kilos decimales y descanso con unidades', () => {
    expect(parseCommand('Abre el análisis.').section).toBe('Análisis de series');
    expect(parseCommand('Prepara una serie de 72,5 kilos y 3 repeticiones').patch).toEqual({load: '72,5', reps: '3'});
    expect(parseCommand('Pon el descanso en 4 minutos').patch).toEqual({rest: '240'});
    for (const text of ['Guardar serie', 'Prepara una serie de 150 kilos y 0 repeticiones', 'Pon el descanso en 99 minutos', 'Pon el descanso en 180', 'Borra el historial']) expect(parseCommand(text)).toBeNull();
  });
  it('no aplica ni guarda nada hasta confirmar', async () => {
    const apply = vi.fn(), user = userEvent.setup(); render(<Commands apply={apply} context="real:s"/>);
    await user.click(screen.getByText('Comandos por voz o texto'));
    await user.type(screen.getByRole('textbox', {name: 'Instrucción'}), 'Pon el descanso en 4 minutos');
    expect(apply).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', {name: 'Aplicar comando revisado'}));
    expect(apply).toHaveBeenCalledWith(expect.objectContaining({patch: {rest: '240'}}));
    expect(screen.getByRole('textbox').value).toBe('');
  });
  it('conversa: pregunta lo que falta, pide confirmación y lee la respuesta con voz local', async () => {
    const spoken = [];
    vi.stubGlobal('SpeechSynthesisUtterance', class {constructor(text) {this.text = text;}});
    vi.stubGlobal('speechSynthesis', {getVoices: () => [{localService: true, lang: 'es-ES'}], cancel: vi.fn(), speak: message => spoken.push(message.text)});
    const apply = vi.fn(), user = userEvent.setup();
    render(<Commands apply={apply} context="real:s" assistant={{session: {id: 's'}}}/>);
    await user.click(screen.getByText('Comandos por voz o texto'));
    await user.click(screen.getByLabelText(/Leer las respuestas en voz alta/));
    const box = screen.getByRole('textbox', {name: 'Instrucción'});
    await user.type(box, 'Prepara una serie{Enter}');
    expect(screen.getByRole('log').textContent).toContain('¿Con cuántos kilos?');
    await user.type(box, '100{Enter}');
    await user.type(box, '5{Enter}');
    expect(screen.getByRole('log').textContent).toContain('Preparo 100 kg × 5 repeticiones. ¿Lo aplico?');
    expect(apply).not.toHaveBeenCalled();
    await user.type(box, 'sí{Enter}');
    expect(apply).toHaveBeenCalledWith(expect.objectContaining({patch: {load: '100', reps: '5'}}));
    expect(spoken.at(-1)).toContain('no se ha guardado nada');
    expect(spoken).toHaveLength(4);
  });
  it('explica en la conversación cuando la página rechaza la acción', async () => {
    const user = userEvent.setup(); render(<Commands apply={() => false} context="real:s" assistant={{}}/>);
    await user.click(screen.getByText('Comandos por voz o texto'));
    await user.type(screen.getByRole('textbox', {name: 'Instrucción'}), 'Ve al fotograma 30{Enter}');
    expect(screen.getByRole('log').textContent).toContain('No he podido aplicarlo');
  });
  it('no abre el micrófono si el idioma local no está disponible', async () => {
    const start = vi.fn();
    class Engine {static available = vi.fn(async () => 'unavailable'); start = start;}
    vi.stubGlobal('SpeechRecognition', Engine);
    const user = userEvent.setup(); render(<Commands apply={vi.fn()} context="real:s"/>);
    await user.click(screen.getByText('Comandos por voz o texto'));
    await user.click(screen.getByRole('button', {name: 'Hablar en castellano'}));
    await waitFor(() => expect(screen.getByText(/paquete local de castellano no está disponible/)).toBeTruthy());
    expect(Engine.available).toHaveBeenCalledWith({langs: ['es-ES'], processLocally: true});
    expect(start).not.toHaveBeenCalled();
  });
  it('usa reconocimiento local y exige revisar el resultado', async () => {
    let instance;
    class Engine {
      static available = async () => 'available';
      processLocally = false;
      start = vi.fn(() => {this.onresult({results: [[{transcript: 'Abre el análisis'}]]}); this.onend();});
      abort = vi.fn();
      constructor() {instance = this;}
    }
    vi.stubGlobal('SpeechRecognition', Engine);
    const apply = vi.fn(), user = userEvent.setup(); const view = render(<Commands apply={apply} context="real:s"/>);
    await user.click(screen.getByText('Comandos por voz o texto'));
    await user.click(screen.getByRole('button', {name: 'Hablar en castellano'}));
    await waitFor(() => expect(screen.getByRole('textbox').value).toBe('Abre el análisis'));
    expect(instance.processLocally).toBe(true); expect(instance.lang).toBe('es-ES'); expect(apply).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button', {name: 'Aplicar comando revisado'}));
    expect(apply).toHaveBeenCalledWith(expect.objectContaining({section: 'Análisis de series'}));
    view.unmount(); expect(instance.abort).toHaveBeenCalled();
  });
  it('ofrece instalar un idioma descargable sin iniciar el micrófono', async () => {
    const start = vi.fn();
    class Engine {
      static available = async () => 'downloadable';
      static install = vi.fn(async () => true);
      start = start;
    }
    vi.stubGlobal('SpeechRecognition', Engine);
    const user = userEvent.setup(); render(<Commands apply={vi.fn()} context="real:s"/>);
    await user.click(screen.getByText('Comandos por voz o texto'));
    await user.click(screen.getByRole('button', {name: 'Hablar en castellano'}));
    await user.click(await screen.findByRole('button', {name: 'Descargar castellano para voz local'}));
    await waitFor(() => expect(screen.getByText(/Paquete instalado/)).toBeTruthy());
    expect(Engine.install).toHaveBeenCalledWith({langs: ['es-ES'], processLocally: true});
    expect(start).not.toHaveBeenCalled();
  });
});
