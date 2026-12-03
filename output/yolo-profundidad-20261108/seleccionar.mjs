// Use precisely the application's selection logic, without ground-truth access.
import {readFileSync,writeFileSync} from 'node:fs';
import {selectLiveBottom} from '../../frontend/liveBottom.js';
const folder=new URL('./',import.meta.url);
const rows=JSON.parse(readFileSync(new URL('extracciones.json',folder),'utf8'));
if(rows.length!==181)throw Error('Incomplete extraction');
const selected=rows.map(row=>{
 const history=row.frames.map(f=>({seconds:f.seconds,points:f.people_detected===1?f.landmarks:[]}));
 const visible=side=>history.filter(f=>(side==='left'?[11,23,25]:[12,24,26]).every(i=>f.points[i]?.[3]>=.5)).length;
 const side=visible('left')>=visible('right')?'left':'right';
 const window=selectLiveBottom(history,side,row.start,row.end,row.frames);
 return {...row,frames:undefined,side,window};
});
writeFileSync(new URL('ventanas.json',folder),JSON.stringify(selected));
console.log(JSON.stringify({total:selected.length,with_window:selected.filter(r=>r.window).length}));
