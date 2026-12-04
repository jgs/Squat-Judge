"""Obtener las series de sentadilla de todas las sesiones MM-Fit, sin bajar sesiones completas adicionales."""
import concurrent.futures,csv,hashlib,json,subprocess
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;DATA=ROOT/'data/datasets/mmfit-20261023';FFMPEG='C:/Users/usuario/AppData/Local/Programs/Python/Python312/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe'
record=json.loads((DATA/'record.json').read_text());jobs=[]
for source in record['files']:
 name=source['key'].split('_')[0];labels=DATA/f'annotations/mm-fit/{name}/{name}_labels.csv'
 with labels.open() as stream:segments=[r for r in csv.reader(stream) if r[3]=='squats']
 for i,(a,b,count,_) in enumerate(segments):jobs.append(dict(workout=name,set_index=i+1,source=source,start=int(a)/30,end=int(b)/30,repetitions=int(count)))
def obtain(job):
 name=job['workout'];dest=DATA/'squat-clips'/f'{name}-squat-set-{job["set_index"]}.mp4';url=job['source']['links']['self'];source=DATA/job['source']['key'];input_file=str(source) if source.exists() else url
 result=dict(file=dest.relative_to(ROOT).as_posix(),source_family='mmfit',view='pending_review',subject_id=None,start=0,end=job['end']-job['start'],source_video=job['source']['key'],source_url=url,source_start=job['start'],source_end_exclusive=job['end'],source_md5_expected=job['source']['checksum'],full_source_retained=source.exists(),publisher_repetitions=job['repetitions'],segmentation='standing_proposals_need_review',depth_label=None,license='CC-BY-4.0',training_depth_eligible=False)
 try:
  if not dest.exists():
   temp=dest.with_name(dest.stem+'.partial.mp4')
   args=[FFMPEG,'-hide_banner','-loglevel','error','-nostdin','-y','-rw_timeout','45000000','-ss',str(job['start']),'-i',input_file,'-t',str(job['end']-job['start']),'-an','-c:v','libx264','-threads','2','-preset','fast','-crf','18',str(temp)]
   for attempt in range(2):
    proc=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=300)
    if proc.returncode==0:break
   if proc.returncode:raise ValueError(proc.stderr.decode(errors='replace')[-300:])
   temp.replace(dest)
  c=cv2.VideoCapture(str(dest));fps=c.get(5);frames=int(c.get(7));checks=[]
  for i in (0,frames//2,frames-1):c.set(1,i);ok,_=c.read();checks.append(dict(frame=i,decoded=ok))
  c.release()
  if not fps or abs(frames/fps-result['end'])>2/30 or not all(r['decoded'] for r in checks):raise ValueError('Duration/FPS or decoding mismatch')
  with dest.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
  result.update(sha256=sha,bytes=dest.stat().st_size,fps=fps,frames=frames,duration=frames/fps,decode_samples=checks)
 except Exception as e:result['error']=str(e)
 return result
results=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for future in concurrent.futures.as_completed([pool.submit(obtain,j) for j in jobs]):
  r=future.result();results.append(r);(OUT/'mmfit-todas-series.json').write_text(json.dumps(results,indent=2));print(len(results),len(jobs),Path(r['file']).name,'OK' if 'error' not in r else r['error'],flush=True)
print('DONE',len(results),'errors',sum('error' in r for r in results),flush=True)
