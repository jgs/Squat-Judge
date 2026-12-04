"""Arranque local de la aplicación React y FastAPI."""
import argparse
import socket
from pathlib import Path

import uvicorn


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000, help='Puerto local; por defecto 8000.')
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error('El puerto debe estar entre 1 y 65535.')
    if not (Path(__file__).resolve().parent / 'dist' / 'index.html').exists():
        raise SystemExit('La interfaz todavía no está compilada. Ejecute npm ci y npm run build antes de arrancar.')
    # Comprobación previa para explicar en castellano el fallo más habitual al arrancar.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        if probe.connect_ex(('127.0.0.1', args.port)) == 0:
            raise SystemExit(f'El puerto {args.port} ya está en uso: puede que la aplicación siga abierta en otra terminal. '
                             f'Ciérrela o arranque en otro puerto, por ejemplo: python iniciar.py --port {args.port + 10}')
    print(f'Abra http://127.0.0.1:{args.port} en el navegador. Para detener el servidor, pulse Ctrl+C en esta terminal.', flush=True)
    uvicorn.run('server:app', host='127.0.0.1', port=args.port)


if __name__ == '__main__':
    main()
