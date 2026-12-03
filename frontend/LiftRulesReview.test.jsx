import {afterEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import LiftRulesReview from './LiftRulesReview.jsx';

afterEach(() => {cleanup(); vi.unstubAllGlobals();});
const prepare = response => {
  vi.stubGlobal('URL', {...URL, createObjectURL: () => 'blob:x', revokeObjectURL: () => {}});
  const fetchMock = vi.fn(async () => ({ok: true, status: 200, headers: {get: () => 'application/json'}, json: async () => response, text: async () => JSON.stringify(response)}));
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
};

describe('Postura en press banca y peso muerto', () => {
  it('envía el ejercicio elegido y muestra el resultado con su referencia y sus límites', async () => {
    const fetchMock = prepare({status: 'Evaluado', reading: 'locked', label: 'Bloqueo observado', detail: 'En lo alto, rodilla y cadera quedan extendidas (176° y 170°).', held_seconds: .8, top_time: 6,
      rule: 'Reglamento IPF: al terminar, rodillas bloqueadas.', scope: 'Estimación experimental.'});
    const user = userEvent.setup();
    render(<LiftRulesReview/>);
    await user.selectOptions(screen.getByLabelText('Ejercicio que se valora'), 'Peso muerto');
    await user.upload(screen.getByLabelText('Vídeo para valorar la postura'), new File(['v'], 'peso.mp4', {type: 'video/mp4'}));
    expect(screen.getByRole('button', {name: 'Valorar postura'}).disabled).toBe(true);
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', {name: 'Valorar postura'}));
    await waitFor(() => expect(screen.getByText('Bloqueo observado')).toBeTruthy());
    expect(fetchMock.mock.calls[0][0]).toBe('/api/lift/evaluate');
    expect(fetchMock.mock.calls[0][1].body.get('exercise')).toBe('Peso muerto');
    expect(screen.getByText(/durante 0,8 s/)).toBeTruthy();
    expect(screen.getByText('Estimación experimental.')).toBeTruthy();
  });
  it('explica la abstención sin presentarla como resultado', async () => {
    prepare({status: 'No evaluable', reason: 'La persona se ve demasiado pequeña para apreciar si la cadera se despega.'});
    const user = userEvent.setup();
    render(<LiftRulesReview/>);
    await user.upload(screen.getByLabelText('Vídeo para valorar la postura'), new File(['v'], 'banca.mp4', {type: 'video/mp4'}));
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', {name: 'Valorar postura'}));
    await waitFor(() => expect(screen.getByRole('heading', {name: 'No evaluable'})).toBeTruthy());
    expect(screen.getByText(/demasiado pequeña/)).toBeTruthy();
  });
});
