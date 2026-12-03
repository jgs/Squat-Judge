import {readFileSync,writeFileSync} from 'node:fs';
import {initialSquat,updateSquat} from '../../frontend/liveSquat.js';
const out=new URL('./',import.meta.url);
const manifest=JSON.parse(readFileSync(new URL('manifest.json',out),'utf8'));
const modes=['mp_pose_static','mp_holistic_static','mp_pose_video','yolo8n','yolo26n'];
const rows=[];
for(const mode of modes){
 const data=JSON.parse(readFileSync(new URL(`${mode}.json`,out),'utf8'));
 for(let i=0;i<manifest.cases.length;i++){
  const source=manifest.cases[i],predicted=data.cases[i];let state=initialSquat();
  for(let j=0;j<predicted.frames.length;j++){
   const frame=predicted.frames[j], image=source.frames[j];let points=frame.landmarks;
   if(!mode.startsWith('mp_')){
    points=Array.from({length:33},()=>[0,0,0,0]);
    for(const [mp,yolo] of [[11,5],[12,6],[23,11],[24,12],[25,13],[26,14],[27,15],[28,16]]){
     if(frame.landmarks[yolo])points[mp]=frame.landmarks[yolo];
    }
   }
   state=updateSquat(state,points,image.width,image.height,frame.seconds);
  }
  rows.push({mode,case_id:source.case_id,count:state.count,last_phase:state.phase,reference:state.reference,side:state.side});
 }
}
const result={scope:'Same unmodified counter and same source times. Counts are outputs, not accuracy: some clips omit standing context and no repetition boundaries were independently annotated.',rows};
writeFileSync(new URL('counter-comparison.json',out),JSON.stringify(result,null,2));
for(const mode of modes)console.log(JSON.stringify({mode,total_count:rows.filter(r=>r.mode===mode).reduce((n,r)=>n+r.count,0)}));
