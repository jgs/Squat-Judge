"""Propuestas locales de trayectoria por correlación; requieren revisión humana."""
import math
import time

import cv2


def track_bar(reader, start, end, x, y):
    """Sigue una textura fija y se abstiene ante pérdida o ambigüedad.

    No identifica la barra semánticamente: sigue el parche elegido por la persona.
    Las coordenadas de salida pertenecen al fotograma original orientado.
    """
    if not 0 <= start < end < len(reader.times) or end-start > 240:
        raise ValueError('Seleccione entre 1 y 240 fotogramas posteriores al inicio.')
    if reader.times[end]-reader.times[start] > 10:
        raise ValueError('Revise tramos de hasta 10 segundos.')
    started = time.perf_counter()
    image = reader.frame(start)
    height, width = image.shape[:2]
    if not all(math.isfinite(v) for v in (x, y)) or not (0 <= x < width and 0 <= y < height):
        raise ValueError('Punto inicial fuera del fotograma.')
    scale = min(1., 640 / max(width, height))

    def gray(frame):
        return cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY),
                          (round(width*scale), round(height*scale)), interpolation=cv2.INTER_AREA)

    initial = gray(image)
    h, w = initial.shape
    px, py = round(x*scale), round(y*scale)
    radius, search = 10, 24
    if not radius <= px < w-radius or not radius <= py < h-radius:
        raise ValueError('Marque una textura visible a más de 10 píxeles del borde de la vista reducida.')
    template = initial[py-radius:py+radius+1, px-radius:px+radius+1].copy()
    if float(template.std()) < 8:
        raise ValueError('Zona sin textura suficiente. Elija un detalle contrastado de la barra o marque manualmente.')
    points = [dict(frame=start, x=float(x), y=float(y), valid=False, correlation=None)]
    reason, stopped = 'Tramo completado. Revise que la textura seguida pertenece a la barra.', None
    for index in range(start+1, end+1):
        if time.perf_counter()-started > 8:
            reason, stopped = 'Límite de tiempo local. Continúe desde el último punto revisado.', index
            break
        image = gray(reader.frame(index))
        left, top = max(0, px-search-radius), max(0, py-search-radius)
        right, bottom = min(w, px+search+radius+1), min(h, py+search+radius+1)
        scores = cv2.matchTemplate(image[top:bottom, left:right], template, cv2.TM_CCOEFF_NORMED)
        _, score, _, peak = cv2.minMaxLoc(scores)
        # Ignorar el entorno del máximo para detectar texturas repetidas lejanas.
        competing = scores.copy()
        bx, by = peak
        competing[max(0, by-4):by+5, max(0, bx-4):bx+5] = -1
        if not math.isfinite(score) or score < .85 or score-float(competing.max()) < .05:
            reason, stopped = 'Textura perdida o ambigua. Corrija manualmente y reinicie desde un punto visible.', index
            break
        nx, ny = left+bx+radius, top+by+radius
        if abs(nx-px) >= search-1 or abs(ny-py) >= search-1:
            reason, stopped = 'Desplazamiento demasiado grande. Revise el encuadre y marque manualmente.', index
            break
        px, py = nx, ny
        # Mantener el desplazamiento respecto al centro elegido, incluso al reducir.
        points.append(dict(frame=index, x=float(x+(px-round(x*scale))/scale),
                           y=float(y+(py-round(y*scale))/scale), valid=False, correlation=round(score, 4)))
    return dict(points=points, stopped_frame=stopped, reason=reason,
                elapsed_ms=round((time.perf_counter()-started)*1000), method='template-ncc-v1')
