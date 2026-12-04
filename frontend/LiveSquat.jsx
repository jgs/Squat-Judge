// Webcam en directo: envía fotogramas al detector local, dibuja las articulaciones, cuenta repeticiones con
// reglas geométricas (liveSquat.js) y, al acabar cada una, pide una lectura experimental de profundidad.
import {useEffect, useRef, useState} from 'react';
import {BottomSnapshot} from './BottomSnapshot.jsx';
import {request} from './utils.js';
import {initialSquat, updateSquat, calibrateStanding} from './liveSquat.js';
import {selectLiveBottom} from './liveBottom.js';
import {addDepthReference, personalDepth} from './liveDepthCalibration.js';
import LiveSessionReview,{LiveCaptureFeedback} from './LiveSessionReview.jsx';
import {trackingFeedback,sessionEntry,keepSessionEntry,cancelPending,reviewSessionEntry} from './liveSession.js';

const connections = [[11,12],[11,13],[13,15],[12,14],[14,16],[11,23],[12,24],[23,24],[23,25],[25,27],[27,29],[29,31],[24,26],[26,28],[28,30],[30,32]];

export default function LiveSquat() {
  const [running, setRunning] = useState(false);
  const [starting, setStarting] = useState(false);
  const [ready, setReady] = useState(false);
  const [error, setError] = useState('');
  const [reading, setReading] = useState({count: 0, message: 'Cámara apagada'});
  const [judgement, setJudgement] = useState(null);
  const [depthCalibration, setDepthCalibration] = useState(null);
  const [calibrationError, setCalibrationError] = useState('');
  const [entries,setEntries]=useState([]), [quality,setQuality]=useState(null), [startedAt,setStartedAt]=useState(null);
  const recentQuality=useRef([]), calibrationRef=useRef(null);
  useEffect(()=>{calibrationRef.current=depthCalibration;},[depthCalibration]);
  const video = useRef(null), canvas = useRef(null), stream = useRef(null);
  const generation = useRef(0), timer = useRef(null), pending = useRef(null), movement = useRef(initialSquat());
  const frames = useRef([]), depthRequest = useRef(null), depthSequence = useRef(0);
  const photos = useRef([]), photoTimer = useRef(null), snapshotUrl = useRef(null);
  // La captura del fondo vive solo en memoria del navegador; se libera al llegar la siguiente o al apagar.
  function dropSnapshot() {if (snapshotUrl.current) URL.revokeObjectURL(snapshotUrl.current); snapshotUrl.current = null;}

  function clearDepth() {dropSnapshot();frames.current=[];photos.current=[];depthSequence.current++;depthRequest.current?.abort();setJudgement(null);setEntries(cancelPending);}
  async function judge(window, rep, token, timing) {
    const sequence=++depthSequence.current;
    depthRequest.current?.abort();
    setEntries(cancelPending);
    const reference_id=`${token}:${sequence}`;
    function record(result){
      const calibration=calibrationRef.current;
      const shown=personalDepth(result,calibration);
      setEntries(current=>keepSessionEntry(current,sessionEntry(shown,timing,calibration)));
    }
    if(!window){const result={rep,reference_id,title:'No evaluable',verdict:'not_evaluable',reason:'No se ha conservado una vista suficiente del fondo observado. Mantén la cámara fija y la cadera visible.'};setJudgement(result);record(result);return;}
    const controller=new AbortController();depthRequest.current=controller;
    const timeout=setTimeout(()=>controller.abort(),30000);
    dropSnapshot();
    const middle=window[Math.floor(window.length/2)];
    const snapshot=middle?.blob?URL.createObjectURL(middle.blob):null;snapshotUrl.current=snapshot;
    const awaiting={rep,reference_id,snapshot,title:'Valorando el punto más bajo…',verdict:'pending'};
    setJudgement(awaiting);record(awaiting);
    try {
      const body=new FormData();window.forEach(f=>body.append('files',f.blob,'fondo.jpg'));
      body.append('timestamps',JSON.stringify(window.map(f=>f.seconds)));body.append('side',movement.current.side);
      const result=await request('/api/live/depth',{method:'POST',body,signal:controller.signal});
      if(generation.current===token && depthSequence.current===sequence){const completed={...result,rep,reference_id,snapshot};setJudgement(completed);record(completed);}
    } catch(err) {
      if(generation.current===token && depthSequence.current===sequence){const failed={rep,reference_id,snapshot,title:'No evaluable',verdict:'not_evaluable',reason:err.name==='AbortError'?'La valoración ha tardado demasiado.':err.message};setJudgement(failed);record(failed);}
    } finally {clearTimeout(timeout);}
  }

  function stop() {
    generation.current++;
    clearTimeout(timer.current); pending.current?.abort();
    clearTimeout(photoTimer.current);photos.current=[];
    depthSequence.current++;depthRequest.current?.abort();frames.current=[];
    setJudgement(current=>current?.verdict==='pending'?null:current);
    setEntries(cancelPending);
    stream.current?.getTracks().forEach(track => track.stop()); stream.current = null;
    if (video.current) video.current.srcObject = null;
    setRunning(false); setStarting(false); setReady(false);
    setReading(current => ({count: current.count, message: 'Cámara apagada'}));
  }
  useEffect(() => {
    const media = stream, requestRef = pending, timeout = timer, token = generation, depth=depthRequest, buffer=frames, pictures=photos, captureTimeout=photoTimer;
    function release() {if (snapshotUrl.current) URL.revokeObjectURL(snapshotUrl.current); snapshotUrl.current = null; token.current++; clearTimeout(timeout.current);clearTimeout(captureTimeout.current);pictures.current=[]; requestRef.current?.abort(); depth.current?.abort();buffer.current=[];media.current?.getTracks().forEach(track => track.stop()); media.current = null;}
    window.addEventListener('pagehide', release);
    return () => {window.removeEventListener('pagehide', release); release();};
  }, []);

  async function start() {
    if (starting || running) return;
    const token = ++generation.current;
    setStarting(true); setError(''); setReady(false); movement.current = initialSquat();clearDepth();setDepthCalibration(null);setCalibrationError('');
    setEntries([]);setStartedAt(new Date().toISOString());setQuality(null);recentQuality.current=[];
    try {
      if (!navigator.mediaDevices?.getUserMedia) throw new Error('La webcam necesita localhost o HTTPS y un navegador compatible.');
      const media = await navigator.mediaDevices.getUserMedia({audio:false, video:{width:{ideal:640}, height:{ideal:480}, facingMode:{ideal:'environment'}}});
      if (generation.current !== token) {media.getTracks().forEach(track=>track.stop()); return;}
      stream.current = media;
      video.current.srcObject = media;
      await video.current.play();
      if (generation.current !== token) return;
      setRunning(true); setStarting(false);
      setReading({count:0, message:'Preparando detector local…'});
      media.getVideoTracks()[0]?.addEventListener('ended', () => {if(generation.current===token)stop();}, {once:true});
      const frame = document.createElement('canvas');
      const photo = document.createElement('canvas');
      async function capturePhoto(){
        if(generation.current!==token)return;
        try {
        const camera=video.current;
        if(camera?.videoWidth && camera.videoHeight){
          const scale=Math.min(1,640/Math.max(camera.videoWidth,camera.videoHeight));
          photo.width=Math.round(camera.videoWidth*scale);photo.height=Math.round(camera.videoHeight*scale);
          photo.getContext('2d').drawImage(camera,0,0,photo.width,photo.height);
          const seconds=performance.now()/1000;
          const blob=await new Promise(resolve=>photo.toBlob(resolve,'image/jpeg',.75));
          if(generation.current!==token)return;
          if(blob){
            const next=[...photos.current,{seconds,blob}].filter(f=>seconds-f.seconds<=21).slice(-480);
            let bytes=next.reduce((n,f)=>n+f.blob.size,0);
            while(bytes>24*1024*1024 && next.length)bytes-=next.shift().blob.size;
            photos.current=next;
          }
        }
        } catch {if(generation.current===token)photos.current=[];}
        finally {if(generation.current===token)photoTimer.current=setTimeout(capturePhoto,50);}
      }
      capturePhoto();
      let failures = 0;
      async function tick() {
        if (generation.current !== token) return;
        const started = performance.now();
        try {
          const camera = video.current;
          if (!camera.videoWidth || !camera.videoHeight) {timer.current=setTimeout(tick,100); return;}
          const scale = Math.min(1,640/Math.max(camera.videoWidth,camera.videoHeight));
          frame.width=Math.round(camera.videoWidth*scale); frame.height=Math.round(camera.videoHeight*scale);
          frame.getContext('2d').drawImage(camera,0,0,frame.width,frame.height);
          const seconds = performance.now()/1000;
          const blob = await new Promise(resolve=>frame.toBlob(resolve,'image/jpeg',.75));
          if (generation.current !== token) return;
          if(!blob) throw new Error('No se pudo capturar la imagen de la cámara.');
          const body = new FormData(); body.append('file',blob,'frame.jpg');
          const controller = new AbortController(); pending.current=controller;
          const timeout = setTimeout(()=>controller.abort(),30000);
          let result;
          try {result=await request('/api/live/pose',{method:'POST',body,signal:controller.signal});}
          finally {clearTimeout(timeout);}
          if (generation.current !== token) return;
          failures=0;
          const previous=movement.current;
          const multiplePeople=result.people_detected>1;
          const trackedPoints=multiplePeople?[]:result.landmarks;
          movement.current=updateSquat(previous,trackedPoints,frame.width,frame.height,seconds);
          if(multiplePeople)movement.current.message='Varias personas · encuadra solo al atleta';
          const feedback=trackingFeedback(result.landmarks,movement.current.side,result.people_detected || 1);
          recentQuality.current=[...recentQuality.current,feedback.usable].slice(-30);
          setQuality({...feedback,samples:recentQuality.current.length,valid:recentQuality.current.filter(Boolean).length});
          frames.current=[...frames.current,{seconds,points:trackedPoints}].filter(f=>seconds-f.seconds<=21).slice(-180);
          if(movement.current.count>previous.count){
            const window=selectLiveBottom(frames.current,movement.current.side,previous.started,seconds,photos.current);
            judge(window,movement.current.count,token,{duration:seconds-previous.started});
            frames.current=frames.current.slice(-3);
            photos.current=photos.current.slice(-6);
          }
          setReading({...movement.current, latency: Math.round(performance.now()-started)});
          const output = canvas.current; output.width=frame.width; output.height=frame.height;
          const context=output.getContext('2d'); context.drawImage(frame,0,0);
          const usable=p=>p && p[3]>=.65 && p[0]>=0 && p[0]<=1 && p[1]>=0 && p[1]<=1;
          const points=result.landmarks || [];
          context.lineWidth=3; context.strokeStyle='#70e7bd';
          for(const [a,b] of connections){if(!usable(points[a])||!usable(points[b]))continue;context.beginPath();context.moveTo(points[a][0]*frame.width,points[a][1]*frame.height);context.lineTo(points[b][0]*frame.width,points[b][1]*frame.height);context.stroke();}
          points.forEach((p,index)=>{if(index<11||!usable(p))return;context.beginPath();context.fillStyle=[23,24].includes(index)?'#ffbe64':[25,26].includes(index)?'#70e7bd':'#f5faff';context.arc(p[0]*frame.width,p[1]*frame.height,4,0,Math.PI*2);context.fill();});
          setReady(true);
        } catch(err) {
          if(generation.current!==token)return;
          // Clear stale joints and cancel partial repetitions after any missing response.
          movement.current=initialSquat(movement.current.count);
          frames.current=[];
          recentQuality.current=[...recentQuality.current,false].slice(-30);
          setQuality({usable:false,title:'Seguimiento interrumpido',hint:'Espera a recuperar la conexión local.',samples:recentQuality.current.length,valid:recentQuality.current.filter(Boolean).length});
          setReady(false); setReading({count:movement.current.count,message:'Seguimiento interrumpido · recuperando…'});
          failures++;
          if(failures>=3){stop();setError(err.name==='AbortError'?'El detector no responde. Vuelve a abrir la cámara.':err.message);return;}
        }
        if(generation.current===token)timer.current=setTimeout(tick,Math.max(50,125-(performance.now()-started)));
      }
      tick();
    } catch(err) {
      if(generation.current!==token)return;
      stop();setError(err.name==='NotAllowedError'?'No se ha permitido la cámara. Revisa el permiso del navegador.':err.message || 'No se pudo abrir la cámara.');
    }
  }

  const shownJudgement=personalDepth(judgement,depthCalibration);
  function markReference(label){
    const result=addDepthReference(depthCalibration,judgement,label);
    setCalibrationError(result.error || '');
    if(result.calibration){setDepthCalibration(result.calibration);setEntries(current=>current.map(row=>row.id===judgement.reference_id?{...row,calibration_reference:true,calibration_label:label}:row));}
  }
  return <section className="card live-squat" aria-label="Detección de sentadillas por webcam">
    <div className="card-heading"><div><p className="eyebrow">WEBCAM · SEGUIMIENTO LOCAL</p><h2>Sentadillas en directo</h2></div><span className="format-tag">YOLOv8n Pose</span></div>
    <p>Colócate de perfil, con hombros, cadera, rodillas y tobillos dentro de la imagen. Empieza de pie.</p>
    <div className="video-stage live-stage">
      <video ref={video} muted playsInline hidden={ready || !running} aria-label="Webcam en directo"/>
      <canvas ref={canvas} hidden={!ready || !running} aria-label="Articulaciones detectadas en directo"/>
      {!running && <div className="video-empty"><h3>{starting?'Abriendo cámara…':'Prepara el encuadre'}</h3><p>La cámara se activa cuando pulses el botón.</p></div>}
    </div>
    <LiveCaptureFeedback quality={quality} running={running}/>
    <div className="live-readings"><div><small>Repeticiones detectadas</small><strong>{reading.count}</strong></div><div><small>Movimiento</small><strong role="status">{reading.message}</strong></div><div><small>Respuesta del equipo</small><strong>{running && ready && Number.isFinite(reading.latency) ? `${reading.latency} ms` : '—'}</strong></div></div>
    {shownJudgement && <section aria-label="Profundidad de la última repetición" role="status" className={`depth-result ${shownJudgement.verdict==='sufficient'?'result-positive':shownJudgement.verdict==='insufficient'?'result-negative':'result-review'}`}><p className="eyebrow">REPETICIÓN {shownJudgement.rep} · PROFUNDIDAD</p><h3>{shownJudgement.title}</h3><BottomSnapshot src={shownJudgement.snapshot} fileName={`punto-mas-bajo-repeticion-${shownJudgement.rep}.jpg`}/>{shownJudgement.verdict!=='pending' && <><p>{shownJudgement.reason}</p><details><summary>Cómo se valora</summary><p>El recorrido localiza el fondo. Cinco imágenes reales de ese instante se analizan con Holistic y el clasificador estático. La frecuencia de webcam difiere del entrenamiento: resultado experimental y revisable, sin certificación del intento IPF.</p>{shownJudgement.personalized && <p>La separación se ha ajustado con tus dos referencias. No es una validación independiente ni modifica los pesos del modelo.</p>}</details></>}</section>}
    <section className="live-depth-calibration" aria-label="Referencias de profundidad para esta sesión"><h3>Ajustar la profundidad a tu encuadre</h3><p>Usa como referencia suficiente la profundidad mínima que quieras aceptar y marca otra repetición claramente superficial. El criterio exigente pedirá acercarse a la referencia suficiente. Mantén fija la cámara.</p><div className="actions"><button disabled={!running || !Number.isFinite(judgement?.score_valid_reference)} onClick={()=>markReference('sufficient')}>Marcar última como suficiente</button><button disabled={!running || !Number.isFinite(judgement?.score_valid_reference)} onClick={()=>markReference('insufficient')}>Marcar última como superficial</button>{depthCalibration && <button onClick={()=>{setDepthCalibration(null);setCalibrationError('');}}>Borrar referencias</button>}</div><p role="status">{depthCalibration?.status==='conflict'?'Ajuste bloqueado: revisa o borra las referencias.':Number.isFinite(depthCalibration?.threshold)?'Criterio exigente activo. Compruébalo con nuevas repeticiones distintas de las referencias.':depthCalibration?.sufficient?'Referencia suficiente guardada en memoria. Falta una superficial.':depthCalibration?.insufficient?'Referencia superficial guardada en memoria. Falta una suficiente.':'Sin referencias: se utiliza el criterio general del modelo.'}</p>{calibrationError && <p role="alert" className="notice warning">{calibrationError}</p>}</section>
    {running && <p className="live-diagnostics">Rodilla: {Number.isFinite(reading.angle) ? `${Math.round(reading.angle)}°` : 'sin lectura'} · Referencia de pie: {Number.isFinite(reading.reference) ? `${Math.round(reading.reference)}°` : 'pendiente'}. {reading.phase === 'ascending' && Number.isFinite(reading.reference) ? `Vuelve al menos a ${Math.round(reading.reference-12)}° para cerrar la repetición.` : 'Si no aparece «De pie · listo», ponte de pie y pulsa Calibrar de pie.'}</p>}
    <div className="actions">{!running && !starting ? <button className="primary" onClick={start}>Activar webcam en directo</button> : <button onClick={stop}>{starting?'Cancelar apertura':'Detener webcam'}</button>}{running && <><button disabled={!Number.isFinite(reading.angle) || reading.angle < 135} onClick={()=>{const calibrated=calibrateStanding(movement.current);if(calibrated){movement.current=calibrated;setReading(calibrated);clearDepth();setDepthCalibration(null);setCalibrationError('');}}}>Calibrar de pie</button><button onClick={()=>{movement.current=initialSquat();clearDepth();setEntries([]);setStartedAt(new Date().toISOString());setReading({count:0,message:'Ponte de pie para comenzar'});}}>Reiniciar contador</button></>}</div>
    <LiveSessionReview entries={entries} startedAt={startedAt} count={reading.count} onReview={(id,label)=>setEntries(current=>reviewSessionEntry(current,id,label))}/>
    {error && <p role="alert" className="notice danger">{error}</p>}
    <p className="helper-note">Al terminar cada repetición aparece la estimación de profundidad del punto más bajo. Si faltan articulaciones o imágenes suficientes, se muestra «No evaluable». La valoración puede tardar unos segundos y no certifica la validez completa del intento.</p>
    <p className="depth-privacy">Sin audio. Fotogramas enviados únicamente al servidor local y descartados tras procesarlos. La cámara se cierra al salir de este modo.</p>
  </section>;
}
