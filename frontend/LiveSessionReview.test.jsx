import {afterEach,it,expect,vi} from 'vitest';
import {cleanup,render,screen,fireEvent} from '@testing-library/react';
import LiveSessionReview,{LiveCaptureFeedback} from './LiveSessionReview.jsx';
import {sessionEntry} from './liveSession.js';

afterEach(()=>{cleanup();vi.useRealTimers();vi.restoreAllMocks();vi.unstubAllGlobals();});
it('descarga un resumen explícito y revoca el enlace temporal',()=>{
  vi.useFakeTimers();
  const createObjectURL=vi.fn(()=> 'blob:summary'),revokeObjectURL=vi.fn();
  vi.stubGlobal('URL',{createObjectURL,revokeObjectURL});
  vi.stubGlobal('Blob',class{constructor(parts){this.parts=parts;}});
  const click=vi.spyOn(HTMLAnchorElement.prototype,'click').mockImplementation(()=>{});
  const rows=[sessionEntry({reference_id:'one',rep:1,verdict:'insufficient',title:'Insuficiente'},{duration:2.4})];
  render(<LiveSessionReview entries={rows} startedAt="start" count={1}/>);
  fireEvent.click(screen.getByRole('button',{name:'Descargar resumen JSON'}));
  const exported=JSON.parse(createObjectURL.mock.calls[0][0].parts[0]);
  expect(exported.totals.insufficient).toBe(1);expect(exported.contains_images).toBe(false);expect(click).toHaveBeenCalled();
  vi.advanceTimersByTime(1000);expect(revokeObjectURL).toHaveBeenCalledWith('blob:summary');
});
it('muestra disponibilidad de lectura sin presentarla como precisión',()=>{
  render(<LiveCaptureFeedback running quality={{usable:false,title:'Completa el encuadre',hint:'Muestra tobillo',valid:6,samples:10}}/>);
  expect(screen.getByText('Muestra tobillo')).toBeTruthy();
  expect(screen.getByText(/6 de 10 lecturas/).textContent).toContain('no precisión');
});
it('permite registrar una revisión y distingue las referencias excluidas',()=>{
  const onReview=vi.fn();
  const rows=[{id:'a',rep:1,verdict:'sufficient',title:'Suficiente'},{id:'b',rep:2,verdict:'insufficient',title:'Insuficiente',calibration_reference:true}];
  render(<LiveSessionReview entries={rows} startedAt="start" count={2} onReview={onReview}/>);
  fireEvent.change(screen.getByLabelText('Tu revisión de la repetición 1'),{target:{value:'insufficient'}});
  expect(onReview).toHaveBeenCalledWith('a','insufficient');
  expect(screen.queryByLabelText('Tu revisión de la repetición 2')).toBeNull();
  expect(screen.getByText('Referencia de calibración · excluida')).toBeTruthy();
});
