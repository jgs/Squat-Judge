"""Comparar referencias y comprobar transferencia a vídeo con el extractor local."""
import _raiz  # noqa: F401  (añade la raíz del proyecto a la ruta de importación)
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

from depth_network import load_network
from depth_training import classification_metrics
from normalized_side import prepare_normalized_side
from visible_side import prepare_visible_side

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data/datasets/rehab26'
OUT = ROOT / 'output/verificacion-2026-10-23/rehab26'


def crop_reference(row, destination):
    video = DATA / 'videos/ex6' / (row['clip'].split(':')[0] + '.mp4')
    capture = cv2.VideoCapture(str(video))
    writer, times = None, []
    try:
        capture.set(cv2.CAP_PROP_POS_FRAMES, row['first_frame'])
        for index in range(row['first_frame'], row['last_frame']+1):
            ok, frame = capture.read()
            if not ok or round(capture.get(cv2.CAP_PROP_POS_FRAMES)) != index+1:
                raise ValueError('No se pudo recuperar exactamente el intervalo anotado')
            times.append(capture.get(cv2.CAP_PROP_POS_MSEC)/1000)
            if writer is None:
                writer = cv2.VideoWriter(str(destination), cv2.VideoWriter_fourcc(*'mp4v'), 30,
                                         (frame.shape[1], frame.shape[0]))
                if not writer.isOpened():
                    raise ValueError('No se pudo crear el clip temporal de prueba')
            writer.write(frame)
        if not np.allclose(np.diff(times), 1/30, atol=1e-6, rtol=0):
            raise ValueError('La fuente no mantiene el muestreo de 30 FPS que declaran sus anotaciones')
    finally:
        capture.release()
        if writer:
            writer.release()
    return dict(source_file=str(video.relative_to(ROOT)), first_frame=row['first_frame'], last_frame=row['last_frame'],
                first_decoder_time=times[0], last_decoder_time=times[-1],
                clip_sha256=hashlib.sha256(destination.read_bytes()).hexdigest(),
                transcoded=True, purpose='Clasificación de movimiento; no validación de velocidad')


def main():
    cache = ROOT/'data/models/rehab26-v5-prepared.npz'
    with np.load(cache, allow_pickle=False) as prepared:
        metadata = json.loads(str(prepared['metadata']))
        rows = [row for row in metadata['records'] if row['split'] == 'test']
    labels = [row['label'] for row in rows]
    baseline_results = {}
    for version, folder, preparer in [('v3', 'depth-mediapipe-v3-visible-final', prepare_visible_side),
                                        ('v4', 'depth-mediapipe-v4-normalized-20261023', prepare_normalized_side)]:
        path = ROOT/'data/models'/folder/'classifier.npz'
        contract = json.loads(path.with_suffix('.contract.json').read_text(encoding='utf-8'))
        model = load_network(path, contract['architecture']['units'], 6)
        sequences = []
        for row in rows:
            name = row['clip'].split(':')[0]
            raw = np.load(DATA/'mediapipe/ex6'/(name+'_2d.npy'), allow_pickle=False)
            sequence, _ = preparer(raw[row['first_frame']:row['last_frame']+1].reshape(-1, 132))
            sequences.append(sequence)
        scores = model(np.stack(sequences), training=False).numpy()[:, 1]
        baseline_results[version] = dict(metrics=classification_metrics(labels, scores, contract['threshold']),
                                         scores=[float(score) for score in scores],
                                         scope='Transferencia de detector y de criterio: no prueba IPF')
    # Dos referencias reservadas, elegidas por orden antes de ver inferencia del vídeo.
    selections = [next(row for row in rows if row['label'] == label) for label in (1, 0)]
    local = []
    model_path = ROOT/'data/models/depth-rehab26-v5-20261023/classifier.npz'
    clips = DATA/'probe-clips'
    clips.mkdir(exist_ok=True)
    for index, row in enumerate(selections):
        clip = clips/f'holdout-{index}.mp4'
        provenance = crop_reference(row, clip)
        result_path = OUT/f'video-heldout-{index}.json'
        command = [sys.executable, str(ROOT/'evaluate_depth_video.py'), str(clip), '--model', str(model_path),
                   '--start', '0', '--end', str((row['last_frame']-row['first_frame'])/30),
                   '--target-confirmed', '--side-view', '--bottom-visible', '--output', str(result_path)]
        worker = subprocess.run(command, capture_output=True, timeout=360, cwd=ROOT)
        (OUT/f'video-heldout-{index}.log').write_bytes(worker.stdout+b'\n'+worker.stderr)
        if worker.returncode or not result_path.exists():
            raise ValueError('Fallo del análisis real de vídeo')
        result = json.loads(result_path.read_text(encoding='utf-8'))
        local.append(dict(source_clip=row['clip'], source_label=row['label'], provenance=provenance, result=result))
        print('Vídeo', index, result.get('label', result.get('reason')), flush=True)
    report = dict(scope='Comparación posterior a elegir V5; persona de prueba separada de entrenamiento/validación',
                  note='Las etiquetas son de sentadilla superficial académica, no arbitraje ni criterio IPF',
                  baselines=baseline_results, local_video_probes=local)
    (OUT/'benchmark.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({version: row['metrics'] for version, row in baseline_results.items()}), flush=True)


if __name__ == '__main__':
    main()
