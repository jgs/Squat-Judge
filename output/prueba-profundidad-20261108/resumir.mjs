import {readFileSync,writeFileSync} from 'node:fs';
import {addDepthReference,personalDepth} from '../../frontend/liveDepthCalibration.js';
const folder=new URL('./',import.meta.url);
const manifest=JSON.parse(readFileSync(new URL('manifest.json',folder),'utf8'));
const windows=JSON.parse(readFileSync(new URL('windows.json',folder),'utf8'));
const depth=JSON.parse(readFileSync(new URL('depth-api.json',folder),'utf8'));
if(!depth.complete)throw Error('Incomplete depth replay');
const byId=new Map(depth.requests.map(r=>[r.request_id,r]));
const labels=new Map(manifest.cases.map(c=>[c.case_id,c]));
const diagnostics=windows.cases.map(c=>({...labels.get(c.case_id),frames:undefined,result:byId.get(c.diagnostic_request),counter_count:c.counter_count,counter_events:c.events.map(e=>({...e,result:byId.get(e.request_id)}))}));
function metrics(rows){
 const result={n:rows.length,sufficient_labels:0,insufficient_labels:0,correct:0,false_acceptance:0,false_rejection:0,uncertain:0,not_evaluable:0};
 for(const row of rows){
  result[`${row.label}_labels`]++;
  const verdict=row.result.verdict;
  if(verdict===row.label)result.correct++;
  else if(verdict==='uncertain'||verdict==='not_evaluable')result[verdict]++;
  else if(verdict==='sufficient')result.false_acceptance++;
  else result.false_rejection++;
 }
 result.binary_answers=result.correct+result.false_acceptance+result.false_rejection;
 result.coverage=result.n?result.binary_answers/result.n:0;
 return result;
}
const calibration={};const referenceIds=new Set();
for(const [group,plan] of Object.entries(manifest.calibration_plan)){
 let state=null;const attempts=[];
 for(const label of ['sufficient','insufficient']){
  const row=diagnostics.find(r=>r.case_id===plan[label]);referenceIds.add(row.case_id);
  const judgement={...row.result,rep:row.case_id,reference_id:row.case_id};
  const attempt=addDepthReference(state,judgement,label);attempts.push({case_id:row.case_id,label,error:attempt.error || null,verdict:row.result.verdict});
  if(attempt.calibration)state=attempt.calibration;
 }
 calibration[group]={state,attempts,ready:state?.status==='ready'};
}
const rehabEvaluation=diagnostics.filter(r=>r.dataset==='rehab26_seen_test'&&!referenceIds.has(r.case_id));
const calibrated=rehabEvaluation.map(row=>({...row,result:personalDepth(row.result,calibration[row.group]?.state)}));
const pedro=diagnostics.filter(r=>r.dataset==='pedro');
const events=diagnostics.flatMap(row=>row.counter_events.map(event=>({case_id:row.case_id,dataset:row.dataset,label:row.label,result:event.result})));
const summary={scope:manifest.scope,camera_sampling:manifest.camera_sampling,
 interval_depth:{pedro:metrics(pedro),rehab37:metrics(diagnostics.filter(r=>r.dataset==='rehab26_seen_test'))},
 counter:{pedro:{intervals:pedro.length,intervals_with_count:pedro.filter(r=>r.counter_count>0).length,events:events.filter(r=>r.dataset==='pedro').length,verdicts:metrics(events.filter(r=>r.dataset==='pedro'))},
 rehab26:{intervals:37,intervals_with_count:diagnostics.filter(r=>r.dataset==='rehab26_seen_test'&&r.counter_count>0).length,events:events.filter(r=>r.dataset==='rehab26_seen_test').length,verdicts:metrics(events.filter(r=>r.dataset==='rehab26_seen_test'))},
 note:'Some annotated depth intervals omit standing context. A missing counter event is not automatically a counting error; interval depth diagnostics bypass that limitation.'},
 personalized:{reference_ids:[...referenceIds],calibration,baseline_same_evaluation_cases:metrics(rehabEvaluation),calibrated_evaluation_cases:metrics(calibrated)},
 rows:diagnostics,calibrated_rows:calibrated,
 notes:['Pedro labels are from a single supplied reviewer, not consensus or verified independent review.',
 'REHAB labels mean academic standard vs explicitly shallow, not IPF competition truth.',
 'These sources have been seen during development. No new independent accuracy is claimed.',
 'Personal references are chosen by label and chronological order before scores, per recording/camera. Four reference intervals excluded from evaluation.',
 'The physical webcam and concurrent camera/inference timing were not tested; this is prerecorded source-time replay through the actual API and unchanged JavaScript logic.']};
writeFileSync(new URL('resultados.json',folder),JSON.stringify(summary,null,2));
console.log(JSON.stringify({interval_depth:summary.interval_depth,counter:summary.counter,personalized:{baseline:summary.personalized.baseline_same_evaluation_cases,adjusted:summary.personalized.calibrated_evaluation_cases,ready_groups:Object.entries(calibration).filter(([,c])=>c.ready).map(([g])=>g)}},null,2));
