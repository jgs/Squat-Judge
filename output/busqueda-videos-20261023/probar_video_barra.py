import json,subprocess
from pathlib import Path
out=Path('output/busqueda-videos-20261023');r=next(r for r in json.loads((out/'catalogo-videos.json').read_text(encoding='utf-8')) if r['source_family']=='hf_real' and Path(r['file']).name=='squat_14.mp4');python='C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe'
args=[python,'evaluate_depth_video.py',r['file'],'--start','0','--end',str((r['frames']-1)/r['fps']),'--target-confirmed','--side-view','--bottom-visible','--compare-candidate','--pose-python',python,'--output',str(out/'integracion-video-nuevo-con-barra.json')]
subprocess.run(args,check=True)
