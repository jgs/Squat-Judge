"""Crea el ZIP de entrega con una lista explícita de exclusiones y, opcionalmente, lo verifica en limpio.

    python empaquetar_entrega.py            # compila la interfaz, crea el ZIP y lo verifica
    python empaquetar_entrega.py --no-build # usa dist/ tal como está
    python empaquetar_entrega.py --no-verify

El ZIP parte de lo que Git vería (se respeta .gitignore: data/, node_modules/, entornos) y añade dist/
para que la demostración arranque sin Node. Se excluyen además materiales ajenos al proyecto, el vídeo
personal y sus derivados, fotogramas de personas, registros de ejecución y conjuntos de datos descargados.
De data/ solo entran los tres clasificadores de profundidad que la aplicación carga al ejecutarse, con su
contrato; no entran los conjuntos de características, los repartos ni los modelos de investigación.
"""
import argparse
import fnmatch
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# Carpeta única dentro del ZIP, para que al descomprimir no se esparzan los archivos.
FOLDER = 'atleta-barra'
EXCLUDED = {
    'Material de otra asignatura': ['NLP_portfolio_fandi-o_anxo/*'],
    'Conjunto de datos descargado (se cita en docs/DATOS.md)': ['archive (3)/*', 'archive/*'],
    'Carpetas ocultas de herramientas': ['.c*/*'],
    'Vídeo personal y derivados': ['output/video-usuario-*'],
    'Inventarios con rutas del equipo': ['output/mantenimiento-*'],
    'Fotogramas de personas': ['output/*.jpg', 'output/*.jpeg'],
    'Registros y temporales': ['*.log', '*.pyc', '*__pycache__*', 'temp*.mp4', '*.tmp'],
}
# Clasificadores que usan la evaluación de profundidad (depth_service) y la webcam (live_depth).
MODELS = ['depth-mediapipe-v4-normalized-20261023', 'depth-bottom-v1-20261026', 'depth-yolo-bottom-v1-20261108']
SHELL = os.name == 'nt'


def models():
    names = [f'data/models/{folder}/{name}' for folder in MODELS for name in ('classifier.npz', 'classifier.contract.json')]
    missing = [name for name in names if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit('Faltan modelos de profundidad: ' + ', '.join(missing))
    return names


def candidates():
    try:
        listed = subprocess.run(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], cwd=ROOT,
                                capture_output=True, check=True).stdout.decode('utf-8').split('\0')
    except (subprocess.CalledProcessError, FileNotFoundError):
        raise SystemExit('El ZIP de entrega se genera desde un clon de Git del repositorio, que es de donde sale la lista de '
                         'archivos. Esta carpeta no lo es (por ejemplo, es una entrega ya descomprimida). '
                         'Clone el repositorio y ejecute allí `python empaquetar_entrega.py`.') from None
    files = [name for name in listed if name and (ROOT / name).is_file()]
    files += [path.relative_to(ROOT).as_posix() for path in sorted((ROOT / 'dist').rglob('*')) if path.is_file()]
    return sorted(set(files + models()))


def select(files):
    kept, dropped = [], {reason: [] for reason in EXCLUDED}
    for name in files:
        reason = next((r for r, patterns in EXCLUDED.items() if any(fnmatch.fnmatch(name, p) for p in patterns)), None)
        (dropped[reason] if reason else kept).append(name)
    return kept, dropped


def verify(archive):
    """Extrae el ZIP en una carpeta nueva y ejecuta allí las pruebas de Python y la demostración."""
    with tempfile.TemporaryDirectory(prefix='gemelo-entrega-') as folder:
        with zipfile.ZipFile(archive) as bundle:
            bundle.extractall(folder)
        folder = Path(folder) / FOLDER
        environment = {k: v for k, v in os.environ.items() if k != 'GEMELO_DATA_DIR'}
        absent = [name for name in models() if not (Path(folder) / name).is_file()]
        print(f'  modelos de profundidad: {"correcto" if not absent else "FALTAN " + ", ".join(absent)}')
        if absent:
            return False
        for label, command in (('pytest', [sys.executable, '-m', 'pytest', '-q', '--no-header', '-p', 'no:cacheprovider']),
                               ('demo_sii --check', [sys.executable, 'demo_sii.py', '--check'])):
            done = subprocess.run(command, cwd=folder, capture_output=True, text=True, encoding='utf-8', errors='replace', env=environment)
            lines = (done.stdout or done.stderr).strip().splitlines()
            print(f'  {label}: {"correcto" if done.returncode == 0 else "FALLO"} · {lines[-1] if lines else ""}')
            if done.returncode:
                print('\n'.join(lines[-25:]))
                return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--no-build', action='store_true', help='No recompila la interfaz antes de empaquetar.')
    parser.add_argument('--no-verify', action='store_true', help='No ejecuta pruebas sobre la copia extraída.')
    args = parser.parse_args()
    if not (ROOT / '.git').exists():
        raise SystemExit('El ZIP de entrega se genera desde un clon de Git del repositorio, que es de donde sale la lista de '
                         'archivos. Esta carpeta no lo es (por ejemplo, es una entrega ya descomprimida). '
                         'Clone el repositorio y ejecute allí `python empaquetar_entrega.py`.')
    if not args.no_build:
        if not shutil.which('npm'):
            raise SystemExit('No se encuentra npm. Instale Node o use --no-build con un dist/ ya compilado.')
        subprocess.run('npm run build' if SHELL else ['npm', 'run', 'build'], cwd=ROOT, check=True, shell=SHELL, stdout=subprocess.DEVNULL)
    if not (ROOT / 'dist' / 'index.html').is_file():
        raise SystemExit('Falta dist/index.html. Ejecute npm ci y npm run build.')
    kept, dropped = select(candidates())
    destination = ROOT / 'data' / 'entrega'
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination / f'atleta-barra-{datetime.now():%Y%m%d-%H%M}.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for name in kept:
            bundle.write(ROOT / name, f'{FOLDER}/{name}')
    print(f'{archive}\n{len(kept)} archivos · {archive.stat().st_size/1024/1024:.1f} MB')
    for reason, names in dropped.items():
        if names:
            print(f'  excluidos {len(names):>5} · {reason}')
    print(f'  incluidos {len(models())} archivos de los modelos de profundidad en uso')
    print('  excluido por .gitignore: resto de data/ (historiales, vídeos, conjuntos y modelos de investigación), node_modules/, entornos virtuales')
    if not args.no_verify:
        print('Verificación en una carpeta limpia:')
        if not verify(archive):
            raise SystemExit(1)


if __name__ == '__main__':
    main()
