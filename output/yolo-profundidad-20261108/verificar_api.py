"""Real JPEGs through the actual FastAPI route, explicitly opting into candidate in this process only."""
import json
import os
import sys
from pathlib import Path

OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
os.environ['SQUAT_LIVE_DEPTH_MODEL']='yolo'
from fastapi.testclient import TestClient
from server import create_app

def main():
    prior=ROOT/'output/prueba-profundidad-20261108'
    choices=json.loads((prior/'windows.json').read_text())['requests']
    report=json.loads((OUT/'resultados.json').read_text())
    results=[]
    with TestClient(create_app()) as client:
        for case_id in ('pedro-Caso-01','pedro-Caso-05'):
            choice=next(r for r in choices if r['case_id']==case_id and r['kind']=='interval')
            assert choice['window']
            files=[('files',('frame.jpg',(ROOT/f['file']).read_bytes(),'image/jpeg')) for f in choice['window']]
            response=client.post('http://127.0.0.1/api/live/depth',files=files,data=dict(side=choice['side'],timestamps=json.dumps([f['seconds'] for f in choice['window']])))
            assert response.status_code==200,response.text
            actual=response.json();expected=next(r['result'] for r in report['pedro_rows'] if r['case_id']==case_id)
            assert actual['verdict']==expected['verdict']
            if 'score_valid_reference' in expected:
                assert abs(actual['score_valid_reference']-expected['score_valid_reference'])<1e-5
                assert actual['model_sha256']==report['model']['model_sha256']
            assert actual['competition_valid'] is None and actual['retained_frames'] is False
            assert actual['method']=='yolo_bottom_five_observations'
            results.append(dict(case_id=case_id,status_code=response.status_code,result=actual))
    (OUT/'api-candidata.json').write_text(json.dumps(dict(physical_webcam_tested=False,production_default_changed=False,results=results),indent=2),encoding='utf-8')
    print(json.dumps(results,indent=2))

if __name__=='__main__':main()
