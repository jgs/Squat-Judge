"""Instala lo necesario la primera vez y arranca la aplicación con un solo comando.

    python iniciar.py                 prepara el entorno si falta, compila la interfaz y abre la aplicación
    python iniciar.py --port 8010     lo mismo en otro puerto
    python iniciar.py --profundidad   añade los entornos opcionales de profundidad, postura y webcam (varios GB)
    python iniciar.py --pruebas       instala las dependencias de desarrollo y ejecuta todas las comprobaciones
    python iniciar.py --demo          arranca la demostración guiada con datos sintéticos aislados

Solo usa la biblioteca estándar, así que funciona con el Python del sistema antes de instalar nada. Cada paso se
salta si ya está hecho: la segunda vez arranca directamente. No descarga modelos ni toca el historial guardado.
"""
import argparse
import hashlib
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MIN_PYTHON, MIN_NODE = (3, 11), (22, 12)
# Carpetas y archivos cuyo cambio obliga a recompilar la interfaz.
INTERFACE_SOURCES = ('frontend', 'index.html', 'vite.config.js', 'package.json', 'package-lock.json', 'public')


class Problem(Exception):
    """Fallo que se explica a la persona en una frase, sin traza."""


def venv_python(folder):
    """Ruta del intérprete de un entorno virtual, que cambia entre Windows y el resto."""
    return ROOT / folder / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def parse_version(text):
    """«v22.12.0» o «Python 3.12.4» → (22, 12, 0). Devuelve () si no hay números."""
    digits = ''.join(c if c.isdigit() or c == '.' else ' ' for c in text).split()
    return tuple(int(part) for part in digits[0].split('.') if part) if digits else ()


def needs_build(root=None):
    """La interfaz se compila si no existe o si algún archivo fuente es más reciente que la compilación."""
    root = root or ROOT
    built = root / 'dist' / 'index.html'
    if not built.exists():
        return True
    reference = built.stat().st_mtime
    for name in INTERFACE_SOURCES:
        source = root / name
        files = [source] if source.is_file() else source.rglob('*') if source.is_dir() else []
        if any(item.is_file() and item.stat().st_mtime > reference for item in files):
            return True
    return False


def run(command, explanation):
    """Ejecuta un paso mostrando qué hace; si falla, lo dice en castellano y se detiene."""
    print(f'\n→ {explanation}', flush=True)
    try:
        subprocess.run([str(part) for part in command], cwd=ROOT, check=True)
    except FileNotFoundError as error:
        raise Problem(f'No se encuentra el programa «{command[0]}».') from error
    except subprocess.CalledProcessError as error:
        raise Problem(f'Ha fallado este paso: {explanation}. Revise el mensaje de arriba; '
                      'el apartado «Problemas típicos» del README recoge los casos habituales.') from error


def check_python():
    if sys.version_info < MIN_PYTHON:
        raise Problem(f'Hace falta Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]} o superior y este es '
                      f'{sys.version_info.major}.{sys.version_info.minor}. Instale una versión reciente desde python.org.')


def find_npm():
    """Localiza npm (npm.cmd en Windows) y comprueba la versión de Node.js."""
    node, npm = shutil.which('node'), shutil.which('npm')
    if not node or not npm:
        raise Problem('No se encuentra Node.js. Instale la versión LTS desde nodejs.org, abra una terminal nueva y repita.')
    version = parse_version(subprocess.run([node, '--version'], capture_output=True, text=True).stdout)
    if version[:2] < MIN_NODE:
        raise Problem(f'Hace falta Node.js {MIN_NODE[0]}.{MIN_NODE[1]} o superior y está instalada la '
                      f'{".".join(map(str, version)) or "desconocida"}. Actualícela desde nodejs.org.')
    return npm


def has_modules(python, modules):
    """Comprueba sin instalar nada si un intérprete ya tiene los paquetes indicados."""
    if not Path(python).is_file():
        return False
    return subprocess.run([str(python), '-c', f'import {", ".join(modules)}'], capture_output=True).returncode == 0


def fingerprint(path):
    """Huella del contenido de un archivo de dependencias, para saber si ha cambiado desde la última instalación."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def is_current(stamp, source, installed):
    """¿Lo instalado corresponde al archivo de dependencias actual?

    Cada instalación deja una marca con la huella del archivo. Si el archivo cambia (por ejemplo, tras
    actualizar el proyecto), la marca deja de coincidir y se reinstala. Una instalación anterior a este
    sistema no tiene marca: si funciona se da por buena y se marca, para no reinstalar sin motivo.
    """
    if not installed:
        return False
    if not stamp.is_file():
        mark(stamp, source)
        return True
    return stamp.read_text(encoding='utf-8').strip() == fingerprint(source)


def mark(stamp, source):
    stamp.write_text(fingerprint(source), encoding='utf-8')


def answers_as_this_app(port):
    """La dirección responde y quien responde es esta aplicación, no otro programa que ocupe el puerto."""
    try:
        # Sin proxy: una variable http_proxy del sistema desviaría también esta consulta al propio equipo.
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(f'http://127.0.0.1:{port}/', timeout=2) as response:
            return b'Atleta / Barra' in response.read(4096)
    except (OSError, ValueError):
        return False


def wait_for_server(port, timeout=60.0, pause=0.25, alive=lambda: True):
    """Espera a que la aplicación responda. Devuelve False si su proceso termina o no llega a arrancar en el plazo."""
    limit = time.monotonic() + timeout
    while time.monotonic() < limit and alive():
        if answers_as_this_app(port):
            return alive()
        time.sleep(pause)
    return False


def open_browser_when_ready(port, alive=lambda: True, path=''):
    """Abre el navegador solo cuando esta aplicación ya responde, tarde lo que tarde en arrancar."""
    if wait_for_server(port, alive=alive):
        webbrowser.open(f'http://127.0.0.1:{port}/{path}')


def install_python(python, requirements):
    """Instala primero la combinación exacta probada; si no existe para este Python, usa los intervalos."""
    install = [python, '-m', 'pip', 'install', '--disable-pip-version-check', '-r', ROOT / requirements]
    explanation = f'Instalando las dependencias de Python ({requirements}); puede tardar unos minutos'
    tested = ROOT / 'requirements-probadas.txt'
    if tested.is_file():
        try:
            run([*install, '-c', tested], explanation + (' · versiones exactas probadas' if requirements == 'requirements.txt' else ''))
            return
        except Problem:
            print('\nAviso: no se han podido instalar las versiones exactas probadas (pip lo explica arriba). '
                  'Se intenta con las versiones compatibles más recientes.', flush=True)
    run(install, explanation)


def stamp_changed(stamp, source):
    """Hay una instalación marcada y su archivo de dependencias ha cambiado desde entonces."""
    return stamp.is_file() and stamp.read_text(encoding='utf-8').strip() != fingerprint(source)


def mediapipe_ready(training, runtime):
    """MediaPipe está completo si su instalación terminó (marca) o, en instalaciones antiguas, si se puede importar."""
    if not (runtime / 'mediapipe').is_dir():
        return False
    stamp = runtime / '.instalado'
    if stamp.is_file():
        return True
    check = f'import sys; sys.path.insert(0, {str(runtime)!r}); import mediapipe; assert mediapipe.__file__'
    if subprocess.run([str(training), '-c', check], capture_output=True).returncode != 0:
        return False
    stamp.write_text('ok', encoding='utf-8')
    return True


def prepare_python(development=False):
    """Entorno principal en .venv con las dependencias de la aplicación (y las de desarrollo si se piden)."""
    python = venv_python('.venv')
    # Un entorno a medias (creación interrumpida) tiene intérprete pero no pip: se rehace entero.
    if not python.is_file() or subprocess.run([str(python), '-m', 'pip', '--version'], capture_output=True).returncode != 0:
        run([sys.executable, '-m', 'venv', '--clear', ROOT / '.venv'], 'Creando el entorno de Python en .venv (solo la primera vez)')
    wanted = ['fastapi', 'uvicorn', 'multipart', 'cv2', 'pandas', 'numpy'] + (['pytest', 'ruff', 'httpx'] if development else [])
    requirements = 'requirements-dev.txt' if development else 'requirements.txt'
    stamp = ROOT / '.venv' / f'.instalado-{requirements}'
    if not is_current(stamp, ROOT / requirements, has_modules(python, wanted)):
        install_python(python, requirements)
        mark(stamp, ROOT / requirements)
    return python


def prepare_interface(required=False):
    """Dependencias de npm y compilación de la interfaz, solo cuando hacen falta. Devuelve npm o None.

    El ZIP de entrega ya trae la interfaz compilada en dist/: en ese caso la aplicación arranca aunque
    no haya Node.js. Las comprobaciones (required=True) sí lo necesitan siempre.
    """
    lock_stamp = ROOT / 'node_modules' / '.instalado-package-lock'
    if not required and not needs_build() and not stamp_changed(lock_stamp, ROOT / 'package-lock.json'):
        return None
    try:
        npm = find_npm()
    except Problem as problem:
        if required or not (ROOT / 'dist' / 'index.html').is_file():
            raise
        print(f'\nAviso: {problem}\nSe usa la interfaz ya compilada que viene en dist/.', flush=True)
        return None
    stamp = lock_stamp
    # npm escribe node_modules/.package-lock.json al terminar: sin él, la instalación quedó a medias.
    if not is_current(stamp, ROOT / 'package-lock.json', (ROOT / 'node_modules' / '.package-lock.json').is_file()):
        run([npm, 'ci'], 'Instalando las dependencias de la interfaz (npm ci)')
        mark(stamp, ROOT / 'package-lock.json')
    if needs_build():
        run([npm, 'run', 'build'], 'Compilando la interfaz (npm run build)')
    return npm


def python_312():
    """Intérprete 3.12 para TensorFlow y MediaPipe, que no publican paquetes para versiones más nuevas."""
    candidates = [['py', '-3.12']] if os.name == 'nt' else []
    candidates += [['python3.12'], [sys.executable]]
    for candidate in candidates:
        if not shutil.which(candidate[0]) and not Path(candidate[0]).is_file():
            continue
        found = subprocess.run([*candidate, '--version'], capture_output=True, text=True)
        if found.returncode == 0 and parse_version(found.stdout + found.stderr)[:2] == (3, 12):
            return candidate
    raise Problem('Los entornos opcionales necesitan Python 3.12 además del Python principal. '
                  'Instálelo desde python.org (en Windows queda disponible como «py -3.12») y repita.')


def prepare_depth(main_python):
    """Entornos opcionales: clasificador de profundidad, MediaPipe aislado y detector de la webcam."""
    training = venv_python('.venv-training')
    if not training.is_file():
        run([*python_312(), '-m', 'venv', ROOT / '.venv-training'], 'Creando el entorno del clasificador en .venv-training')
    if not has_modules(training, ['tensorflow', 'cv2', 'sklearn']):
        run([training, '-m', 'pip', 'install', '--disable-pip-version-check', '-r', ROOT / 'requirements-training.txt'],
            'Instalando TensorFlow para el clasificador de profundidad (descarga grande)')
    # MediaPipe y TensorFlow piden versiones distintas de protobuf: MediaPipe va en una carpeta aparte que solo
    # cargan los procesos de extracción de postura.
    runtime = ROOT / 'data' / 'runtime' / 'mediapipe'
    if not mediapipe_ready(training, runtime):
        # Una instalación interrumpida deja la carpeta a medias: se borra y se repite entera.
        shutil.rmtree(runtime, ignore_errors=True)
        runtime.mkdir(parents=True, exist_ok=True)
        run([training, '-m', 'pip', 'install', '--disable-pip-version-check', '--target', runtime, '-r', ROOT / 'requirements-pose.txt'],
            'Instalando MediaPipe en data/runtime/mediapipe. El aviso de pip sobre protobuf es esperado y no afecta')
        (runtime / '.instalado').write_text('ok', encoding='utf-8')
    if not has_modules(main_python, ['ultralytics', 'torch']):
        run([main_python, '-m', 'pip', 'install', '--disable-pip-version-check', '-r', ROOT / 'requirements-webcam.txt'],
            'Instalando el detector de la webcam en directo (PyTorch; descarga grande)')
    print('\nEntornos opcionales preparados. «Evaluar sentadilla» ya puede analizar vídeos y la webcam.', flush=True)


def run_checks(python, npm):
    """Las mismas comprobaciones que describe el README, una detrás de otra."""
    steps = [([python, '-m', 'pytest', '-q'], 'Pruebas de Python'), ([python, '-m', 'ruff', 'check', '.'], 'Estilo de Python (Ruff)'),
             ([npm, 'test'], 'Pruebas de la interfaz'), ([npm, 'run', 'lint'], 'Estilo de la interfaz (ESLint)'),
             ([npm, 'run', 'build'], 'Compilación de la interfaz'), ([python, 'demo_sii.py', '--check'], 'Recorrido automático de la demostración')]
    failed = []
    for command, name in steps:
        try:
            run(command, name)
        except Problem:
            failed.append(name)
    if failed:
        raise Problem('Comprobaciones con fallos: ' + '; '.join(failed) + '.')
    print('\nTodas las comprobaciones han pasado.', flush=True)


def port_number(text):
    """Puerto válido, comprobado antes de instalar o arrancar nada."""
    if not (text.isascii() and text.isdigit()) or not 1 <= int(text) <= 65535:
        raise argparse.ArgumentTypeError('el puerto debe ser un número entre 1 y 65535.')
    return int(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--port', type=port_number, help='Puerto local; por defecto 8000 (8001 en la demostración).')
    parser.add_argument('--profundidad', action='store_true', help='Instala también los entornos opcionales de profundidad, postura y webcam.')
    parser.add_argument('--pruebas', action='store_true', help='Ejecuta todas las comprobaciones y termina, sin arrancar la aplicación.')
    parser.add_argument('--demo', action='store_true', help='Arranca la demostración guiada con datos sintéticos aislados.')
    parser.add_argument('--sin-navegador', action='store_true', help='No abre el navegador automáticamente.')
    parser.add_argument('--solo-preparar', action='store_true', help='Instala y compila, pero no arranca la aplicación.')
    args = parser.parse_args(argv)
    # Las consolas antiguas de Windows no saben escribir algunos signos; se sustituyen en vez de fallar.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            stream.reconfigure(errors='replace')
    try:
        check_python()
        # Si va a hacer falta Node.js, se comprueba antes de instalar nada de Python.
        if args.pruebas or not (ROOT / 'dist' / 'index.html').is_file():
            find_npm()
        python = prepare_python(development=args.pruebas)
        npm = prepare_interface(required=args.pruebas)
        if args.profundidad:
            prepare_depth(python)
        if args.pruebas:
            run_checks(python, npm)
            return 0
        if args.solo_preparar:
            print('\nTodo preparado. Para arrancar: python iniciar.py', flush=True)
            return 0
    except Problem as problem:
        print(f'\nNo se ha podido continuar. {problem}', file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('\nCancelado. Puede repetir el comando cuando quiera: continúa donde lo dejó.', file=sys.stderr)
        return 130
    port = args.port or (8001 if args.demo else 8000)
    command = [str(python), 'demo_sii.py' if args.demo else 'app.py', '--port', str(port)]
    print(f'\n→ Arrancando la aplicación en http://127.0.0.1:{port} · Ctrl+C para detenerla', flush=True)
    process = subprocess.Popen(command, cwd=ROOT)
    if not args.sin_navegador:
        # El navegador se abre cuando responde esta aplicación y su proceso sigue vivo: si el puerto lo ocupa
        # otro programa, el servidor se cierra con su aviso y no se abre nada.
        threading.Thread(target=open_browser_when_ready, args=(port, lambda: process.poll() is None, '?modo=demo' if args.demo else ''),
                         daemon=True).start()
    # Si alguien cierra el lanzador (no con Ctrl+C), el servidor no debe quedar vivo ocupando el puerto.
    if hasattr(signal, 'SIGTERM'):
        signal.signal(signal.SIGTERM, lambda *_: (process.terminate(), sys.exit(143)))
    try:
        return process.wait()
    except KeyboardInterrupt:
        try:
            process.wait(timeout=10)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            process.terminate()
        return 0
    finally:
        if process.poll() is None:
            process.terminate()


if __name__ == '__main__':
    sys.exit(main())
