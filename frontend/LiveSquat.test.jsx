import {afterEach, describe, it, expect, vi} from 'vitest';
import {cleanup, render, screen, waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import LiveSquat from './LiveSquat.jsx';

afterEach(()=>{cleanup();vi.restoreAllMocks();vi.unstubAllGlobals();});
describe('Webcam en directo',()=>{
  it('pausa el contador cuando YOLO detecta varias personas',async()=>{
    vi.stubGlobal('navigator',{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop:vi.fn()}],getVideoTracks:()=>[]})}});
    vi.spyOn(HTMLMediaElement.prototype,'play').mockResolvedValue();
    vi.spyOn(HTMLVideoElement.prototype,'videoWidth','get').mockReturnValue(640);
    vi.spyOn(HTMLVideoElement.prototype,'videoHeight','get').mockReturnValue(480);
    vi.spyOn(HTMLCanvasElement.prototype,'getContext').mockReturnValue({drawImage(){},beginPath(){},moveTo(){},lineTo(){},stroke(){},arc(){},fill(){}});
    vi.spyOn(HTMLCanvasElement.prototype,'toBlob').mockImplementation(callback=>callback(new Blob(['frame'],{type:'image/jpeg'})));
    const fetch=vi.fn(async()=>({ok:true,json:async()=>({landmarks:[],people_detected:2,detector:'YOLOv8n Pose'})}));
    vi.stubGlobal('fetch',fetch);
    const user=userEvent.setup();render(<LiveSquat/>);
    await user.click(screen.getByRole('button',{name:'Activar webcam en directo'}));
    expect(await screen.findByText('Varias personas · encuadra solo al atleta')).toBeTruthy();
    expect(fetch.mock.calls.some(([url])=>url==='/api/live/depth')).toBe(false);
  });
  it('conserva imágenes próximas mientras una inferencia está pendiente y libera la cámara al salir',async()=>{
    const stop=vi.fn();
    vi.stubGlobal('navigator',{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop}],getVideoTracks:()=>[]})}});
    vi.spyOn(HTMLMediaElement.prototype,'play').mockResolvedValue();
    vi.spyOn(HTMLVideoElement.prototype,'videoWidth','get').mockReturnValue(640);
    vi.spyOn(HTMLVideoElement.prototype,'videoHeight','get').mockReturnValue(480);
    vi.spyOn(HTMLCanvasElement.prototype,'getContext').mockReturnValue({drawImage(){}});
    const capture=vi.spyOn(HTMLCanvasElement.prototype,'toBlob').mockImplementation(callback=>callback(new Blob(['frame'],{type:'image/jpeg'})));
    const fetch=vi.fn(()=>new Promise(()=>{}));vi.stubGlobal('fetch',fetch);
    const user=userEvent.setup(),view=render(<LiveSquat/>);
    await user.click(screen.getByRole('button',{name:'Activar webcam en directo'}));
    await waitFor(()=>expect(capture.mock.calls.length).toBeGreaterThan(6),{timeout:2000});
    expect(fetch).toHaveBeenCalledTimes(1);
    view.unmount();expect(stop).toHaveBeenCalled();
  });
  it('valora el fondo al completar una repetición y muestra el resultado recibido',async()=>{
    const angles=[150,150,150,125,125,105,90,100,120,140,145,150];let index=0;
    const stop=vi.fn();
    vi.stubGlobal('navigator',{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop}],getVideoTracks:()=>[]})}});
    vi.spyOn(HTMLMediaElement.prototype,'play').mockResolvedValue();
    vi.spyOn(HTMLVideoElement.prototype,'videoWidth','get').mockReturnValue(640);
    vi.spyOn(HTMLVideoElement.prototype,'videoHeight','get').mockReturnValue(640);
    vi.spyOn(HTMLCanvasElement.prototype,'getContext').mockReturnValue({drawImage(){},beginPath(){},moveTo(){},lineTo(){},stroke(){},arc(){},fill(){}});
    vi.spyOn(HTMLCanvasElement.prototype,'toBlob').mockImplementation(callback=>callback(new Blob(['real-frame-placeholder'],{type:'image/jpeg'})));
    const fetch=vi.fn(async(url)=>{
      if(url==='/api/live/depth')return {ok:true,json:async()=>({verdict:'sufficient',title:'Profundidad suficiente según el modelo',reason:'Resultado de prueba',score_valid_reference:.95,model_sha256:'test-model'})};
      const angle=angles[Math.min(index++,angles.length-1)], radians=angle*Math.PI/180;
      const y=.3+(150-angle)/250;
      const points=Array.from({length:33},()=>[.5,.5,0,0]);
      points[11]=[.5,.1,0,1];points[23]=[.5,y,0,1];points[25]=[.5,.65,0,1];points[27]=[.5+Math.sin(radians)*.2,.65-Math.cos(radians)*.2,0,1];
      return {ok:true,json:async()=>({landmarks:points})};
    });
    vi.stubGlobal('fetch',fetch);
    const user=userEvent.setup();render(<LiveSquat/>);
    await user.click(screen.getByRole('button',{name:'Activar webcam en directo'}));
    await waitFor(()=>expect(screen.getByRole('heading',{name:'Profundidad suficiente según el modelo'})).toBeTruthy(),{timeout:5000});
    expect(screen.getByRole('region',{name:'Resumen de la captura'})).toBeTruthy();
    const depth=fetch.mock.calls.find(([url])=>url==='/api/live/depth');
    expect(depth[1].body.getAll('files')).toHaveLength(5);
    expect(JSON.parse(depth[1].body.get('timestamps'))).toHaveLength(5);
    await user.click(screen.getByRole('button',{name:'Marcar última como suficiente'}));
    expect(screen.getByText('Referencia suficiente guardada en memoria. Falta una superficial.')).toBeTruthy();
    await user.click(screen.getByRole('button',{name:'Marcar última como superficial'}));
    expect(screen.getByRole('alert').textContent).toContain('distintas');
  });
  it('no abre la cámara hasta pulsar y cierra las pistas al desmontar',async()=>{
    const stop=vi.fn(), getUserMedia=vi.fn(async()=>({getTracks:()=>[{stop}],getVideoTracks:()=>[]}));
    vi.stubGlobal('navigator',{mediaDevices:{getUserMedia}});
    vi.spyOn(HTMLMediaElement.prototype,'play').mockResolvedValue();
    const user=userEvent.setup(), view=render(<LiveSquat/>);
    expect(getUserMedia).not.toHaveBeenCalled();
    await user.click(screen.getByRole('button',{name:'Activar webcam en directo'}));
    await screen.findByRole('button',{name:'Detener webcam'});
    expect(getUserMedia).toHaveBeenCalledWith(expect.objectContaining({audio:false}));
    view.unmount();expect(stop).toHaveBeenCalled();
  });
  it('libera una cámara cuyo permiso termina después de cancelar la apertura',async()=>{
    let resolve;
    const stop=vi.fn(), pending=new Promise(done=>{resolve=done;});
    vi.stubGlobal('navigator',{mediaDevices:{getUserMedia:()=>pending}});
    const user=userEvent.setup();render(<LiveSquat/>);
    await user.click(screen.getByRole('button',{name:'Activar webcam en directo'}));
    await user.click(screen.getByRole('button',{name:'Cancelar apertura'}));
    resolve({getTracks:()=>[{stop}]});
    await waitFor(()=>expect(stop).toHaveBeenCalled());
  });
  it('explica la denegación del permiso sin comenzar el procesamiento',async()=>{
    vi.stubGlobal('navigator',{mediaDevices:{getUserMedia:async()=>{throw new DOMException('Denied','NotAllowedError');}}});
    const fetch=vi.fn();vi.stubGlobal('fetch',fetch);
    const user=userEvent.setup();render(<LiveSquat/>);
    await user.click(screen.getByRole('button',{name:'Activar webcam en directo'}));
    expect((await screen.findByRole('alert')).textContent).toContain('No se ha permitido');
    expect(fetch).not.toHaveBeenCalled();
  });
});
