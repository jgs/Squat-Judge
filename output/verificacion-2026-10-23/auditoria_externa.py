"""Auditoría local reproducible: no entrena ni cambia el modelo o el historial."""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import cv2
import numpy as np
from video_orientation import configure_orientation, upright_frame

DATA = ROOT / 'data/video-review/external-2026-10-23'
OUT = Path(__file__).resolve().parent / 'externa'
MODEL = ROOT / 'data/models/depth-mediapipe-v3-visible-final/classifier.npz'
PYTHON = Path('C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def thumbnail(frame, label):
    height, width = frame.shape[:2]
    scale = min(320 / width, 220 / height)
    small = cv2.resize(frame, (round(width * scale), round(height * scale)))
    tile = np.full((250, 320, 3), 245, dtype=np.uint8)
    h, w = small.shape[:2]
    tile[:h, (320-w)//2:(320-w)//2+w] = small
    cv2.putText(tile, label[:45], (4, 241), cv2.FONT_HERSHEY_SIMPLEX, .4, (0, 0, 0), 1)
    return tile


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    sources = {
        'ATG_IMG_0441.mov': 'https://github.com/RanGlad12/ATG.AI/blob/main/IMG_0441.mov',
        'squat_no_errors10.mp4': 'https://github.com/Piras2024/Motion-Mentor_Master-Thesis-Project/blob/main/demo/test_videos/squat_no_errors10.mp4',
        'squat_butt_wink10.mp4': 'https://github.com/Piras2024/Motion-Mentor_Master-Thesis-Project/blob/main/demo/test_videos/squat_butt_wink10.mp4',
        'pradnya.mp4': 'https://github.com/Pradnya1208/Squats-angle-detection-using-OpenCV-and-mediapipe_v1/blob/main/youTube_video.mp4',
        'ngo-squat-demo.mp4': 'https://github.com/NgoQuocBao1010/Exercise-Correction/blob/main/demo/squat_demo.mp4',
        'rohan-squat.mp4': 'https://github.com/rohanx01/Squat-Analysis-Model/blob/main/squat.mp4',
    }
    inventory = []
    office_tiles = []
    for path in sorted(DATA.rglob('*')):
        if path.suffix.lower() not in {'.avi', '.mp4', '.mov'}:
            continue
        row = dict(file=str(path.relative_to(DATA)), sha256=digest(path), bytes=path.stat().st_size,
                   source=sources.get(path.name, 'https://www2.informatik.uni-hamburg.de/WTM/corpora/OfficeSquat.zip'),
                   independent_depth_label=None, used_for_training=False)
        capture = cv2.VideoCapture(str(path))
        try:
            if not capture.isOpened():
                raise ValueError('No se puede abrir el vídeo')
            angle = configure_orientation(capture)
            expected = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
            step = max(1, expected//36)
            tiles, times = [], []
            middle = None
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                timestamp = capture.get(cv2.CAP_PROP_POS_MSEC)/1000
                if not np.isfinite(timestamp) or (times and timestamp <= times[-1]):
                    raise ValueError('Tiempos del decodificador no crecientes')
                index = len(times)
                times.append(timestamp)
                if index == expected//2:
                    middle = thumbnail(upright_frame(frame, angle), path.stem)
                if path.suffix != '.avi' and index % step == 0:
                    tiles.append(thumbnail(upright_frame(frame, angle), f'{timestamp:.3f} s'))
            row.update(frames=len(times), duration=times[-1], rotation=angle)
            if path.suffix == '.avi' and middle is not None:
                office_tiles.append(middle)
                row['screening'] = 'OfficeSquat: pendiente de revisión de montaje; no etiqueta IPF'
            elif tiles:
                while len(tiles) % 6:
                    tiles.append(np.full_like(tiles[0], 245))
                cv2.imwrite(str(OUT / (path.stem + '-timeline.jpg')),
                            np.vstack([np.hstack(tiles[i:i+6]) for i in range(0, len(tiles), 6)]))
        except ValueError as error:
            row['decoder_error'] = str(error)
        finally:
            capture.release()
        inventory.append(row)
        print(path.name, row.get('frames', row.get('decoder_error')), flush=True)
    for offset in range(0, len(office_tiles), 24):
        tiles = office_tiles[offset:offset+24]
        while len(tiles) % 6:
            tiles.append(np.full_like(tiles[0], 245))
        cv2.imwrite(str(OUT / f'office-screening-{offset//24+1}.jpg'),
                    np.vstack([np.hstack(tiles[i:i+6]) for i in range(0, len(tiles), 6)]))
    (OUT / 'inventario.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'{len(inventory)} vídeos inventariados; montajes guardados en {OUT}', flush=True)


def run():
    protocol_path = OUT / 'protocolo.json'
    protocol = json.loads(protocol_path.read_text(encoding='utf-8'))
    if digest(MODEL) != protocol['model_sha256']:
        raise ValueError('Modelo distinto al fijado en el protocolo.')
    for case in protocol['cases']:
        output = OUT / (case['id'] + '.json')
        if output.exists():
            raise ValueError(f'No sobrescribir un resultado existente: {output}')
        command = [str(PYTHON), str(ROOT / 'evaluate_depth_video.py'), str(DATA / case['file']),
                   '--start', str(case['start']), '--end', str(case['end']), '--output', str(output)]
        if case['eligible']:
            command += ['--target-confirmed', '--side-view', '--bottom-visible']
        started = time.perf_counter()
        completed = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=360)
        (OUT / (case['id'] + '.log')).write_bytes(completed.stdout + b'\n' + completed.stderr)
        result = json.loads(output.read_text(encoding='utf-8')) if output.exists() else {'status': 'Error de ejecución'}
        record = dict(case=case, result=result, elapsed_seconds=time.perf_counter()-started,
                      returncode=completed.returncode, protocol_sha256=digest(protocol_path), model_sha256=digest(MODEL))
        (OUT / (case['id'] + '-registro.json')).write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
        print(case['id'], result.get('label', result.get('reason', result['status'])), flush=True)
    if digest(MODEL) != protocol['model_sha256']:
        raise ValueError('El modelo cambió durante la evaluación.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare', 'run'])
    args = parser.parse_args()
    prepare() if args.action == 'prepare' else run()
