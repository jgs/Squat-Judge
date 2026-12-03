// Calidad del seguimiento en directo y exportación del resumen de una sesión de webcam.
const valid=p=>Array.isArray(p) && p.length===4 && p.every(Number.isFinite) && p[3]>=.5 && p[0]>=0 && p[0]<=1 && p[1]>=0 && p[1]<=1;
export function trackingFeedback(points,side,people=1){
  if(people>1)return {usable:false,title:'Una persona por toma',hint:'Encuadra solo al atleta para mantener su seguimiento.'};
  if(!Array.isArray(points) || points.length!==33)return {usable:false,title:'Buscando al atleta',hint:'Ponte de perfil y deja el cuerpo dentro de la imagen.'};
  const sides={left:[11,23,25,27],right:[12,24,26,28]};
  const selected=sides[side]?side:(sides.left.filter(id=>valid(points[id])).length>=sides.right.filter(id=>valid(points[id])).length?'left':'right');
  const missing=sides[selected].flatMap((id,i)=>valid(points[id])?[]:[['hombro','cadera','rodilla','tobillo'][i]]);
  return missing.length?{usable:false,title:'Completa el encuadre',hint:`Muestra ${missing.join(', ')} del lado seguido.`}:{usable:true,title:'Articulaciones visibles',hint:'Mantén la cámara fija y el mismo plano lateral.'};
}

export function sessionEntry(result,timing={},calibration=null){
  // Explicit allowlist: never export blobs, JPEGs, landmark arrays or filesystem paths.
  return {id:result.reference_id,rep:result.rep,received_at:new Date().toISOString(),
    verdict:result.verdict,title:result.title,reason:result.reason || '',
    duration_seconds:Number.isFinite(timing.duration)?Math.round(timing.duration*100)/100:null,
    bottom_seconds:Number.isFinite(result.bottom_seconds)?result.bottom_seconds:null,
    method:result.personalized?'session_references':result.method || 'live_bottom',
    model_sha256:result.model_sha256 || null,experimental:true,
    reference_policy:result.personalized?{metric:calibration?.metric || null,threshold:calibration?.threshold ?? null,margin:calibration?.margin ?? null}:null};
}

export function keepSessionEntry(entries,entry){
  const prior=entries.find(row=>row.id===entry.id);
  return [...entries.filter(row=>row.id!==entry.id),{...prior,...entry,
    human_label:prior?.human_label || entry.human_label || null,
    calibration_reference:prior?.calibration_reference || entry.calibration_reference || false,
    calibration_label:prior?.calibration_label || entry.calibration_label || null}].slice(-50);
}

export function reviewSessionEntry(entries,id,label){
  if(!['','sufficient','insufficient','uncertain','not_evaluable'].includes(label))return entries;
  return entries.map(row=>row.id===id && row.verdict!=='pending' && !row.calibration_reference?{
    ...row,human_label:label || null,human_reviewed_at:new Date().toISOString(),review_conditions:'prediction_visible'}:row);
}

export function sessionComparison(entries){
  const result={calibration_excluded:0,eligible:0,reviewed:0,binary_reference:0,correct:0,false_acceptance:0,false_rejection:0,abstained:0,human_uncertain:0};
  for(const row of entries){
    if(row.calibration_reference){result.calibration_excluded++;continue;}
    if(row.verdict==='pending')continue;
    result.eligible++;
    if(!row.human_label)continue;
    result.reviewed++;
    if(!['sufficient','insufficient'].includes(row.human_label)){result.human_uncertain++;continue;}
    result.binary_reference++;
    if(!['sufficient','insufficient'].includes(row.verdict))result.abstained++;
    else if(row.verdict===row.human_label)result.correct++;
    else if(row.verdict==='sufficient')result.false_acceptance++;
    else result.false_rejection++;
  }
  return result;
}

export function cancelPending(entries){
  return entries.map(row=>row.verdict==='pending'?{...row,verdict:'not_evaluable',title:'Valoración cancelada',reason:'Se detuvo o sustituyó la valoración antes de recibir un resultado.'}:row);
}

export function sessionExport(entries,startedAt,count){
  const totals={sufficient:0,insufficient:0,uncertain:0,not_evaluable:0,pending:0};
  entries.forEach(row=>{if(Object.hasOwn(totals,row.verdict))totals[row.verdict]++;});
  return {schema:'local_webcam_review_v1',started_at:startedAt,exported_at:new Date().toISOString(),
    detected_repetitions:count,retained_results:entries.length,retention_limit:50,totals,
    comparison:sessionComparison(entries),review_conditions:'User labels entered with prediction visible; not independent or blinded validation.',
    scope:'Experimental readings recorded when received; not independently verified labels. Calibration changes do not rewrite earlier readings.',
    contains_images:false,contains_videos:false,entries:entries.map(row=>({id:row.id,rep:row.rep,received_at:row.received_at,
      verdict:row.verdict,title:row.title,reason:row.reason,duration_seconds:row.duration_seconds,bottom_seconds:row.bottom_seconds,
      method:row.method,model_sha256:row.model_sha256,experimental:true,
      calibration_reference:!!row.calibration_reference,calibration_label:row.calibration_label || null,
      human_label:row.human_label || null,human_reviewed_at:row.human_reviewed_at || null,
      review_conditions:row.human_label?'prediction_visible':null,reference_policy:row.reference_policy?{
        metric:row.reference_policy.metric,threshold:row.reference_policy.threshold,margin:row.reference_policy.margin}:null}))};
}
