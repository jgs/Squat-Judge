// Geometric movement counter, separate from the trained depth classifier.
export function initialSquat(count = 0) {
  return {count, phase: 'waiting', side: null, stable: 0, lastTime: null, lastValid: null, started: null, lowest: null, reference: null, samples: []};
}

export function kneeAngle(points, side, width, height) {
  const ids = side === 'left' ? [23, 25, 27] : [24, 26, 28];
  if (!Array.isArray(points) || points.length !== 33) return null;
  const selected = ids.map(id => points[id]);
  if (selected.some(p => !Array.isArray(p) || p.length !== 4 || !p.every(Number.isFinite) || p[3] < .5 || p[0] < 0 || p[0] > 1 || p[1] < 0 || p[1] > 1)) return null;
  const [hip, knee, ankle] = selected.map(p => [p[0] * width, p[1] * height]);
  const a = [hip[0]-knee[0], hip[1]-knee[1]], b = [ankle[0]-knee[0], ankle[1]-knee[1]];
  const length = Math.hypot(...a) * Math.hypot(...b);
  if (length < 100) return null;
  return Math.acos(Math.max(-1, Math.min(1, (a[0]*b[0]+a[1]*b[1])/length))) * 180 / Math.PI;
}

export function calibrateStanding(state) {
  if (!Number.isFinite(state.angle) || state.angle < 135 || !state.side || state.lastTime !== state.lastValid) return null;
  return {...initialSquat(state.count), side:state.side, angle:state.angle, reference:state.angle,
    phase:'standing', lastTime:state.lastTime, lastValid:state.lastValid, message:'De pie · listo'};
}

export function updateSquat(previous, points, width, height, seconds) {
  let state = {...previous};
  if (!Number.isFinite(seconds) || !(width > 0 && height > 0)) return {...initialSquat(state.count), message: 'Seguimiento no disponible'};
  if (state.lastTime != null && (seconds <= state.lastTime || seconds-state.lastTime > 1.5)) state = initialSquat(state.count);
  if (state.angle == null && state.lastValid != null && seconds-state.lastValid > .5) state = initialSquat(state.count);
  let side = state.side;
  if (!side) {
    const visibility = candidate => {
      if (kneeAngle(points, candidate, width, height) == null) return -1;
      return (candidate === 'left' ? [23,25,27] : [24,26,28]).reduce((n,id) => n+points[id][3],0);
    };
    const left = visibility('left'), right = visibility('right');
    if (Math.max(left,right) >= 0) side = left >= right ? 'left' : 'right';
  }
  const angle = side ? kneeAngle(points, side, width, height) : null;
  // Do not manufacture an observation. Brief losses pause the state; > .5 s cancels it.
  if (angle == null) return {...state, stable:0, lastTime:seconds, angle:null, samples:[], message:'Seguimiento pausado · muestra cadera, rodilla y tobillo'};
  state = {...state, side, lastTime: seconds, lastValid:seconds, angle};
  const hipY = points[side === 'left' ? 23 : 24][1];
  if (state.started != null && seconds-state.started > 20) state = {...initialSquat(state.count), side, lastTime: seconds, angle};
  if (state.phase === 'waiting') {
    state.samples = angle >= 145 ? [...state.samples,angle].slice(-3) : [];
    if (state.samples.length === 3 && Math.max(...state.samples)-Math.min(...state.samples) <= 10) {
      state = {...state, phase:'standing', reference:[...state.samples].sort((a,b)=>a-b)[1], stable:0};
    }
  } else if (state.phase === 'standing') {
    state.stable = angle < state.reference-20 ? state.stable+1 : 0;
    if (state.stable >= 2) state = {...state, phase:'descending', started:seconds, minAngle:angle, lowest:{seconds,hipY}, stable:0};
  } else {
    if (!state.lowest || hipY > state.lowest.hipY) state.lowest = {seconds, hipY};
    state.minAngle = Math.min(state.minAngle,angle);
    if (state.reference-state.minAngle >= 30 && state.phase === 'descending') state.phase='bottom';
    if (state.phase === 'bottom' && angle >= state.minAngle+15) state.phase='ascending';
    // Return to the observed standing posture, rather than an absolute 160° target.
    state.stable = angle >= state.reference-12 ? state.stable+1 : 0;
    if (state.stable >= 2) {
      const complete = state.phase === 'ascending' && seconds-state.started >= .45;
      state = {...state, phase: 'standing', stable: 0, started: null, count: state.count+(complete ? 1 : 0),
        lastBottom: complete ? state.lowest : state.lastBottom, lowest: null};
    }
  }
  return {...state, message: ({waiting:'Ponte de pie o pulsa «Calibrar de pie»', standing:'De pie · listo', descending:'Descenso', bottom:'Flexión detectada', ascending:'Subida · vuelve a la posición inicial'})[state.phase]};
}
