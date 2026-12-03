import {afterEach, beforeEach, describe, expect, it, vi} from 'vitest';
import {cleanup, render, screen, waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import DepthReview, {CrossCheck, depthTitle} from './DepthReview.jsx';

beforeEach(() => {URL.createObjectURL = vi.fn(() => 'blob:local-test'); URL.revokeObjectURL = vi.fn();});
afterEach(() => {cleanup(); vi.unstubAllGlobals();});
describe('Comprobación cruzada', () => {
  it('distingue coincidencia, discrepancia y falta de segunda lectura sin emitir un veredicto propio', () => {
    const {rerender, container} = render(<CrossCheck check={{agreement: 'agree', secondary: 'valid', secondary_basis: 'bottom_features', joint_relation: 'hip_below_knee'}}/>);
    expect(screen.getByText('Segunda lectura: el modelo del punto más bajo coincide (profundidad suficiente).')).toBeTruthy();
    expect(screen.getByText(/el centro de la cadera queda por debajo del de la rodilla/)).toBeTruthy();
    rerender(<CrossCheck check={{agreement: 'disagree', secondary: 'invalid', secondary_basis: 'complete_sequence', joint_relation: 'near_level'}}/>);
    expect(screen.getByText(/Las lecturas no coinciden: el modelo del recorrido completo indica profundidad insuficiente/)).toBeTruthy();
    expect(container.querySelector('.comparison-disagreement')).toBeTruthy();
    rerender(<CrossCheck check={{agreement: 'unavailable', secondary: null, secondary_basis: 'bottom_features', joint_relation: null}}/>);
    expect(screen.getByText('Segunda lectura no disponible para este clip.')).toBeTruthy();
    expect(screen.queryByText(/Referencia IPF/)).toBeNull();
  });
});
describe('Evaluación directa de profundidad', () => {
  it('permite seleccionar una valoración estática del fondo y envía el método a la API', async () => {
    const fetch = vi.fn(async () => ({ok: true, json: async () => ({label: 'No concluyente',
      task: 'bottom_standard_vs_shallow', decision_basis: 'bottom_features', quality: {scale_normalized: true},
      bottom: {timestamp_seconds: 2.38, fully_observed_interior: true}})}));
    vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(); render(<DepthReview/>);
    await user.upload(screen.getByLabelText('Vídeo para evaluar profundidad'), new File(['clip'], 'rep.mp4', {type: 'video/mp4'}));
    await user.selectOptions(screen.getByLabelText('Método de valoración'), 'bottom');
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', {name: 'Evaluar repetición'}));
    expect(await screen.findByText(/Esta valoración utiliza solo la postura del fondo/)).toBeTruthy();
    expect(fetch.mock.calls[0][1].body.get('decision_mode')).toBe('bottom');
    expect(screen.queryByRole('button', {name: 'Comparar con candidata nueva'})).toBeNull();
  });
  it('localiza el fotograma del fondo sin presentarlo como criterio de la clasificación', async () => {
    const pause = vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {});
    vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => ({label: 'No concluyente',
      decision_basis: 'complete_sequence', bottom: {timestamp_seconds: 2.38, fully_observed_interior: true}})})));
    const user = userEvent.setup(); render(<DepthReview/>);
    await user.upload(screen.getByLabelText('Vídeo para evaluar profundidad'), new File(['clip'], 'rep.mp4', {type: 'video/mp4'}));
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', {name: 'Evaluar repetición'}));
    await user.click(await screen.findByRole('button', {name: 'Ir al punto más bajo'}));
    expect(screen.getByLabelText('Repetición para revisar').currentTime).toBe(2.38);
    expect(screen.getByText(/La clasificación actual sigue usando el recorrido completo/)).toBeTruthy();
    pause.mockRestore();
  });
  it('no titula como suficiente un resultado que la segunda lectura contradice', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => ({label: 'Compatible con la clase «válida» del conjunto local',
      cross_check: {agreement: 'disagree', secondary: 'invalid', secondary_basis: 'bottom_features'}})})));
    const user = userEvent.setup(); render(<DepthReview/>);
    await user.upload(screen.getByLabelText('Vídeo para evaluar profundidad'), new File(['clip'], 'rep.mp4', {type: 'video/mp4'}));
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', {name: 'Evaluar repetición'}));
    expect(await screen.findByRole('heading', {name: /Lecturas contradictorias/})).toBeTruthy();
    expect(screen.queryByRole('heading', {name: 'Profundidad suficiente según el modelo'})).toBeNull();
  });
  it('no presenta como favorable una lectura suficiente con la cadera por encima de la rodilla', async () => {
    const respond = relation => vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => ({label: 'Compatible con la clase «válida» del conjunto local',
      cross_check: {agreement: 'agree', secondary: 'valid', secondary_basis: 'bottom_features', joint_relation: relation}})})));
    respond('hip_above_knee');
    const user = userEvent.setup(); const {container} = render(<DepthReview/>);
    await user.upload(screen.getByLabelText('Vídeo para evaluar profundidad'), new File(['clip'], 'rep.mp4', {type: 'video/mp4'}));
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', {name: 'Evaluar repetición'}));
    expect(await screen.findByText(/Tómalo como dudoso/)).toBeTruthy();
    expect(container.querySelector('.depth-result').className).toContain('result-review');
    respond('hip_below_knee');
    await user.click(screen.getByRole('button', {name: 'Evaluar repetición'}));
    await waitFor(() => expect(container.querySelector('.depth-result.result-positive')).toBeTruthy());
    expect(screen.queryByText(/Tómalo como dudoso/)).toBeNull();
  });
  it('compara solo bajo petición y conserva una discrepancia entre los modelos', async () => {
    const primary = {label: 'Compatible con la clase «válida» del conjunto local', quality: {scale_normalized: true}};
    const fetch = vi.fn(async (_url, options) => ({ok: true, json: async () => options.body.get('compare_candidate') === 'true'
      ? {...primary, comparison: {status: 'Comparación experimental', class_prediction: 'shallow_reference', agreement: 'disagree', same_pose_sequence: true}}
      : primary}));
    vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(); render(<DepthReview/>);
    await user.upload(screen.getByLabelText('Vídeo para evaluar profundidad'), new File(['clip'], 'prueba.mp4', {type: 'video/mp4'}));
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', {name: 'Evaluar repetición'}));
    await user.click(await screen.findByRole('button', {name: 'Comparar con candidata nueva'}));
    expect(await screen.findByText(/Los modelos discrepan/)).toBeTruthy();
    expect(screen.getByRole('heading', {name: 'Profundidad suficiente según el modelo'})).toBeTruthy();
    expect(screen.getByText('Posible recorrido superficial según las referencias académicas')).toBeTruthy();
    expect(fetch.mock.calls.map(([, o]) => o.body.get('compare_candidate'))).toEqual(['false', 'true']);
  });
  it('conserva abstenciones y distingue sugerencia de certificación', () => {
    expect(depthTitle({label: 'No concluyente'})).toBe('No concluyente');
    expect(depthTitle({status: 'No evaluable'})).toBe('No evaluable');
    expect(depthTitle({label: 'Compatible con la clase «inválida» del conjunto local'})).toBe('Profundidad insuficiente según el modelo');
    expect(depthTitle({label: 'Compatible con la clase «válida» del conjunto local'})).toBe('Profundidad suficiente según el modelo');
    expect(depthTitle({task: 'rehab26_correct_vs_explicit_shallow', class_prediction: 'correct_reference'})).toBe('Recorrido compatible con la referencia académica');
    expect(depthTitle({task: 'rehab26_correct_vs_explicit_shallow', class_prediction: 'shallow_reference'})).toBe('Posible sentadilla superficial según la referencia académica');
  });
  it('requiere revisión del vídeo y muestra el resultado real del servidor', async () => {
    const fetch = vi.fn(async () => ({ok: true, json: async () => ({label: 'No concluyente', reason: 'Revisión independiente pendiente', competition_valid: null, quality: {scale_normalized: true}})}));
    vi.stubGlobal('fetch', fetch);
    const user = userEvent.setup(), view = render(<DepthReview/>);
    await user.upload(screen.getByLabelText('Vídeo para evaluar profundidad'), new File(['clip'], 'serie.mp4', {type: 'video/mp4'}));
    expect(screen.getByRole('button', {name: 'Evaluar repetición'}).disabled).toBe(true);
    expect(fetch).not.toHaveBeenCalled();
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', {name: 'Evaluar repetición'}));
    expect(await screen.findByRole('heading', {name: 'No concluyente'})).toBeTruthy();
    expect(screen.getByText('Modelo v4: escala del cuerpo normalizada.')).toBeTruthy();
    expect(fetch.mock.calls[0][0]).toBe('/api/depth/evaluate');
    expect(fetch.mock.calls[0][1].body.get('confirmed')).toBe('true');
    await user.click(screen.getByRole('button', {name: 'Escuchar resultado'}));
    expect(await screen.findByRole('alert')).toHaveProperty('textContent', expect.stringContaining('voz local'));
    view.unmount(); expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:local-test');
  });
  it('solicita cámara sin audio y libera el dispositivo al salir', async () => {
    const stop = vi.fn(), media = {getTracks: () => [{stop}]};
    const getUserMedia = vi.fn(async () => media);
    vi.stubGlobal('navigator', {mediaDevices: {getUserMedia}});
    vi.stubGlobal('MediaRecorder', class {});
    const user = userEvent.setup(), view = render(<DepthReview/>);
    await user.click(screen.getByRole('button', {name: 'Abrir cámara'}));
    await waitFor(() => expect(screen.getByRole('button', {name: 'Grabar repetición'})).toBeTruthy());
    expect(getUserMedia).toHaveBeenCalledWith(expect.objectContaining({audio: false}));
    view.unmount(); expect(stop).toHaveBeenCalled();
  });
  it('libera una cámara cuyo permiso llega después de cambiar a webcam', async () => {
    const stop = vi.fn();
    let grant;
    const permission = new Promise(resolve => {grant = resolve;});
    vi.stubGlobal('navigator', {mediaDevices: {getUserMedia: () => permission}});
    vi.stubGlobal('MediaRecorder', class {});
    const user = userEvent.setup(); render(<DepthReview/>);
    await user.click(screen.getByRole('button', {name: 'Abrir cámara'}));
    await user.click(screen.getByRole('button', {name: 'Webcam en directo'}));
    await user.click(screen.getByRole('button', {name: 'Vídeo y grabación'}));
    grant({getTracks: () => [{stop}]});
    await waitFor(() => expect(stop).toHaveBeenCalledTimes(1));
    expect(screen.queryByLabelText('Vista de cámara en directo')).toBeNull();
  });
  it('al terminar la grabación crea un clip revisable y cierra la cámara', async () => {
    const stop = vi.fn();
    vi.stubGlobal('navigator', {mediaDevices: {getUserMedia: async () => ({getTracks: () => [{stop}]})}});
    class Recorder {
      static isTypeSupported = type => type === 'video/webm';
      state = 'inactive';
      start() {this.state = 'recording';}
      stop() {this.state = 'inactive'; this.ondataavailable({data: new Blob(['clip'], {type: 'video/webm'})}); this.onstop();}
    }
    vi.stubGlobal('MediaRecorder', Recorder);
    const user = userEvent.setup(); render(<DepthReview/>);
    await user.click(screen.getByRole('button', {name: 'Abrir cámara'}));
    await user.click(await screen.findByRole('button', {name: 'Grabar repetición'}));
    await user.click(screen.getByRole('button', {name: 'Terminar grabación'}));
    expect(await screen.findByText('repeticion.webm')).toBeTruthy();
    expect(screen.getByRole('button', {name: 'Evaluar repetición'}).disabled).toBe(true);
    expect(stop).toHaveBeenCalled();
  });
  it('solo lee resultados con una voz española local', async () => {
    const speak = vi.fn(), cancel = vi.fn(), voice = {localService: true, lang: 'es-ES'};
    vi.stubGlobal('speechSynthesis', {getVoices: () => [voice], speak, cancel});
    vi.stubGlobal('SpeechSynthesisUtterance', class {constructor(text) {this.text = text;}});
    vi.stubGlobal('fetch', vi.fn(async () => ({ok: true, json: async () => ({label: 'No concluyente'})})));
    const user = userEvent.setup(); render(<DepthReview/>);
    await user.upload(screen.getByLabelText('Vídeo para evaluar profundidad'), new File(['clip'], 'clip.mp4', {type: 'video/mp4'}));
    await user.click(screen.getByRole('checkbox'));
    await user.click(screen.getByRole('button', {name: 'Evaluar repetición'}));
    await user.click(await screen.findByRole('button', {name: 'Escuchar resultado'}));
    expect(speak).toHaveBeenCalledWith(expect.objectContaining({voice, text: expect.stringContaining('No concluyente')}));
  });
});
