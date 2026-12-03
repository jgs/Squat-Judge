import {describe,it,expect} from 'vitest';
import {selectLiveBottom} from './liveBottom.js';

function frames(){return Array.from({length:13},(_,i)=>({seconds:i*.125,blob:new Blob([String(i)]),points:Array.from({length:33},(_,id)=>[.5,id===23?.3+(.6-Math.abs(6-i)*.1):.2,0,1])}));}
describe('Ventana del fondo en directo',()=>{
  it('valora el fondo aunque se pierdan articulaciones fuera de esa ventana',()=>{
    const rows=frames();rows[0].points=[];rows[12].points=[];
    expect(selectLiveBottom(rows,'left',0,1.5)?.[2].seconds).toBe(.75);
  });
  it('usa cinco imágenes próximas aunque el detector tarde casi un segundo entre observaciones',()=>{
    const rows=frames().map((f,i)=>({...f,seconds:i*.85}));
    const pictures=Array.from({length:211},(_,i)=>({seconds:i*.05,blob:new Blob([String(i)])}));
    const window=selectLiveBottom(rows,'left',0,10.2,pictures);
    expect(window).toHaveLength(5);expect(window[2].seconds).toBeCloseTo(5.1);
    expect(window[4].seconds-window[0].seconds).toBeCloseTo(.2);
    expect(new Set(window.map(f=>f.blob)).size).toBe(5);
  });
  it('no sustituye por imágenes alejadas si no se ha capturado el fondo',()=>{
    const rows=frames().map((f,i)=>({...f,seconds:i*.85}));
    const pictures=Array.from({length:50},(_,i)=>({seconds:i*.05,blob:new Blob([String(i)])}));
    expect(selectLiveBottom(rows,'left',0,10.2,pictures)).toBeNull();
  });
  it('no desplaza el fondo a un pico aislado de cadera',()=>{
    const rows = frames();
    rows[2].points[23][1] = .99;
    expect(selectLiveBottom(rows,'left',0,1.5,rows)?.[2].seconds).toBe(.75);
  });
  it('elige cinco observaciones reales alrededor del fondo y conserva sus imágenes',()=>{
    const rows=frames(), window=selectLiveBottom(rows,'left',.3,1.5);
    expect(window).toHaveLength(5);expect(window[2].seconds).toBe(.75);
    expect(window[0]).toBe(rows[4]);expect(window[4]).toBe(rows[8]);
    expect(new Set(window.map(f=>f.blob)).size).toBe(5);
  });
  it('se abstiene con pérdidas de seguimiento, saltos temporales o muy pocas imágenes',()=>{
    const rows=frames();rows[6].points=[];
    expect(selectLiveBottom(rows,'left',0,1.5)).toBeNull();
    expect(selectLiveBottom(frames().filter((_,i)=>i<3||i>6),'left',0,1.5)).toBeNull();
    expect(selectLiveBottom(frames().slice(0,4),'left',0,1.5)).toBeNull();
  });
});
