import {readFileSync,writeFileSync} from 'node:fs';
import {initialSquat,updateSquat} from '../../frontend/liveSquat.js';
const folder=new URL('./',import.meta.url);
const input=JSON.parse(readFileSync(new URL('series-pose.json',folder),'utf8'));
if(!input.complete || input.rows.length!==5)throw Error('Incomplete five-series probe');
const rows=input.rows.map(row=>{
 let state=initialSquat();const events=[];
 for(const frame of row.frames){
  const previous=state;
  state=updateSquat(previous,frame.people_detected===1?frame.landmarks:[],frame.width,frame.height,frame.seconds);
  if(state.count>previous.count)events.push({start:previous.started,end:frame.seconds,bottom:state.lastBottom?.seconds});
 }
 // Match observed bottom times one-to-one inside annotated repetition intervals.
 const unmatched=new Set(row.reference.reps.map((_,i)=>i));let matched=0;
 for(const event of events){
  const candidates=[...unmatched].filter(i=>event.bottom>=row.reference.reps[i].start_sec && event.bottom<=row.reference.reps[i].end_sec);
  if(candidates.length){const i=candidates[0];unmatched.delete(i);matched++;}
 }
 return {source:row.source.file,sha256:row.source.sha256,dataset:row.source.dataset || 'GitHub frontal stress',expected:row.reference.reps.length,count:state.count,matched,missed:unmatched.size,extra:events.length-matched,events,last_phase:state.phase,
  reference_scope:'Source-author intervals, not independent count annotations. Actual unmodified counter, 10Hz source-time replay, no invented standing observations. REHAB depth-model training shares Petra, not Vasil; the counter was not fitted on these bouts.'};
});
writeFileSync(new URL('contador.json',folder),JSON.stringify({physical_webcam_tested:false,rows},null,2));
console.log(JSON.stringify(rows,null,2));
