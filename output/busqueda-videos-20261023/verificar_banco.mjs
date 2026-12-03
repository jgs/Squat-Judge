import { readFileSync, writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';
import { JSDOM, VirtualConsole } from 'jsdom';
const html=readFileSync(new URL('./banco-videos.html',import.meta.url),'utf8');
const errors=[];const virtualConsole=new VirtualConsole();virtualConsole.on('jsdomError',e=>errors.push(e.message));
const dom=new JSDOM(html,{url:'https://catalog.invalid/output/busqueda-videos-20261023/banco-videos.html',runScripts:'dangerously',virtualConsole,beforeParse(window){window.HTMLMediaElement.prototype.pause=function(){};window.HTMLMediaElement.prototype.play=async function(){};}});
const w=dom.window,d=w.document,$=id=>d.getElementById(id),change=id=>$(id).dispatchEvent(new w.Event('change',{bubbles:true}));const checks=[];
function check(name,fn){fn();checks.push(name);}
check('Biblioteca completa sin predicciones embebidas',()=>{const data=JSON.parse($('catalog').textContent);assert.equal(data.rows.length,data.original_count+data.derived_count);assert.equal(data.rows.filter(r=>r.synthetic).length,100);assert(!data.rows.some(r=>'predictions' in r));});
check('Fichero local enlazado mediante ruta relativa correcta',()=>assert.match($('video').src,/\/data\/datasets\/mendeley/));
check('Revisor y evidencia obligatorios',()=>{Object.defineProperty($('video'),'duration',{configurable:true,value:20});$('end').value='10';$('save').click();assert.match($('status').textContent,/Completa/);assert.equal(w.localStorage.length,0);});
check('Filtro de participantes reservados',()=>{$('view').value='reserved';change('view');assert.equal(d.querySelectorAll('#list button').length,48);assert.match($('list').textContent,/reservado/);});
check('Filtro de sintéticos independiente',()=>{$('source').value='hf_synthetic';$('view').value='synthetic';change('source');assert.equal(d.querySelectorAll('#list button').length,100);d.querySelector('#list button').click();assert.match($('scope').textContent,/sintético/);});
check('Un sintético no se guarda como profundidad humana válida',()=>{$('reviewer').value='TEST_ONLY';$('start').value='0';$('end').value='10';$('verdict').value='sufficient';$('notes').value='Comprobación automática aislada; no es una etiqueta real';$('confirmed').checked=true;$('save').click();assert.match($('status').textContent,/no se etiquetan/);assert.equal(w.localStorage.length,0);});
check('Intervalo fuera del vídeo bloqueado',()=>{$('end').value='30';$('save').click();assert.match($('status').textContent,/intervalo válido/);assert.equal(w.localStorage.length,0);});
check('Observación local marcada como pendiente, sin aprobación para entrenar',()=>{$('end').value='10';$('verdict').value='not_evaluable';$('save').click();const [r]=JSON.parse(w.localStorage.getItem('squat_video_manual_review_v1'));assert.equal(r.reviewer,'TEST_ONLY');assert.equal(r.training_approved,false);assert.equal(r.independent_review_validated,false);assert.equal(r.synthetic,true);assert.equal($('export').disabled,false);});
check('Sin errores de ejecución DOM',()=>assert.deepEqual(errors,[]));
writeFileSync(new URL('./verificacion-banco.json',import.meta.url),JSON.stringify({checks,passed:checks.length,scope:'Isolated jsdom checks; no network, media playback or real annotations. Browser file preview was not tested.'},null,2));
dom.window.close();console.log(`${checks.length} comprobaciones aprobadas. No se guardaron anotaciones reales.`);
