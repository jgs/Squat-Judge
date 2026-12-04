"""Previsualizaciones H.264 locales; originales y sus hashes permanecen intactos."""
import concurrent.futures,hashlib,json,subprocess
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;DATA=ROOT/'data/datasets/video-previews-20261023';DATA.mkdir(parents=True,exist_ok=True);FFMPEG='C:/Users/usuario/AppData/Local/Programs/Python/Python312/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe'
rows=[r for r in json.loads((OUT/'catalogo-videos.json').read_text(encoding='utf-8')) if Path(r['file']).suffix.lower() in ('.mov','.avi') or r.get('synthetic')]
def preview(row):
 dest=DATA/(row['sha256'][:20]+'.mp4')
 try:
  if not dest.exists():
   temp=dest.with_name(dest.stem+'.partial.mp4');proc=subprocess.run([FFMPEG,'-hide_banner','-loglevel','error','-nostdin','-y','-i',str(ROOT/row['file']),'-an','-c:v','libx264','-threads','2','-preset','fast','-crf','18','-fps_mode','passthrough','-movflags','+faststart',str(temp)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=600)
   if proc.returncode:raise ValueError(proc.stderr.decode(errors='replace')[-250:])
   temp.replace(dest)
  c=cv2.VideoCapture(str(dest));fps=c.get(5);frames=int(c.get(7));ok,_=c.read();c.release()
  if not ok or abs(frames/fps-row['duration'])>.15:raise ValueError('Preview duration mismatch')
  with dest.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
  return dict(file=row['file'],source_sha256=row['sha256'],preview_file=dest.relative_to(ROOT).as_posix(),preview_sha256=sha,preview_frames=frames,preview_fps=fps,scope='Display-only H.264 derivative, audio omitted, source unchanged. Not a new training example.')
 except Exception as e:return dict(file=row['file'],error=str(e))
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for future in concurrent.futures.as_completed([pool.submit(preview,r) for r in rows]):
  r=future.result();results.append(r);(OUT/'previsualizaciones.json').write_text(json.dumps(results,indent=2));print(len(results),len(rows),Path(r['file']).name,'OK' if 'error' not in r else r['error'],flush=True)
