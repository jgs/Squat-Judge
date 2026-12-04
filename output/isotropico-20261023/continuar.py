"""Wait for local extraction outcomes and complete the fixed experiment plan."""

import concurrent.futures
import json
import subprocess
import time
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
PYTHON = 'C:/Users/usuario/AppData/Local/Programs/Python/Python312/python.exe'


def run(script, *args, log):
    with (OUT/log).open('w', encoding='utf-8') as stream:
        subprocess.run([PYTHON, str(OUT/script), *args], cwd=ROOT, stdout=stream, stderr=stream, check=True, timeout=2400)


def main():
    deadline = time.monotonic()+2400
    while time.monotonic() < deadline:
        try:
            records = json.loads((OUT/'extracciones.json').read_text())
        except (OSError, json.JSONDecodeError):
            records = []
        if len(records) == 181:
            break
        time.sleep(3)
    else:
        raise TimeoutError('Extraction outcomes incomplete; preserve all artifacts')
    run('preparar.py', log='preparacion.log')
    print('Paired preparation complete', flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run, 'entrenar.py', '--representation', representation, log=f'training-{representation}.log')
                   for representation in ('control', 'isotropic')]
        for future in concurrent.futures.as_completed(futures):
            future.result()
            print('Training variant complete', flush=True)
    run('comparar.py', log='comparacion.log')
    print('Fixed-model external comparison complete', flush=True)
    run('comprobar_video.py', log='integracion-video.log')
    print('Fresh video integration complete', flush=True)


if __name__ == '__main__':
    main()
