"""Hito S09: conexión mínima interfaz/API, sin modelos ni persistencia."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI(title='SII · Esqueleto mínimo', docs_url=None, redoc_url=None,
              telemetry={'tracing': False, 'metrics': False, 'logs': False})  # aplicación local: sin telemetría


class Interaction(BaseModel):
    model_config = ConfigDict(extra='forbid')
    text: str = Field(min_length=1, max_length=200)


@app.get('/')
def index():
    return FileResponse(Path(__file__).with_name('index.html'))


@app.get('/api/status')
def status():
    return dict(ready=True, modules=dict(vision='pendiente', voz='pendiente', fusion='pendiente'), skeleton=True)


@app.post('/api/interaction')
def interaction(payload: Interaction):
    if not payload.text.strip():
        return dict(status='sin entrada', message='Escribe una instrucción para comprobar la conexión.')
    return dict(status='recibido', message=f'Entrada recibida: {payload.text.strip()}.',
                limitation='Esqueleto de conexión: no interpreta comandos, no analiza vídeo y no guarda datos.')


if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=8002)
