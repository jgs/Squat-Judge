import {describe,it,expect} from 'vitest';
import {trackingFeedback,sessionEntry,keepSessionEntry,cancelPending,sessionExport,reviewSessionEntry,sessionComparison} from './liveSession.js';

describe('Ayuda de captura y resumen local',()=>{
  it('separa calibración, errores y abstenciones sin atribuir aciertos a casos dudosos',()=>{
    const row=(id,verdict,human_label,extra={})=>({id,rep:id,verdict,human_label,...extra});
    const summary=sessionComparison([row('a','sufficient','insufficient'),row('b','insufficient','sufficient'),
      row('c','uncertain','sufficient'),row('d','insufficient','insufficient'),row('e','sufficient','uncertain'),
      row('f','sufficient','sufficient',{calibration_reference:true}),row('g','pending',null)]);
    expect(summary).toMatchObject({calibration_excluded:1,eligible:5,reviewed:5,binary_reference:4,correct:1,false_acceptance:1,false_rejection:1,abstained:1,human_uncertain:1});
  });
  it('conserva la revisión humana al actualizar una fila y no permite revisar referencias o pendientes',()=>{
    let rows=[{id:'a',rep:1,verdict:'sufficient'},{id:'b',rep:2,verdict:'pending'},{id:'c',rep:3,verdict:'sufficient',calibration_reference:true}];
    rows=reviewSessionEntry(rows,'a','insufficient');
    expect(rows[0].review_conditions).toBe('prediction_visible');
    expect(keepSessionEntry(rows,{id:'a',rep:1,verdict:'sufficient'}).at(-1).human_label).toBe('insufficient');
    expect(reviewSessionEntry(rows,'b','sufficient')[1].human_label).toBeUndefined();
    expect(reviewSessionEntry(rows,'c','sufficient')[2].human_label).toBeUndefined();
    expect(sessionExport(rows,'start',3).entries[0].human_label).toBe('insufficient');
  });
  it('identifica articulaciones ausentes y personas múltiples sin inventar precisión',()=>{
    const points=Array.from({length:33},()=>[0,0,0,0]);
    [11,23,25,27].forEach(id=>{points[id]=[.5,.5,0,.9];});
    expect(trackingFeedback(points,'left',1).usable).toBe(true);
    points[27][3]=.1;
    expect(trackingFeedback(points,'left',1).hint).toContain('tobillo');
    expect(trackingFeedback(points,'left',2).title).toBe('Una persona por toma');
    expect(trackingFeedback([]).usable).toBe(false);
  });
  it('exporta solo campos permitidos, sin imágenes, blobs, puntos ni rutas',()=>{
    const row=sessionEntry({reference_id:'one',rep:1,verdict:'sufficient',title:'Suficiente',blob:new Blob(['private']),landmarks:[[1,2,3]],file:'C:/private.mp4'},{duration:2.789});
    const exported=sessionExport([{...row,blob:new Blob(['private']),landmarks:[1,2,3]}],'start',1);
    expect(exported.entries[0].id).toBe('one');expect(exported.entries[0].duration_seconds).toBe(2.79);
    expect(exported.contains_images).toBe(false);
    const text=JSON.stringify(exported);expect(text).not.toMatch(/blob|landmarks|private/);
  });
  it('actualiza el resultado pendiente sin duplicar y limita la retención a 50',()=>{
    let rows=[sessionEntry({reference_id:'one',rep:1,verdict:'pending',title:'Pendiente'})];
    rows=keepSessionEntry(rows,sessionEntry({reference_id:'one',rep:1,verdict:'insufficient',title:'Insuficiente'}));
    expect(rows).toHaveLength(1);expect(sessionExport(rows,'start',1).totals.insufficient).toBe(1);
    for(let i=0;i<60;i++)rows=keepSessionEntry(rows,sessionEntry({reference_id:String(i),rep:i,verdict:'uncertain'}));
    expect(rows).toHaveLength(50);expect(rows[0].id).toBe('10');
  });
  it('cierra los pendientes cancelados y conserva la política aplicada entonces',()=>{
    const entry=sessionEntry({reference_id:'one',rep:1,verdict:'pending',personalized:true},{},{metric:'depth',threshold:.1,margin:.02});
    const rows=cancelPending([entry]);expect(rows[0].verdict).toBe('not_evaluable');
    expect(rows[0].reference_policy.threshold).toBe(.1);
    expect(entry.verdict).toBe('pending');
  });
});
