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
    search = 24
    if not 10 <= px < w-10 or not 10 <= py < h-10:
        raise ValueError('Marque una textura visible a más de 10 píxeles del borde de la vista reducida.')

    def candidate(radius):
        patch = initial[py-radius:py+radius+1, px-radius:px+radius+1]
        if float(patch.std()) < 8:
            return None
        return patch.copy(), distinctiveness(initial, patch, px, py, radius, search)

    # Un parche pequeño sobre un borde recto (el manguito, el canto de un disco) se parece a sus vecinos a lo
    # largo del borde. Se amplía el parche hasta que el propio fotograma inicial lo distingue de su entorno.
    options = [(radius, *found) for radius in (10, 16, 24) if radius <= px < w-radius and radius <= py < h-radius
               and (found := candidate(radius))]
    if not options:
        raise ValueError('Zona sin textura suficiente. Elija un detalle contrastado de la barra o marque manualmente.')
    radius, template, _ = next((o for o in options if o[2] >= .15), max(options, key=lambda o: o[2]))
    points = [dict(frame=start, x=float(x), y=float(y), valid=False, correlation=None)]
    reason, stopped, recent, renewals = 'Tramo completado. Revise que la textura seguida pertenece a la barra.', None, None, 0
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
        bx, by = peak
        margin = score-competitor(scores, peak) if math.isfinite(score) else 0
        accepted = math.isfinite(score) and score >= .85 and margin >= .05
        if not accepted and recent is not None:
            # El aspecto cambia con el giro del disco, la luz o el desenfoque. Se admite una coincidencia más
            # débil con el parche de referencia si el parche del fotograma anterior señala el mismo sitio: la
            # posición sigue siendo la de la referencia y el error no se acumula.
            near = cv2.matchTemplate(image[top:bottom, left:right], recent, cv2.TM_CCOEFF_NORMED)
            _, near_score, _, near_peak = cv2.minMaxLoc(near)
            near_ok = math.isfinite(near_score)
            accepted = (near_ok and math.isfinite(score) and score >= .6 and margin >= .05 and near_score >= .8
                        and abs(near_peak[0]-bx) <= 2 and abs(near_peak[1]-by) <= 2)
            if not accepted and near_ok and near_score >= .9 and near_score-competitor(near, near_peak) >= .1 and renewals < 12:
                # La referencia ya no se reconoce pero el fotograma anterior sí, y sin ambigüedad: se renueva la
                # referencia. Cada renovación puede desplazar el punto en torno a un píxel, por eso se cuentan.
                accepted, template, renewals, (bx, by), score = True, recent, renewals+1, near_peak, near_score
        if not accepted:
            reason, stopped = 'Textura perdida o ambigua. Corrija manualmente y reinicie desde un punto visible.', index
            break
        nx, ny = left+bx+radius, top+by+radius
        if abs(nx-px) >= search-1 or abs(ny-py) >= search-1:
            reason, stopped = 'Desplazamiento demasiado grande. Revise el encuadre y marque manualmente.', index
            break
        px, py = nx, ny
        recent = image[py-radius:py+radius+1, px-radius:px+radius+1].copy() if radius <= px < w-radius and radius <= py < h-radius else None
        # Mantener el desplazamiento respecto al centro elegido, incluso al reducir.
        points.append(dict(frame=index, x=float(x+(px-round(x*scale))/scale),
                           y=float(y+(py-round(y*scale))/scale), valid=False, correlation=round(score, 4)))
    if renewals and stopped is None:
        reason = f'Tramo completado con {renewals} cambios de aspecto. Revise con atención que el punto no se ha desplazado.'
    return dict(points=points, stopped_frame=stopped, reason=reason,
                elapsed_ms=round((time.perf_counter()-started)*1000), method='template-ncc-v2', template_radius=radius, renewals=renewals)


def competitor(scores, peak):
    """Mejor coincidencia fuera del entorno inmediato del máximo."""
    competing = scores.copy()
    bx, by = peak
    competing[max(0, by-4):by+5, max(0, bx-4):bx+5] = -1
    return float(competing.max())


def distinctiveness(image, template, px, py, radius, search):
    """Margen entre el parche y su mejor imitación cercana en el fotograma donde se eligió."""
    h, w = image.shape
    left, top = max(0, px-search-radius), max(0, py-search-radius)
    scores = cv2.matchTemplate(image[top:min(h, py+search+radius+1), left:min(w, px+search+radius+1)], template, cv2.TM_CCOEFF_NORMED)
    return 1-competitor(scores, (px-radius-left, py-radius-top))
