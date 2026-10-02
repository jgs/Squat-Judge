"""Arranque local de la aplicación React y FastAPI."""
from pathlib import Path

import uvicorn

if __name__ == '__main__':
    if not (Path(__file__).resolve().parent / 'dist' / 'index.html').exists():
        raise SystemExit('La interfaz todavía no está compilada. Ejecute npm ci y npm run build antes de arrancar.')
    uvicorn.run('server:app', host='127.0.0.1', port=8000)
