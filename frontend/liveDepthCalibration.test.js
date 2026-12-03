import {describe,it,expect} from 'vitest';
import {addDepthReference,personalDepth} from './liveDepthCalibration.js';

const result=(score,rep,extra={})=>({score_valid_reference:score,rep,model_sha256:'test-model',verdict:'uncertain',...extra});
function calibration(){
  const good=addDepthReference(null,result(.95,1),'sufficient').calibration;
  return addDepthReference(good,result(.49,2),'insufficient').calibration;
}
describe('Referencias personales de profundidad',()=>{
  it('no modifica una lectura hasta disponer de las dos referencias',()=>{
    const reading=result(.49,3);
    expect(personalDepth(reading,addDepthReference(null,result(.95,1),'sufficient').calibration)).toBe(reading);
    expect(personalDepth(reading,null)).toBe(reading);
  });
  it('separa nuevas lecturas usando las referencias sin cambiar los pesos ni declarar certeza',()=>{
    const c=calibration();
    expect(personalDepth(result(.51,3),c).verdict).toBe('insufficient');
    expect(personalDepth(result(.93,4),c).verdict).toBe('sufficient');
    expect(personalDepth(result(c.threshold,5),c).verdict).toBe('uncertain');
    expect(personalDepth(result(.51,3),c).title).toContain('según tus referencias');
    expect(c.model).toBe('test-model');
  });
  it('rechaza reutilizar la misma repetición o dos referencias que el modelo no separa',()=>{
    const first=addDepthReference(null,result(.6,1),'sufficient').calibration;
    expect(addDepthReference(first,result(.49,1),'insufficient').error).toContain('distintas');
    expect(addDepthReference(first,result(.58,2),'insufficient').error).toContain('no se distinguen');
    expect(addDepthReference(first,result(.9,2),'insufficient').error).toContain('no se distinguen');
  });
  it('no convierte pérdidas de seguimiento ni cambios de modelo en un veredicto',()=>{
    const c=calibration();
    const missing=result(.49,3,{verdict:'not_evaluable'}), other=result(.49,4,{model_sha256:'other'});
    expect(personalDepth(missing,c)).toBe(missing);expect(personalDepth(other,c)).toBe(other);
    expect(addDepthReference(null,missing,'insufficient').error).toBeTruthy();
    expect(addDepthReference(c,other,'sufficient').error).toContain('cambiado');
    expect(addDepthReference(null,result(NaN,3),'sufficient').error).toBeTruthy();
  });
  it('distingue referencias nuevas aunque se reinicie el contador',()=>{
    const first=addDepthReference(null,result(.95,1,{reference_id:'first'}),'sufficient').calibration;
    expect(addDepthReference(first,result(.49,1,{reference_id:'second'}),'insufficient').calibration.threshold).toBeCloseTo(.881);
  });
  it('rechaza un punto intermedio que antes se aceptaba por el corte a mitad de camino',()=>{
    expect(personalDepth(result(.8,3),calibration()).verdict).toBe('insufficient');
    expect(personalDepth(result(.95,4),calibration()).verdict).toBe('sufficient');
  });
  it('separa profundidades relativas aunque el índice del modelo se sature',()=>{
    const first=addDepthReference(null,result(.999,1,{joint_center_depth_ratio:.1}),'sufficient').calibration;
    const c=addDepthReference(first,result(.999,2,{joint_center_depth_ratio:-.3}),'insufficient').calibration;
    expect(c.metric).toBe('joint_center_depth_ratio');
    expect(personalDepth(result(.999,3,{joint_center_depth_ratio:-.1}),c).verdict).toBe('insufficient');
    expect(personalDepth(result(.999,4,{joint_center_depth_ratio:.1}),c).verdict).toBe('sufficient');
    expect(personalDepth(result(.999,5),c).verdict).toBe('not_evaluable');
  });
  it('bloquea el ajuste incompatible en vez de volver a aceptar con el criterio general',()=>{
    const first=addDepthReference(null,result(.99,1),'sufficient').calibration;
    const blocked=addDepthReference(first,result(.99,2),'insufficient').calibration;
    expect(blocked.status).toBe('conflict');
    expect(personalDepth(result(.999,3,{verdict:'sufficient'}),blocked).verdict).toBe('uncertain');
  });
});
