"""Lectura local de marcas temporales del decodificador; nunca se deducen del FPS."""
import tempfile
import math
from collections import OrderedDict
from pathlib import Path

import cv2

from video_orientation import configure_orientation, upright_frame


class VideoFrames:
    """Índice temporal único y caché limitada, exclusivos de una sesión del usuario."""
    def __init__(self, content, max_cache_bytes=32 * 1024 * 1024):
        if len(content) > 100 * 1024 * 1024:
            raise ValueError('El límite local es 100 MB por vídeo.')
        self._directory = tempfile.TemporaryDirectory(prefix='sentadilla-', ignore_cleanup_errors=True)
        self.path = Path(self._directory.name) / 'video.mp4'
        self.path.write_bytes(content)
        self.capture = cv2.VideoCapture(str(self.path))
        self.times, self.cache = [], OrderedDict()
        self.max_cache_bytes, self.cache_bytes, self.decoded_frames = max_cache_bytes, 0, 0
        self._next = None  # fotograma que devolvería la siguiente lectura sin buscar
        try:
            self.rotation = configure_orientation(self.capture)
            last = -1
            while True:
                ok, _ = self.capture.read()
                if not ok:
                    break
                self.decoded_frames += 1
                timestamp = self.capture.get(cv2.CAP_PROP_POS_MSEC) / 1000
                if not math.isfinite(timestamp) or timestamp < 0 or timestamp <= last:
                    raise ValueError('El decodificador no proporciona marcas temporales crecientes. Vídeo no apto para medir velocidad.')
                last = timestamp
                self.times.append(timestamp)
                if len(self.times) > 18000:
                    raise ValueError('Vídeo demasiado largo: recorte la serie antes de importarla.')
            if len(self.times) == 1:
                raise ValueError('El vídeo solo tiene un fotograma; hacen falta al menos dos para medir.')
            if not self.times:
                raise ValueError('Vídeo vacío o ilegible.')
        except Exception:
            self.close()
            raise

    def frame(self, index):
        if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(self.times):
            raise ValueError('Fotograma fuera del vídeo.')
        if self.capture is None:
            raise ValueError('El vídeo ya está cerrado. Vuelva a cargarlo.')
        if index in self.cache:
            self.cache.move_to_end(index)
            return self.cache[index].copy()
        ok = False
        if self._next == index:
            # Lectura consecutiva: se evita una búsqueda por fotograma, que obliga a decodificar desde el fotograma
            # clave anterior. La marca temporal se comprueba igual que tras una búsqueda.
            ok, frame = self.capture.read()
            self.decoded_frames += int(ok)
            ok = ok and math.isclose(self.capture.get(cv2.CAP_PROP_POS_MSEC)/1000, self.times[index], abs_tol=1e-6, rel_tol=0)
        self._next = None
        if not ok and self.capture.set(cv2.CAP_PROP_POS_FRAMES, index):
            ok, frame = self.capture.read()
            self.decoded_frames += int(ok)
            position = self.capture.get(cv2.CAP_PROP_POS_FRAMES)
            exact_frame = math.isfinite(position) and round(position) == index+1
            exact_time = math.isclose(self.capture.get(cv2.CAP_PROP_POS_MSEC)/1000, self.times[index], abs_tol=1e-6, rel_tol=0)
            ok = ok and exact_frame and exact_time
        if not ok:
            # Algunos códecs buscan un fotograma clave cercano. Comprobar y volver
            # a decodificación secuencial conserva las marcas reales del índice.
            self.capture.release()
            self.capture = cv2.VideoCapture(str(self.path))
            if configure_orientation(self.capture) != self.rotation:
                raise ValueError('La orientación del vídeo cambió al volver a abrirlo.')
            for position in range(index+1):
                ok, frame = self.capture.read()
                self.decoded_frames += int(ok)
                timestamp = self.capture.get(cv2.CAP_PROP_POS_MSEC)/1000
                if not ok or not math.isclose(timestamp, self.times[position], abs_tol=1e-6, rel_tol=0):
                    raise ValueError('La búsqueda no coincide con las marcas temporales originales. No se puede usar este fotograma.')
        self._next = index+1
        frame = upright_frame(frame, self.rotation)
        while self.cache and self.cache_bytes+frame.nbytes > self.max_cache_bytes:
            _, discarded = self.cache.popitem(last=False)
            self.cache_bytes -= discarded.nbytes
        if frame.nbytes <= self.max_cache_bytes:
            self.cache[index] = frame
            self.cache_bytes += frame.nbytes
        return frame.copy()

    def close(self):
        capture = getattr(self, 'capture', None)
        if capture is not None:
            capture.release()
            self.capture = None
        if hasattr(self, 'cache'):
            self.cache.clear()
            self.cache_bytes = 0
        directory = getattr(self, '_directory', None)
        if directory is not None:
            directory.cleanup()
            self._directory = None

    def __del__(self):
        self.close()


def inspect_video(content, target=None):
    reader = VideoFrames(content)
    try:
        return list(reader.times), reader.frame(target) if target is not None else None
    finally:
        reader.close()
