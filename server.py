"""API local del gemelo. Conserva contratos y cálculos del prototipo Python."""
import copy
import asyncio
import hashlib
import json
import os
import re
import threading
import time
from contextlib import asynccontextmanager, suppress
from datetime import date, timedelta
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

import cv2
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from calibration import add_comparison, calibration_status, measurement_report
from twin import (DEFAULT_EXERCISE, EXERCISES, VARIANTS, Store, add_set, analyse, concentric_first, decide, demo, fatigue, fit,
                  identifier, now, predict, recommend, validate, validate_reference, validation)
from video_analysis import VideoFrames
from depth_service import evaluate_clip, evaluate_lift
from bar_tracking import track_bar
from live_pose import detector as live_detector, bottom_detector, MAX_FRAME
from live_depth import evaluate_live_bottom, yolo_bottom_detector

ROOT = Path(__file__).resolve().parent
Mode = Literal['real', 'demo']
LOCK = threading.RLock()
MAX_VIDEO = 100 * 1024 * 1024
VIDEO_TTL = 30 * 60
NO_TELEMETRY = {'tracing': False, 'metrics': False, 'logs': False}
DEPTH_LOCK = threading.Lock()


class Payload(BaseModel):
    """Base de los cuerpos de petición: rechaza campos desconocidos."""
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


class Profile(Payload):
    """Perfil del atleta."""
    name: str = Field(max_length=120)
    weight: float = Field(ge=1, le=500)
    notes: str = Field(default='', max_length=5000)


class Session(Payload):
    """Sesión de entrenamiento nueva."""
    date: date
    exercise: Literal['Sentadilla', 'Press banca', 'Peso muerto'] = DEFAULT_EXERCISE
    variant: str = Field(min_length=1, max_length=60)
    context: str = Field(min_length=1, max_length=500)
    notes: str = Field(default='', max_length=5000)


class Series(Payload):
    """Serie planificada o realizada, con su procedencia."""
    session_id: str
    status: Literal['planned', 'done'] = 'done'
    load: float = Field(ge=0, le=1000)
    reps: int = Field(ge=1, le=100)
    rest: int = Field(ge=0, le=3600)
    rpe: float | None = Field(default=None, ge=1, le=10)
    rir: int | None = Field(default=None, ge=0, le=10)
    pain: bool = False
    incident: str = Field(default='', max_length=2000)
    notes: str = Field(default='', max_length=5000)
    source: Literal['manual', 'device', 'video'] = 'manual'
    device: str = Field(default='', max_length=2000)
    quality: Literal['valid', 'invalid'] = 'valid'
    velocities: list[float] = Field(default_factory=list, max_length=100)
    plan_id: str | None = None
    video_token: str | None = None
    analysis_id: str | None = None
    retain_video: bool = False


class Decision(Payload):
    """Decisión humana sobre la siguiente serie."""
    after_set: str
    model_version: str
    action: Literal['Aceptar', 'Modificar', 'Rechazar']
    load: float = Field(ge=0, le=1000)
    rest: int = Field(ge=0, le=3600)
    note: str = Field(default='', max_length=5000)


class Rules(Payload):
    """Reglas ajustables de la recomendación."""
    loss: float = Field(ge=5, le=50)
    step: Literal[2.5, 5.0]


class Point(Payload):
    """Posición de la barra anotada en un fotograma."""
    frame: int = Field(ge=0)
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    valid: bool = True


class Interval(Payload):
    """Fotogramas de inicio, punto de giro y final de una repetición."""
    start: int = Field(ge=0)
    bottom: int = Field(ge=0)
    end: int = Field(ge=0)


class Tracking(Payload):
    """Tramo y punto inicial para proponer el seguimiento de la barra."""
    start: int = Field(ge=0, strict=True)
    end: int = Field(ge=0, strict=True)
    x: float = Field(ge=0)
    y: float = Field(ge=0)


class Calibration(Payload):
    """Referencia vertical de longitud conocida para pasar de píxeles a metros."""
    y1: float = Field(ge=0)
    y2: float = Field(ge=0)
    meters: float = Field(ge=0.01, le=20)


class VideoReference(Payload):
    """Procedencia declarada de la referencia espacial y del tiempo del vídeo."""
    method: Literal['measured', 'manufacturer', 'assumed']
    description: str = Field(min_length=1, max_length=2000)
    original_timing: bool = False


class Analysis(Payload):
    """Anotación completa de un vídeo para calcular velocidades."""
    points: list[Point] = Field(max_length=18000)
    intervals: list[Interval] = Field(max_length=100)
    calibration: Calibration | None = None
    spatial_confirmed: bool = False
    invalid: bool = False
    reference: VideoReference | None = None


class Comparison(Payload):
    """Velocidades de un dispositivo de referencia emparejadas con una serie de vídeo."""
    set_id: str
    velocities: list[float] = Field(max_length=100)
    device: str = Field(max_length=2000)
    protocol: str = Field(max_length=5000)
    reference_date: date
    paired: bool
    independent: bool


def store_for(mode):
    """Almacén JSON del modo indicado, en data/ o en la carpeta que señale GEMELO_DATA_DIR."""
    return Store(Path(os.environ.get('GEMELO_DATA_DIR', ROOT / 'data')) / f'{mode}.json', mode)


def read_data(mode):
    """Lee el historial del modo; la primera vez que se abre la demostración genera sus datos sintéticos."""
    store = store_for(mode)
    data = store.read()
    shallow(data)
    if mode == 'demo' and not data['sessions']:
        data = demo()
        store.write(data)
    return data


def revision(data):
    """Huella del historial. El navegador la devuelve al guardar para detectar cambios hechos desde otra pestaña."""
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def session_for(data, session_id):
    """Sesión con ese identificador, o un error claro si ya no existe."""
    session = next((s for s in data['sessions'] if s['id'] == session_id), None)
    if not session:
        raise ValueError('Seleccione una sesión existente.')
    return session


VIDEO_KINDS = {'.mp4': 'video/mp4', '.mov': 'video/quicktime', '.avi': 'video/x-msvideo', '.webm': 'video/webm', '.mkv': 'video/x-matroska'}


def video_extension(head):
    """Formato real del vídeo según sus primeros bytes, no según el nombre con que se subió."""
    if head[:4] == b'RIFF' and head[8:12] == b'AVI ':
        return '.avi'
    if head[4:8] == b'ftyp':
        return '.mov' if head[8:12] == b'qt  ' else '.mp4'
    if head[:4] == b'\x1a\x45\xdf\xa3':
        return '.webm' if b'webm' in head[:64] else '.mkv'
    return '.mp4'


def video_response(path):
    """Devuelve un vídeo anunciando el tipo que realmente tiene."""
    with open(path, 'rb') as handle:
        extension = video_extension(handle.read(64))
    return FileResponse(path, media_type=VIDEO_KINDS[extension])


def damaged(mode):
    """El archivo del historial existe pero no se puede leer o no supera la validación."""
    try:
        # Además de leerse, debe poder enviarse al navegador: un NaN o un texto mal codificado lo impedirían.
        sendable(store_for(mode).read())
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        return True
    return False


def sendable(data):
    """Falla si el historial no puede calcular su revisión ni enviarse al navegador (texto mal codificado, anidamiento excesivo)."""
    json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    shallow(data)
    jsonable_encoder(data)


def shallow(data):
    """Falla si el historial tiene un anidamiento absurdo, antes de que agote la pila al calcular o responder."""
    # Un historial real no pasa de unos diez niveles; el tope deja mucho margen.
    pending = [(data, 0)]
    while pending:
        value, depth = pending.pop()
        if depth > 100:
            raise RecursionError('Historial con demasiados niveles anidados.')
        if isinstance(value, (dict, list)):
            pending.extend((child, depth+1) for child in (value.values() if isinstance(value, dict) else value))


def checked(data, mode, message):
    """Valida un historial recibido (importación o copia) y explica el rechazo sin culpar al historial local."""
    try:
        candidate = validate(data, mode)
    except (KeyError, TypeError, AttributeError, RecursionError) as error:
        raise ValueError(message) from error
    try:
        sendable(candidate)
    except (ValueError, TypeError, RecursionError):
        raise ValueError(message + ' Contiene texto mal codificado o valores que no se pueden guardar.') from None
    return candidate


def check_revision(request, data):
    """Rechaza la escritura (409) si el historial cambió desde que el navegador lo leyó."""
    if request.headers.get('if-match') != revision(data):
        raise HTTPException(409, 'El historial ha cambiado. Actualice los datos antes de volver a guardar; su borrador se conserva.')


def bundle(data, session_id=None):
    """Todo lo que la interfaz necesita en una sola respuesta: historial, modelo, recomendación, escenarios y validación.

    Se recalcula en cada lectura a partir del historial guardado; nada de esto se almacena aparte.
    """
    session = next((s for s in data['sessions'] if s['id'] == session_id), None)
    records = [r for r in data['sets'] if session and r['session_id'] == session['id'] and r['status'] == 'done']
    model = fit(data, session) if session else None
    latest = records[-1] if records else None
    recommendation = recommend(latest, model, data['rules'], data['mode'] == 'demo') if latest else None
    scenarios = []
    if latest:
        baseline = predict(model, latest['load'])
        for delta in (0, -2.5, -5, 2.5, 5):
            load = max(0, latest['load']+delta)
            velocity = predict(model, load)
            scenarios.append(dict(delta=delta, load=load, velocity=velocity,
                                  difference=velocity-baseline if velocity is not None and baseline is not None else None))
    dates = [date.fromisoformat(s['date'][:10]) for s in data['sessions']
             if model and any(r['session_id'] == s['id'] and r['id'] in model['training_ids'] for r in data['sets'])]
    groups = sorted({(c['device'], c['protocol']) for c in data.get('comparisons', [])})
    try:
        recalibrate = bool(data['mode'] == 'real' and dates and date.today() >= min(dates)+timedelta(weeks=4))
    except OverflowError:
        # Una fecha de sesión al final del calendario no debe impedir abrir el historial.
        recalibrate = False
    return dict(data=data, revision=revision(data), variants=VARIANTS, exercises=EXERCISES, model=model,
                recommendation=recommendation, wizard=calibration_status(data, session),
                fatigue=fatigue(latest, records[-2] if len(records) > 1 else None, data['mode'] == 'demo') if latest else [],
                validation=validation(data), measurement_groups=[dict(device=d, protocol=p, report=measurement_report(data, device=d, protocol=p)) for d, p in groups],
                recalibrate=recalibrate, scenarios=scenarios)


def expire_videos(app):
    """Cierra y olvida los vídeos de trabajo que llevan media hora sin usarse."""
    for token, video in list(app.state.videos.items()):
        if time.monotonic()-video['touched'] > VIDEO_TTL:
            video['reader'].close()
            del app.state.videos[token]


def owned_video(request, mode, token):
    """Vídeo de trabajo de este navegador y modo; otro navegador no puede verlo ni usarlo."""
    expire_videos(request.app)
    video = request.app.state.videos.get(token)
    if not video or (video['owner'], video['mode']) != (request.state.owner, mode):
        raise HTTPException(404, 'Vídeo de trabajo no disponible o caducado. Vuelva a cargarlo; las anotaciones siguen en su borrador.')
    video['touched'] = time.monotonic()
    return video


def create_app():
    """Construye la aplicación FastAPI: seguridad local, mensajes de error en castellano, rutas de la API e interfaz compilada."""
    @asynccontextmanager
    async def lifespan(app):
        async def sweep():
            while True:
                await asyncio.sleep(30)
                with LOCK:
                    expire_videos(app)
                live_detector.expire()
                bottom_detector.expire()
                yolo_bottom_detector.expire()
        sweeper = asyncio.create_task(sweep())
        try:
            yield
        finally:
            sweeper.cancel()
            with suppress(asyncio.CancelledError):
                await sweeper
            with LOCK:
                for video in app.state.videos.values():
                    video['reader'].close()
                app.state.videos.clear()
            live_detector.close()
            bottom_detector.close()
            yolo_bottom_detector.close()

    # La aplicación es local y no exporta telemetría. Se desactiva de forma explícita porque las versiones recientes de
    # FastAPI la activan solas y, con algunas versiones de opentelemetry-api, cada petición terminaba en un error 500.
    app = FastAPI(title='Gemelo digital de sentadilla', docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan, telemetry=NO_TELEMETRY)
    app.state.videos = {}

    @app.middleware('http')
    async def local_access(request, call_next):
        """Solo atiende peticiones del propio equipo y asigna a cada navegador un espacio de trabajo por cookie."""
        host = request.url.hostname
        origin = request.headers.get('origin')
        try:
            origin_host = urlparse(origin).hostname if origin else None
        except ValueError:
            # Un origen mal formado no es local: se rechaza igual que uno ajeno.
            origin_host = ''
        if host not in ('127.0.0.1', 'localhost', '::1', 'testserver') or (origin and origin_host not in ('127.0.0.1', 'localhost', '::1', 'testserver')):
            return JSONResponse({'detail': 'Esta aplicación solo admite acceso local desde este equipo.'}, status_code=403)
        owner = request.cookies.get('gemelo_workspace', '')
        new = not re.fullmatch(r'[a-f0-9]{32}', owner)
        request.state.owner = identifier() if new else owner
        response = await call_next(request)
        if new:
            response.set_cookie('gemelo_workspace', request.state.owner, httponly=True, samesite='strict')
        response.headers['Cache-Control'] = 'no-store' if request.url.path.startswith('/api') else 'no-cache'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_payload(request, error):
        """Traduce los errores de validación de formularios a una frase con los campos afectados."""
        labels = {'load': 'carga', 'reps': 'repeticiones', 'rest': 'descanso', 'weight': 'masa corporal', 'name': 'nombre',
                  'session_id': 'sesión', 'date': 'fecha', 'variant': 'variante', 'exercise': 'ejercicio', 'context': 'grupo comparable',
                  'source': 'procedencia', 'quality': 'calidad', 'velocities': 'velocidades', 'mode': 'modo',
                  'frame': 'fotograma', 'points': 'puntos', 'intervals': 'intervalos', 'calibration': 'calibración', 'meters': 'longitud'}
        fields = ', '.join(labels.get(str(e['loc'][-1]), 'campo del formulario') for e in error.errors())
        return JSONResponse({'detail': f'Entradas incompletas, fuera de rango o no válidas: {fields}. Revise el formulario.'}, status_code=422)

    @app.exception_handler(ValueError)
    async def invalid_data(request, error):
        """Devuelve como 422 los errores de datos, con el mensaje en castellano que los explica."""
        if isinstance(error, (json.JSONDecodeError, UnicodeError)) or 'JSON compliant' in str(error) or 'integer string conversion' in str(error):
            # El texto del analizador llega en inglés y no ayuda a recuperar el archivo.
            return JSONResponse({'detail': 'El historial local está dañado o no es un JSON válido. Puede recuperarlo aquí mismo desde una exportación anterior; el archivo dañado se conserva aparte.'}, status_code=422)
        return JSONResponse({'detail': str(error)}, status_code=422)

    @app.exception_handler(OSError)
    async def storage_error(request, error):
        """Fallo de disco al leer o guardar: se avisa sin detalles internos."""
        return JSONResponse({'detail': 'No se pudo leer o guardar el archivo local. Conserve sus datos y revise los permisos del directorio.'}, status_code=500)

    @app.exception_handler(KeyError)
    @app.exception_handler(TypeError)
    @app.exception_handler(AttributeError)
    @app.exception_handler(RecursionError)
    async def incomplete_data(request, error):
        """Historial con campos ausentes o de tipo inesperado."""
        return JSONResponse({'detail': 'Datos incompletos o incompatibles. Conserve el historial antes de repararlo.'}, status_code=422)

    @app.get('/api/{mode}/state')
    def state(mode: Mode, session_id: str | None = None):
        """Estado completo para pintar la interfaz."""
        with LOCK:
            return bundle(read_data(mode), session_id)

    @app.put('/api/{mode}/profile')
    def profile(mode: Mode, payload: Profile, request: Request):
        """Guarda el perfil del atleta."""
        with LOCK:
            data = read_data(mode)
            check_revision(request, data)
            data['athlete'] = payload.model_dump()
            store_for(mode).write(data)
            return {'saved': True}

    @app.post('/api/{mode}/sessions')
    def sessions(mode: Mode, payload: Session, request: Request):
        """Crea una sesión tras comprobar ejercicio, variante y contexto."""
        with LOCK:
            data = read_data(mode)
            check_revision(request, data)
            if not payload.context.strip():
                raise ValueError('Indique un grupo de técnica y equipamiento comparable.')
            if not date(2000, 1, 1) <= payload.date <= date.today() + timedelta(days=366):
                raise ValueError('Fecha de sesión fuera de rango: se admite desde el año 2000 hasta un año por delante.')
            if payload.variant not in EXERCISES[payload.exercise]:
                raise ValueError(f'Variante no disponible para {payload.exercise.lower()}. Elija una de la lista.')
            session = dict(id=identifier(), **payload.model_dump(mode='json'))
            session['context'] = session['context'].strip()
            data['sessions'].append(session)
            store_for(mode).write(data)
            return session

    @app.put('/api/{mode}/rules')
    def rules(mode: Mode, payload: Rules, request: Request):
        """Guarda las reglas; el cambio máximo de carga queda fijo en 5 kg."""
        with LOCK:
            data = read_data(mode)
            check_revision(request, data)
            data['rules'] = dict(**payload.model_dump(), max_change=5.0)
            store_for(mode).write(data)
            return {'saved': True}

    @app.post('/api/{mode}/sets')
    def sets(mode: Mode, payload: Series, request: Request):
        """Registra una serie.

        Si procede de vídeo, exige que la medición revisada sea de ese mismo vídeo y no se haya usado ya. Al
        guardar una serie realizada se enlaza con la decisión anterior y se reajusta el modelo.
        """
        with LOCK:
            data = read_data(mode)
            check_revision(request, data)
            session = session_for(data, payload.session_id)
            record = payload.model_dump(exclude={'video_token', 'analysis_id', 'retain_video'})
            record.update(id=identifier(), created=now(), evidence=None)
            video = owned_video(request, mode, payload.video_token) if payload.video_token else None
            if video and video['session_id'] != session['id']:
                raise ValueError('El vídeo pertenece a otra sesión.')
            if payload.source == 'video':
                if not video or video.get('used_for_set') or payload.analysis_id != video.get('analysis_id') or not video.get('evidence'):
                    raise ValueError('Revise y confirme el vídeo antes de registrar esta serie; no reutilice la medición de otra serie.')
                record['evidence'] = copy.deepcopy(video['evidence'])
                record['velocities'] = record['evidence']['result']['velocities']
            if record['velocities'] and len(record['velocities']) != payload.reps:
                raise ValueError('El número de velocidades debe coincidir con las repeticiones realizadas.')
            if payload.status == 'planned' and record['velocities']:
                raise ValueError('Una serie planificada todavía no tiene velocidades. Guárdela sin ellas y regístrela como realizada cuando la haga.')
            if payload.source == 'manual' and payload.velocities:
                raise ValueError('No se aceptan velocidades sin procedencia medida.')
            if payload.source == 'device' and payload.status == 'done' and not record['velocities']:
                raise ValueError('Una serie medida con un dispositivo necesita sus velocidades. Si no las tiene, elija «Sin medición».')
            if payload.source == 'device' and not payload.device.strip():
                raise ValueError('Identifique el dispositivo y protocolo de medición.')
            if mode == 'demo':
                record['source'] = 'synthetic'
            if payload.plan_id:
                plan = next((r for r in data['sets'] if r['id'] == payload.plan_id and r['session_id'] == session['id'] and r['status'] == 'planned' and not r.get('completed_by')), None)
                if not plan:
                    raise ValueError('La planificación seleccionada ya no está disponible.')
                if payload.status == 'done':
                    plan['completed_by'] = record['id']
            add_set(data, record)
            if payload.status == 'done':
                data['models'].append(fit(data, session))
            validate(data, mode)
            if payload.retain_video:
                if not video:
                    raise ValueError('Cargue un vídeo antes de solicitar su conservación.')
                folder = store_for(mode).path.parent / 'videos' / mode
                folder.mkdir(parents=True, exist_ok=True)
                content = video['reader'].path.read_bytes()
                (folder / f"{video['hash']}{video_extension(content[:64])}").write_bytes(content)
                record['video_hash'] = video['hash']
            store_for(mode).write(data)
            if video and payload.source == 'video' and payload.status == 'done':
                video['used_for_set'] = record['id']
            return record

    @app.post('/api/{mode}/decisions')
    def decisions(mode: Mode, payload: Decision, request: Request):
        """Registra la decisión sobre la siguiente serie; solo antes de realizarla y con el modelo vigente."""
        with LOCK:
            data = read_data(mode)
            check_revision(request, data)
            record = next((r for r in data['sets'] if r['id'] == payload.after_set and r['status'] == 'done'), None)
            if not record:
                raise ValueError('Seleccione una serie realizada.')
            completed = [r for r in data['sets'] if r['session_id'] == record['session_id'] and r['status'] == 'done']
            if completed[-1]['id'] != record['id']:
                raise ValueError('Solo se registra la decisión antes de la siguiente serie; no se reconstruye retrospectivamente.')
            model = fit(data, session_for(data, record['session_id']))
            if payload.model_version != model['version']:
                raise HTTPException(409, 'El modelo ha cambiado. Revise la recomendación actual.')
            rec = recommend(record, model, data['rules'], mode == 'demo')
            if payload.action == 'Aceptar' and (rec['load'] is None or (payload.load, payload.rest) != (rec['load'], rec['rest'])):
                raise ValueError('Para aceptar debe aplicar la propuesta disponible. Seleccione Modificar o Rechazar para registrar otra decisión.')
            decision = decide(data, record, rec, payload.action, payload.load, payload.rest, payload.note)
            data['models'].append(model)
            store_for(mode).write(data)
            return decision

    @app.post('/api/{mode}/comparisons')
    def comparisons(mode: Mode, payload: Comparison, request: Request):
        """Guarda una comparación entre el vídeo y un dispositivo de referencia."""
        with LOCK:
            data = read_data(mode)
            check_revision(request, data)
            record = next((r for r in data['sets'] if r['id'] == payload.set_id), None)
            if not record:
                raise ValueError('Serie no encontrada.')
            result = add_comparison(data, record, payload.velocities, payload.device, payload.protocol,
                                    payload.reference_date.isoformat(), payload.paired, payload.independent)
            store_for(mode).write(data)
            return result

    @app.get('/api/{mode}/export')
    def export(mode: Mode):
        """Descarga el historial del modo como JSON (sin vídeos)."""
        with LOCK:
            return Response(json.dumps(read_data(mode), ensure_ascii=False, allow_nan=False, indent=2),
                            media_type='application/json', headers={'Content-Disposition': f'attachment; filename="gemelo-{mode}.json"'})

    @app.get('/api/{mode}/recover')
    def recovery_status(mode: Mode):
        """Indica si el historial guardado no se puede leer y, por tanto, procede recuperarlo desde una copia."""
        with LOCK:
            return {'damaged': damaged(mode)}

    @app.post('/api/{mode}/recover')
    def recover(mode: Mode, payload: dict):
        """Sustituye un historial ilegible por una copia válida. El archivo dañado se aparta, no se borra."""
        if payload.get('confirmed') is not True or not isinstance(payload.get('data'), dict):
            raise ValueError('Revise la copia y confirme que quiere recuperar el historial desde ella.')
        with LOCK:
            if not damaged(mode):
                raise HTTPException(409, 'El historial actual se lee correctamente. Use la importación de «Historial y validación».')
            candidate = checked(payload['data'], mode, 'La copia está incompleta o es incompatible.')
            store = store_for(mode)
            aside = store.path.with_name(f'{mode}-danado-{identifier()}.json')
            os.replace(store.path, aside)
            try:
                store.write(candidate)
            except Exception:
                os.replace(aside, store.path)
                raise
            return {'saved': True, 'damaged_copy': aside.name}

    @app.post('/api/{mode}/import')
    def import_data(mode: Mode, request: Request, payload: dict):
        """Sustituye el historial por uno importado y validado, dejando antes una copia del actual."""
        if payload.get('confirmed') is not True or not isinstance(payload.get('data'), dict):
            raise ValueError('Revise el archivo y confirme la sustitución del historial de este modo.')
        with LOCK:
            data = read_data(mode)
            check_revision(request, data)
            candidate = checked(payload['data'], mode, 'Historial incompleto o incompatible.')
            store = store_for(mode)
            backup = store.path.with_name(f'{mode}-copia-{identifier()}.json')
            Store(backup, mode).write(data)
            store.write(candidate)
            return {'saved': True, 'backup': backup.name}

    @app.post('/api/{mode}/videos')
    def upload_video(mode: Mode, request: Request, file: UploadFile = File(...), session_id: str = Form(...)):
        """Carga un vídeo de trabajo en memoria temporal (máximo 100 MB y dos por navegador)."""
        content = file.file.read(MAX_VIDEO+1)
        file.file.close()
        if len(content) > MAX_VIDEO:
            raise HTTPException(413, 'El límite local es 100 MB por vídeo.')
        with LOCK:
            session_for(read_data(mode), session_id)
            expire_videos(app)
            existing = [(token, v) for token, v in app.state.videos.items() if v['owner'] == request.state.owner]
            if len(existing) >= 2:
                raise HTTPException(409, 'Libere un vídeo de trabajo antes de cargar otro. Máximo dos por navegador.')
            reader = VideoFrames(content)
            try:
                height, width = reader.frame(0).shape[:2]
            except Exception:
                reader.close()
                raise
            token = identifier()
            video = dict(reader=reader, owner=request.state.owner, mode=mode, session_id=session_id,
                         touched=time.monotonic(), hash=hashlib.sha256(content).hexdigest(), name=Path(file.filename or 'Vídeo').name,
                         width=width, height=height, evidence=None, analysis_id=None)
            app.state.videos[token] = video
            return dict(token=token, hash=video['hash'], name=video['name'], times=reader.times, width=width, height=height)

    @app.get('/api/{mode}/videos/{token}/frame/{index}')
    def frame(mode: Mode, token: str, index: int, request: Request):
        """Fotograma del vídeo de trabajo como JPEG."""
        with LOCK:
            video = owned_video(request, mode, token)
            image = video['reader'].frame(index)
            ok, encoded = cv2.imencode('.jpg', image)
            if not ok:
                raise ValueError('No se puede mostrar el fotograma.')
            return Response(encoded.tobytes(), media_type='image/jpeg')

    @app.get('/api/{mode}/videos/{token}/media')
    def media(mode: Mode, token: str, request: Request):
        """Vídeo de trabajo completo, para reproducirlo en el navegador."""
        with LOCK:
            video = owned_video(request, mode, token)
            return video_response(video['reader'].path)

    @app.delete('/api/{mode}/videos/{token}')
    def release(mode: Mode, token: str, request: Request):
        """Libera un vídeo de trabajo."""
        with LOCK:
            video = owned_video(request, mode, token)
            video['reader'].close()
            del app.state.videos[token]
            return {'released': True}

    @app.post('/api/{mode}/videos/{token}/analysis')
    def analysis(mode: Mode, token: str, payload: Analysis, request: Request):
        """Calcula las velocidades a partir de la anotación revisada y deja la medición lista para registrar la serie."""
        with LOCK:
            video = owned_video(request, mode, token)
            if video.get('used_for_set'):
                raise ValueError('Este vídeo ya se ha registrado. Cargue el de la siguiente serie.')
            # Una revisión nueva invalida siempre la confirmación anterior, incluso si falla.
            video.update(evidence=None, analysis_id=None)
            if payload.invalid or not payload.spatial_confirmed:
                raise ValueError('Vídeo inválido o referencia sin confirmar: no hay resultados en m/s.')
            reference = payload.reference.model_dump() if payload.reference else None
            validate_reference(reference)
            points = []
            for point in payload.points:
                if point.frame >= len(video['reader'].times) or point.x >= video['width'] or point.y >= video['height']:
                    raise ValueError('Anotación fuera del vídeo.')
                points.append(dict(**point.model_dump(), time=video['reader'].times[point.frame]))
            if len({p['frame'] for p in points}) != len(points):
                raise ValueError('Hay puntos duplicados para un mismo fotograma.')
            calibration = payload.calibration.model_dump() if payload.calibration else None
            if calibration and max(calibration['y1'], calibration['y2']) >= video['height']:
                raise ValueError('Referencia fuera del fotograma.')
            intervals = [i.model_dump() for i in payload.intervals]
            # El orden de fases lo fija el ejercicio de la sesión del vídeo, no el cliente.
            lifts_first = concentric_first(session_for(read_data(mode), video['session_id']))
            result = analyse(points, intervals, calibration, True, lifts_first)
            if any(v > 5 for v in result['velocities']):
                raise ValueError('La medición da más de 5 m/s en alguna repetición, que no es plausible. Revise la longitud de la referencia y sus dos extremos.')
            analysis_id = identifier() if all(r['valid'] for r in result['rows']) else None
            evidence = dict(video_hash=video['hash'], created=now(), timing='OpenCV POS_MSEC: marcas reales del decodificador',
                            points=points, intervals=intervals, calibration=calibration, result=result)
            if lifts_first:
                evidence['movement'] = 'concentric_first'
            if reference is not None:
                evidence['reference'] = reference
            if analysis_id:
                video.update(evidence=evidence, analysis_id=analysis_id)
            return dict(result=result, evidence=evidence, analysis_id=analysis_id)

    @app.post('/api/{mode}/videos/{token}/tracking')
    def tracking(mode: Mode, token: str, payload: Tracking, request: Request):
        """Propone el recorrido de la barra entre dos fotogramas a partir de un punto marcado; la persona lo revisa."""
        with LOCK:
            video = owned_video(request, mode, token)
            if video.get('used_for_set'):
                raise ValueError('Este vídeo ya se ha registrado. Cargue el de la siguiente serie.')
            return track_bar(video['reader'], payload.start, payload.end, payload.x, payload.y)

    @app.get('/api/{mode}/sets/{set_id}/video')
    def saved_video(mode: Mode, set_id: str):
        """Vídeo que la persona eligió conservar junto a una serie."""
        with LOCK:
            record = next((r for r in read_data(mode)['sets'] if r['id'] == set_id), None)
            if not record or not re.fullmatch(r'[a-f0-9]{64}', record.get('video_hash', '')):
                raise HTTPException(404, 'Esta serie no tiene un vídeo conservado localmente.')
            folder = store_for(mode).path.parent / 'videos' / mode
            # Los vídeos guardados por versiones anteriores llevan siempre .mp4; los nuevos, su extensión real.
            path = next((folder / f"{record['video_hash']}{extension}" for extension in VIDEO_KINDS
                         if (folder / f"{record['video_hash']}{extension}").exists()), None)
            if not path:
                raise HTTPException(404, 'El vídeo no está disponible en este equipo. El historial conserva sus anotaciones.')
            return video_response(path)

    @app.post('/api/live/depth')
    def live_depth(files: list[UploadFile] = File(...), timestamps: str = Form(...), side: str = Form(...)):
        """Lectura experimental de profundidad a partir de cinco imágenes del fondo de una repetición de la webcam."""
        try:
            if len(files) != 5:
                raise ValueError('Seleccione cinco fotogramas del fondo.')
            images = [file.file.read(MAX_FRAME + 1) for file in files]
            try:
                times = json.loads(timestamps)
            except (ValueError, TypeError, RecursionError) as error:
                raise ValueError('Tiempos del fondo no válidos.') from error
            if not isinstance(times, list):
                raise ValueError('Tiempos del fondo no válidos.')
            try:
                return evaluate_live_bottom(images, times, side)
            except BlockingIOError as error:
                raise HTTPException(409, 'Ya hay una valoración del fondo en marcha.') from error
            except RuntimeError as error:
                raise HTTPException(503, str(error)) from error
        finally:
            for file in files:
                file.file.close()

    @app.post('/api/live/pose')
    def live_pose(file: UploadFile = File(...)):
        """Articulaciones de un fotograma de la webcam (YOLOv8n Pose en un proceso aparte)."""
        try:
            content = file.file.read(MAX_FRAME + 1)
            if len(content) > MAX_FRAME:
                raise HTTPException(413, 'El fotograma supera los 300 kB.')
            try:
                return live_detector.infer(content)
            except BlockingIOError as error:
                raise HTTPException(409, str(error)) from error
            except RuntimeError as error:
                raise HTTPException(503, str(error)) from error
        finally:
            file.file.close()

    @app.post('/api/lift/evaluate')
    def evaluate_lift_rules(file: UploadFile = File(...), exercise: str = Form(...), start: float = Form(0), end: float | None = Form(None),
                            confirmed: bool = Form(False)):
        """Lectura experimental de postura en press banca o peso muerto sobre un vídeo."""
        try:
            if exercise not in ('Press banca', 'Peso muerto'):
                raise ValueError('Seleccione press banca o peso muerto.')
            if not confirmed:
                raise ValueError('Confirme el plano lateral y una repetición completa antes de evaluar.')
            content = file.file.read(MAX_VIDEO + 1)
            if len(content) > MAX_VIDEO:
                raise HTTPException(413, 'El límite local es 100 MB por vídeo.')
            if not DEPTH_LOCK.acquire(blocking=False):
                raise HTTPException(409, 'Ya hay una repetición en análisis. Espere a que termine.')
            try:
                return evaluate_lift(content, start, end, confirmed, exercise)
            finally:
                DEPTH_LOCK.release()
        finally:
            file.file.close()

    @app.get('/api/depth/options')
    def depth_options():
        """Funciones opcionales de profundidad cuyos archivos están realmente en este equipo."""
        return {'candidate_available': (ROOT / 'data/models/depth-mixed-research-20261023/research-classifier.npz').is_file()}

    @app.post('/api/depth/evaluate')
    def evaluate_depth(file: UploadFile = File(...), start: float = Form(0), end: float | None = Form(None), confirmed: bool = Form(False),
                       compare_candidate: bool = Form(False), decision_mode: str = Form('sequence')):
        """Lectura experimental de profundidad de una sentadilla grabada; puede abstenerse."""
        try:
            if not confirmed:
                raise ValueError('Confirme el plano lateral y una repetición completa antes de evaluar.')
            if decision_mode not in ('sequence', 'bottom'):
                raise ValueError('Método de valoración no reconocido.')
            content = file.file.read(MAX_VIDEO + 1)
            if len(content) > MAX_VIDEO:
                raise HTTPException(413, 'El límite local es 100 MB por vídeo.')
            if not DEPTH_LOCK.acquire(blocking=False):
                raise HTTPException(409, 'Ya hay una repetición en análisis. Espere a que termine.')
            try:
                if decision_mode == 'bottom':
                    return evaluate_clip(content, start, end, confirmed, decision_mode='bottom')
                result = (evaluate_clip(content, start, end, confirmed, compare_candidate=True) if compare_candidate
                          else evaluate_clip(content, start, end, confirmed))
                # La comparación con la candidata solo se ofrece si sus pesos están en este equipo: no se distribuyen.
                if isinstance(result, dict):
                    result['candidate_available'] = depth_options()['candidate_available']
                return result
            finally:
                DEPTH_LOCK.release()
        finally:
            file.file.close()

    @app.post('/api/posture')
    async def posture(file: UploadFile = File(...)):
        import numpy as np
        content = await file.read(10*1024*1024+1)
        await file.close()
        if len(content) > 10*1024*1024:
            raise HTTPException(413, 'El límite de la fotografía es 10 MB.')
        if not content:
            raise ValueError('La imagen está vacía o no se puede leer.')
        image = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError('Imagen ilegible.')
        model_path = ROOT / 'yolov8n-pose.pt'
        if not model_path.exists():
            raise ValueError('Falta el modelo local de postura. No se descargará automáticamente.')
        try:
            from ultralytics import YOLO
        except ImportError as error:
            raise HTTPException(503, 'La herramienta opcional de postura requiere ultralytics. No interviene en el gemelo.') from error
        result = YOLO(str(model_path)).predict(image, verbose=False)[0]
        ok, encoded = cv2.imencode('.jpg', result.plot(labels=False, conf=False))
        if not ok:
            raise ValueError('No se pudo representar la postura.')
        return Response(encoded.tobytes(), media_type='image/jpeg')

    dist = ROOT / 'dist'
    if dist.exists():
        app.mount('/', StaticFiles(directory=dist, html=True), name='interfaz')
    return app


app = create_app()
