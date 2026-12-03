import {describe, it, expect} from 'vitest';
import {initialSquat, updateSquat, kneeAngle, calibrateStanding} from './liveSquat.js';

function pose(angle) {
  const points = Array.from({length:33},()=>[.5,.5,0,0]);
  const radians = angle*Math.PI/180;
  points[11]=[.5,.1,0,1]; points[23]=[.5,.3,0,1]; points[25]=[.5,.5,0,1];
  points[27]=[.5+Math.sin(radians)*.2,.5-Math.cos(radians)*.2,0,1];
  return points;
}
function run(angles, state=initialSquat(), start=0) {
  return angles.reduce((current,angle,index)=>updateSquat(current,pose(angle),640,640,start+index*.15),state);
}
describe('Contador geométrico en directo',()=>{
  it('no cancela observaciones válidas solo porque el equipo tarde casi un segundo',()=>{
    let state=initialSquat();
    [150,150,150,125,125,100,90,120,140,145,150].forEach((angle,i)=>{state=updateSquat(state,pose(angle),640,640,i*.946);});
    expect(state.count).toBe(1);
  });
  it('cuenta una bajada y subida y no vuelve a contar al permanecer de pie',()=>{
    const result=run([180,180,180,140,140,110,100,140,165,170,175,180,180]);
    expect(result.count).toBe(1);expect(result.phase).toBe('standing');
    expect(result.lastBottom).toBeTruthy();
  });
  it('no cuenta un vídeo estático, una flexión corta ni empezar ya agachado',()=>{
    expect(run(Array(25).fill(180)).count).toBe(0);
    expect(run([180,180,180,165,165,170,175,175]).count).toBe(0);
    expect(run([100,100,100,140,170,170,170]).count).toBe(0);
  });
  it('cancela una repetición si la pérdida dura más de medio segundo o hay un salto temporal',()=>{
    const partial=run([180,180,180,140,140,100]);
    const missing=pose(100);missing[27][3]=.1;
    const interrupted=updateSquat(partial,missing,640,640,1);
    expect(run([170,170,170],interrupted,1.4).count).toBe(0);
    expect(run([170,170,170],partial,4).count).toBe(0);
  });
  it('cuenta aunque la postura de pie se estime por debajo de 160 grados',()=>{
    const angles=[151,150,152,125,125,100,90,120,141,145,150];
    expect(run(angles).count).toBe(1);
    expect(run(angles).reference).toBe(151);
  });
  it('no exige hombro visible para medir la rodilla y contar',()=>{
    let state=initialSquat();
    [150,150,150,125,125,105,95,120,142,145,150].forEach((angle,index)=>{
      const points=pose(angle);points[11][3]=0;
      state=updateSquat(state,points,640,640,index*.15);
    });
    expect(state.count).toBe(1);
  });
  it('pausa ante una pérdida breve sin borrar una flexión ya observada',()=>{
    let state=run([150,150,150,125,125,100]);
    state=updateSquat(state,[],640,640,.9);
    expect(state.angle).toBeNull();
    state=run([120,140,145,150],state,1.05);
    expect(state.count).toBe(1);
  });
  it('permite calibrar de pie sin borrar el total y rechaza una lectura ausente o demasiado flexionada',()=>{
    const observed=run([140],initialSquat(2));
    const calibrated=calibrateStanding(observed);
    expect(calibrated.reference).toBeCloseTo(140);expect(calibrated.count).toBe(2);
    expect(run([115,115,95,90,115,135,140],calibrated,.2).count).toBe(3);
    expect(calibrateStanding({...observed,angle:null})).toBeNull();
    expect(calibrateStanding({...observed,angle:110})).toBeNull();
  });
  it('usa dimensiones reales y rechaza articulaciones no visibles o fuera del encuadre',()=>{
    expect(kneeAngle(pose(180),'left',640,480)).toBeCloseTo(180);
    const bad=pose(100);bad[23][0]=2;
    expect(kneeAngle(bad,'left',640,480)).toBeNull();
    expect(kneeAngle([],'left',640,480)).toBeNull();
  });
});
