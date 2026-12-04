// Captura del punto más bajo: la imagen se genera en el navegador y solo se guarda si la persona pulsa el enlace.

// Extrae un fotograma del vídeo local sin mover el reproductor que la persona está viendo.
export function grabVideoFrame(url, seconds, maxWidth = 960) {
  return new Promise((resolve, reject) => {
    const video = document.createElement('video');
    const timeout = setTimeout(() => reject(new Error('timeout')), 8000);
    const fail = () => {clearTimeout(timeout); reject(new Error('unreadable'));};
    video.muted = true; video.playsInline = true; video.preload = 'auto';
    video.addEventListener('error', fail, {once: true});
    video.addEventListener('loadeddata', () => {video.currentTime = Math.min(Math.max(0, seconds), Math.max(0, (video.duration || seconds) - .01));}, {once: true});
    video.addEventListener('seeked', () => {
      try {
        const scale = Math.min(1, maxWidth / (video.videoWidth || maxWidth));
        const canvas = document.createElement('canvas');
        canvas.width = Math.round(video.videoWidth * scale); canvas.height = Math.round(video.videoHeight * scale);
        if (!canvas.width || !canvas.height) throw new Error('empty');
        canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
        clearTimeout(timeout); resolve(canvas.toDataURL('image/jpeg', .9));
      } catch {fail();}
    }, {once: true});
    video.src = url;
  });
}

export function BottomSnapshot({src, seconds, fileName = 'punto-mas-bajo.jpg'}) {
  if (!src) return null;
  const moment = Number.isFinite(seconds) ? ` (${seconds.toLocaleString('es-ES', {maximumFractionDigits: 2})} s)` : '';
  return <figure className="bottom-snapshot">
    <img src={src} alt={`Captura del punto más bajo observado${moment}`}/>
    <figcaption>Captura del punto más bajo observado{moment}. Sirve para mirarlo con calma; no demuestra por sí sola que la profundidad sea válida. <a href={src} download={fileName}>Guardar captura</a></figcaption>
  </figure>;
}
