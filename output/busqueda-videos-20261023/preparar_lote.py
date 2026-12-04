"""Catalogar descargas y preparar diagnósticos, sin crear etiquetas de profundidad."""
import csv,hashlib,json,subprocess,sys
from pathlib import Path
import cv2
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
FFMPEG=Path('C:/Users/usuario/AppData/Local/Programs/Python/Python312/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe')
MEDIA={'.mp4','.mov','.avi','.mkv'}
def info(path):
 c=cv2.VideoCapture(str(path));fps=c.get(cv2.CAP_PROP_FPS);frames=int(c.get(cv2.CAP_PROP_FRAME_COUNT));samples=[]
 try:
  for index in sorted({0,frames//2,max(0,frames-1)}):
   c.set(cv2.CAP_PROP_POS_FRAMES,index);ok,_=c.read();samples.append(dict(frame=index,decoded=ok))
 finally:c.release()
 return dict(fps=fps,frames=frames,duration=frames/fps if fps else None,decode_samples=samples)
def sha(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 rows=[]
 mroot=ROOT/'data/datasets/mendeley-multiview-v3-20261023'
 for r in json.loads((mroot/'manifest.json').read_text()):rows.append(dict(r,source_family='mendeley'))
 rroot=ROOT/'data/datasets/rehab24'; seg=list(csv.DictReader((rroot/'Segmentation.csv').open(),delimiter=';'));squat=[r for r in seg if r['exercise_id']=='6']
 for r in json.loads((rroot/'videos-squat.downloaded.json').read_text()):
  path=rroot/r['name'];pid=next(s['person_id'] for s in squat if s['video_id']==path.name.split('-')[0]);rows.append(dict(file=path.relative_to(ROOT).as_posix(),bytes=r['bytes'],sha256=r['sha256'],source_family='rehab24',subject_id=pid,source='https://zenodo.org/records/13305826',license='CC-BY-NC-4.0',depth_label=None,view='mixed_by_rep',source_annotations='general_correctness_and_rep_boundaries'))
 hroot=ROOT/'data/datasets/hf-exercise-20261023'
 for r in json.loads((hroot/'manifest.json').read_text()):
  if 'error' in r or Path(r['name']).suffix.lower() not in MEDIA:continue
  rows.append(dict(file=(hroot/r['name']).relative_to(ROOT).as_posix(),bytes=r['bytes'],sha256=r['sha256'],source_family='hf_synthetic' if r['synthetic'] else 'hf_real',synthetic=r['synthetic'],source='https://huggingface.co/datasets/RickyRiccio/Real_Time_Exercise_Recognition_Dataset',license='CC-BY-NC-SA-4.0 (repository declaration; preserve upstream provenance)',depth_label=None,view='pending_review',subject_id=None))
 for r in json.loads((ROOT/'data/datasets/mmfit-20261023/manifest.json').read_text()):rows.append(dict(r,source_family='mmfit',subject_id=None,view='pending_review'))
 # Exact hashing identifies copies, but does not prove that visually similar encodings or people differ.
 known={}
 for folder in ('data/video-review/external-2026-10-23','data/datasets/mendeley-multiview-20261023','data/datasets/rehab26'):
  for path in (ROOT/folder).rglob('*'):
   if path.suffix.lower() in MEDIA:known.setdefault(sha(path),path.relative_to(ROOT).as_posix())
 seen={};jobs=[]
 for r in rows:
  path=ROOT/r['file'];r.update(info(path));r['duplicate_of']=seen.get(r['sha256']) or known.get(r['sha256']);seen.setdefault(r['sha256'],r['file'])
  r['training_depth_eligible']=False;r['training_exclusion']='No independently reviewed depth labels; general form/action/synthetic identity is not depth truth.'
  if r['source_family']=='mendeley' and r['view']=='side' and not r['prior_duplicate']:
   jobs.append(dict(file=r['file'],source_family='mendeley',view='side',subject_id=r['subject_id'],start=0,end=(r['frames']-1)/r['fps'],segmentation='standing_proposals_need_review',source_form_label=r['source_form_label']))
  elif r['source_family']=='rehab24' and 'Camera18' in path.name:
   selected=[s for s in squat if s['video_id']==path.name.split('-')[0] and s['cam17_orientation']=='front' and int(s['extra_person_in_cam18'])<=1]
   if selected:jobs.append(dict(file=r['file'],source_family='rehab24',view='side',subject_id=r['subject_id'],start=int(selected[0]['first_frame'])/r['fps'],end=int(selected[-1]['last_frame'])/r['fps'],segmentation='publisher',repetitions=selected))
  elif r['source_family']=='hf_real' and not r['duplicate_of']:
   jobs.append(dict(file=r['file'],source_family='hf_real',view='pending_review',subject_id=None,start=0,end=min(60,(r['frames']-1)/r['fps']),segmentation='standing_proposals_need_review'))
 (OUT/'catalogo-videos.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf-8')
 mmroot=ROOT/'data/datasets/mmfit-20261023'; clips=[]
 for n in ('16','17','19','20'):
  source=mmroot/f'w{n}_rgb.mp4'; data=info(source)
  with (mmroot/f'annotations/mm-fit/w{n}/w{n}_labels.csv').open() as f:
   segments=[r for r in csv.reader(f) if r[3]=='squats']
  for index,(a,b,count,_) in enumerate(segments):
   dest=mmroot/'squat-clips'/f'w{n}-squat-set-{index+1}.mp4';dest.parent.mkdir(parents=True,exist_ok=True)
   start,end=int(a)/data['fps'],int(b)/data['fps']
   if not dest.exists():subprocess.run([str(FFMPEG),'-hide_banner','-loglevel','error','-nostdin','-n','-ss',str(start),'-i',str(source),'-t',str(end-start),'-an','-c:v','libx264','-preset','fast','-crf','18',str(dest)],check=True,timeout=180)
   row=dict(file=dest.relative_to(ROOT).as_posix(),source_family='mmfit',view='pending_review',subject_id=None,start=0,end=end-start,source_video=source.relative_to(ROOT).as_posix(),source_start=start,source_end=end,publisher_repetitions=int(count),segmentation='standing_proposals_need_review',depth_label=None)
   row['sha256']=sha(dest);clips.append(row);jobs.append(row)
 (OUT/'mmfit-clips.json').write_text(json.dumps(clips,indent=2))
 (OUT/'extraction-jobs.json').write_text(json.dumps(jobs,indent=2))
 print('catalog',len(rows),'unique_new',sum(not r['duplicate_of'] for r in rows),'jobs',len(jobs),'mmfit_clips',len(clips),flush=True)
if __name__=='__main__':main()
