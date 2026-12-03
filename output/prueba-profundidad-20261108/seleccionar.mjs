import {readFileSync,writeFileSync} from 'node:fs';
import {initialSquat,updateSquat} from '../../frontend/liveSquat.js';
import {selectLiveBottom} from '../../frontend/liveBottom.js';
const root=new URL('./',import.meta.url);
const manifest=JSON.parse(readFileSync(new URL('manifest.json',root),'utf8'));
const replay=JSON.parse(readFileSync(new URL('pose-api.json',root),'utf8'));if(!replay.complete)throw Error('Incomplete inference');
const requests=[],cases=[];
function request(source,side,window,kind,ordinal){
 const request_id=`${source.case_id}:${kind}:${ordinal}`;
 requests.push({request_id,case_id:source.case_id,side,kind,window});return request_id;
}
for(let index=0;index<manifest.cases.length;index++){
 const source=manifest.cases[index],frames=replay.cases[index].frames;
 if(source.case_id!==replay.cases[index].case_id)throw Error('Source mismatch');
 let state=initialSquat();const history=[],events=[];
 for(let i=0;i<frames.length;i++){
  const frame=frames[i],image=source.frames[i],previous=state;
  const points=frame.people_detected>1?[]:frame.landmarks;
  state=updateSquat(previous,points,image.width,image.height,frame.seconds);
  history.push({seconds:frame.seconds,points});
  if(state.count>previous.count){
   const window=selectLiveBottom(history,state.side,previous.started,frame.seconds,source.frames);
   const request_id=request(source,state.side,window,'counter',state.count);
   events.push({request_id,seconds:frame.seconds,rep:state.count});
  }
 }
 const visible=side=>history.filter(f=>{const ids=side==='left'?[11,23,25]:[12,24,26];return f.points?.length===33&&ids.every(i=>f.points[i][3]>=.5&&f.points[i][0]>=0&&f.points[i][0]<=1&&f.points[i][1]>=0&&f.points[i][1]<=1);}).length;
 const side=visible('left')>=visible('right')?'left':'right';
 const window=selectLiveBottom(history,side,source.start,source.end,source.frames);
 const diagnostic=request(source,side,window,'interval',0);
 cases.push({case_id:source.case_id,counter_count:state.count,counter_last_phase:state.phase,events,diagnostic_request:diagnostic});
}
writeFileSync(new URL('windows.json',root),JSON.stringify({scope:'Counter events use unchanged application logic. Interval diagnostics bypass counter to isolate depth errors; side selected by visible YOLO observations, not labels.',cases,requests},null,2));
console.log(JSON.stringify({cases:cases.length,counter_events:cases.reduce((n,c)=>n+c.counter_count,0),requests:requests.length,usable_windows:requests.filter(r=>r.window).length}));
