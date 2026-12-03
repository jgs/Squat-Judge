// Select actual neighbouring camera observations; never clone or interpolate frames.
export function selectLiveBottom(frames, side, start, end, cameraFrames = null) {
  const ids = side === 'left' ? [11,23,25] : [12,24,26];
  const rows = frames.filter(f => f.seconds >= start-.4 && f.seconds <= end);
  if (!['left','right'].includes(side)) return null;
  if(cameraFrames){
    // Pose inference can be slow. Use its deepest observed hip to select five
    // independently captured neighbouring camera images, not five slow inferences.
    const hip=side==='left'?23:24;
    const hipPositions = rows.map(({points}) => {
      const p = points?.[hip];
      if (p?.length !== 4 || !p.every(Number.isFinite) || p[3] < .5 || p[0] < 0 || p[0] > 1 || p[1] < 0 || p[1] > 1) return null;
      return p[1];
    });
    let deepest = -Infinity;
    let peaks = [];
    for (let i = 1; i < rows.length - 1; i++) {
      const heights = hipPositions.slice(i - 1, i + 2);
      const before = rows[i].seconds - rows[i - 1].seconds;
      const after = rows[i + 1].seconds - rows[i].seconds;
      if (heights.includes(null) || before <= 0 || before > 1.5 || after <= 0 || after > 1.5) continue;
      const median = heights.sort((a,b) => a - b)[1];
      if (median > deepest) { deepest = median; peaks = []; }
      if (median === deepest) peaks.push(rows[i]);
    }
    if (!peaks.length) return null;
    const peak = peaks[Math.floor(peaks.length / 2)];
    const pictures=cameraFrames.filter(f=>f.seconds>=start-.4 && f.seconds<=end);
    if(pictures.length<5)return null;
    let nearest=0;
    pictures.forEach((f,i)=>{if(Math.abs(f.seconds-peak.seconds)<Math.abs(pictures[nearest].seconds-peak.seconds))nearest=i;});
    if(nearest<2 || nearest>pictures.length-3 || Math.abs(pictures[nearest].seconds-peak.seconds)>.15)return null;
    const window=pictures.slice(nearest-2,nearest+3);
    if(window[4].seconds-window[0].seconds>.8 || window.some((f,i)=>i && (f.seconds<=window[i-1].seconds || f.seconds-window[i-1].seconds>.3)))return null;
    return window;
  }
  if(rows.length<5)return null;
  const usable = f => f.points?.length === 33 && ids.every(id => {
    const p=f.points[id];return p?.length===4 && p.every(Number.isFinite) && p[3]>=.5 && p[0]>=0 && p[0]<=1 && p[1]>=0 && p[1]<=1;
  });
  // For already sampled sequences, only the local bottom window must be continuous.
  const observed=rows.filter(usable);
  if(!observed.length)return null;
  const peakY=Math.max(...observed.map(f=>f.points[ids[1]][1]));
  let candidates=[], maximum=-Infinity;
  for(let i=2;i<rows.length-2;i++){
    const window=rows.slice(i-2,i+3);
    if(window.some(f=>!usable(f)) || window.some((f,j)=>j && (f.seconds<=window[j-1].seconds || f.seconds-window[j-1].seconds>.3)) || window[4].seconds-window[0].seconds>.8)continue;
    if(Math.abs(rows[i].points[ids[1]][1]-peakY)>1e-9)continue;
    const y=window.map(f=>f.points[ids[1]][1]).sort((a,b)=>a-b)[2];
    if(y>maximum+1e-9){maximum=y;candidates=[window];}
    else if(Math.abs(y-maximum)<=1e-9)candidates.push(window);
  }
  return candidates.length ? candidates[Math.floor(candidates.length/2)] : null;
}
