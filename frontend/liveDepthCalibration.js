// Session-only adjustment from two user-labelled references, not model retraining.
export function addDepthReference(current, judgement, label) {
  const score=judgement?.score_valid_reference;
  if(!['sufficient','insufficient'].includes(label) || !Number.isFinite(score) || score<0 || score>1 || !judgement.model_sha256 || judgement.verdict==='not_evaluable')return {error:'Primero completa una repetición con una lectura del modelo.'};
  if(current?.model && current.model!==judgement.model_sha256)return {error:'El modelo ha cambiado. Borra las referencias y calibra de nuevo.'};
  const next={...current,model:judgement.model_sha256,[label]:{score,depth:judgement.joint_center_depth_ratio,rep:judgement.rep,reference:judgement.reference_id || `rep-${judgement.rep}`}};
  if(next.sufficient && next.insufficient){
    if(next.sufficient.reference===next.insufficient.reference)return {error:'Usa dos repeticiones distintas: una suficiente y otra superficial.'};
    const geometric=Number.isFinite(next.sufficient.depth) && Number.isFinite(next.insufficient.depth);
    next.metric=geometric?'joint_center_depth_ratio':'score_valid_reference';
    const good=geometric?next.sufficient.depth:next.sufficient.score;
    const bad=geometric?next.insufficient.depth:next.insufficient.score;
    const gap=good-bad;
    if(gap<(geometric ? .1 : .05))return {calibration:{...next,status:'conflict',threshold:null,margin:null},error:'Las dos referencias no se distinguen de forma coherente. El ajuste queda bloqueado: revisa el fondo y vuelve a marcar las referencias.'};
    // Require a posture close to the sufficient reference, not merely halfway.
    next.threshold=bad+.85*gap;
    next.margin=Math.min(geometric ? .02 : .03,gap*.05);
    next.status='ready';
  }
  return {calibration:next};
}

export function personalDepth(judgement, calibration) {
  if(!judgement || !calibration || judgement.model_sha256!==calibration.model || ['not_evaluable','pending'].includes(judgement.verdict))return judgement;
  if(calibration.status==='conflict')return {...judgement,verdict:'uncertain',personalized:true,title:'Referencias incompatibles: revisión necesaria',reason:'Las referencias no permiten distinguir las dos profundidades. Vuelve a marcarlas antes de aceptar una valoración personalizada.'};
  if(!Number.isFinite(calibration.threshold))return judgement;
  const value=judgement[calibration.metric || 'score_valid_reference'];
  if(!Number.isFinite(value))return {...judgement,verdict:'not_evaluable',title:'Falta la medida de profundidad de esta repetición'};
  const delta=value-calibration.threshold;
  const verdict=delta>=calibration.margin?'sufficient':delta<=-calibration.margin?'insufficient':'uncertain';
  return {...judgement,verdict,personalized:true,
    title:({sufficient:'Profundidad suficiente según tus referencias',insufficient:'Profundidad insuficiente según tus referencias',uncertain:'Cerca del límite entre tus referencias'})[verdict],
    reason:`Criterio exigente: requiere una profundidad próxima a tu referencia suficiente. ${calibration.metric==='joint_center_depth_ratio'?'Compara posiciones articulares relativas; no mide las superficies anatómicas de la IPF.':'Utiliza el índice del modelo.'} Mantén el mismo atleta y encuadre.`};
}
