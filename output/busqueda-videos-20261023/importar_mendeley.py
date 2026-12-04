import json,zipfile,hashlib,re,shutil
from pathlib import Path
root=Path('data/datasets/mendeley-multiview-v3-20261023');root.mkdir(parents=True,exist_ok=True)
source=Path('C:/Users/usuario/Downloads/Dataset Exercise Quality-wise.zip');archive=root/source.name
if not archive.exists():shutil.copy2(source,archive)
previous=Path('data/datasets/mendeley-multiview-20261023');rows=[]
with zipfile.ZipFile(archive) as z:
 for item in z.infolist():
  if 'squat/' not in item.filename.lower() or not item.filename.lower().endswith('.mp4'):continue
  filename=Path(item.filename).name
  m=re.fullmatch(r'subject_(\d+)_squat_(good|bad)_(front|side|diagonal)\.mp4',filename)
  if not m:raise ValueError('Unexpected squat filename '+filename)
  content=z.read(item);sha=hashlib.sha256(content).hexdigest();prior=previous/filename
  if prior.exists() and hashlib.file_digest(prior.open('rb'),'sha256').hexdigest()==sha:dest=prior;duplicate=True
  else:
   dest=root/'videos'/filename;dest.parent.mkdir(parents=True,exist_ok=True)
   if dest.exists() and dest.read_bytes()!=content:raise ValueError('Existing content differs')
   dest.write_bytes(content);duplicate=False
  rows.append(dict(file=dest.as_posix(),archive_member=item.filename,bytes=len(content),sha256=sha,crc32=f'{item.CRC:08x}',subject_id=m[1],source_form_label=m[2],view=m[3],prior_duplicate=duplicate,depth_label=None,license='CC-BY-4.0',source='https://data.mendeley.com/datasets/kgbb3yn47p/3',use='development diagnostics; general good/bad is not depth ground truth'))
(root/'manifest.json').write_text(json.dumps(rows,indent=2))
(root/'archive-integrity.json').write_text(json.dumps(dict(source='https://data.mendeley.com/public-files/datasets/kgbb3yn47p/files/2499db21-0988-42a4-b068-0e79a8a3c51a/file_downloaded',bytes=archive.stat().st_size,sha256=hashlib.file_digest(archive.open('rb'),'sha256').hexdigest(),selected_members_crc_verified=True),indent=2))
print('videos',len(rows),'new',sum(not x['prior_duplicate'] for x in rows),'subjects',len({x['subject_id'] for x in rows}),flush=True)
