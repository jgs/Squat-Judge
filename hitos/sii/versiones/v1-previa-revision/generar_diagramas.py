"""Regenera los diagramas SVG del dossier con la biblioteca estándar."""
from html import escape
from pathlib import Path
from textwrap import wrap

OUT = Path(__file__).resolve().parent / 'diagramas'


def header(title, width, height):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img" aria-label="{escape(title)}">',
            '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="9" refY="5" orient="auto"><path d="M0 0 L10 5 L0 10" fill="#41535f"/></marker></defs>',
            '<style>text{font-family:Arial,sans-serif;fill:#20333e;font-size:19px}.title{font-size:30px;font-weight:bold}.small{font-size:16px}rect,ellipse{fill:#f5f7f7;stroke:#73838b;stroke-width:1.5}.line{fill:none;stroke:#41535f;stroke-width:1.5;marker-end:url(#arrow)}.life{stroke:#aab4b8;stroke-dasharray:6 5}</style>',
            f'<rect x="1" y="1" width="{width-2}" height="{height-2}" style="fill:white;stroke:#d5dcdf"/>',
            f'<text x="40" y="48" class="title">{escape(title)}</text>']


def label(parts, x, y, value, columns=36, css='', center=True):
    lines = wrap(value, width=columns)
    anchor = 'middle' if center else 'start'
    parts.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="{css}">')
    for index, line in enumerate(lines):
        parts.append(f'<tspan x="{x}" dy="{0 if index == 0 else 24}">{escape(line)}</tspan>')
    parts.append('</text>')


def box(parts, x, y, value, width=320, height=84, fill=None):
    style = f' style="fill:{fill}"' if fill else ''
    parts.append(f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="9"{style}/>')
    lines = wrap(value, width=max(15, int(width/11)))
    label(parts, x+width/2, y+height/2-12*(len(lines)-1)+7, value, max(15, int(width/11)))


def arrow(parts, coords, value=None, tx=None, ty=None, dashed=False):
    style = ' style="stroke-dasharray:5 4"' if dashed else ''
    parts.append(f'<polyline class="line" points="{coords}"{style}/>')
    if value:
        label(parts, tx, ty, value, 24, 'small')


def save(name, parts):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text('\n'.join(parts+['</svg>']), encoding='utf-8')


def use_cases():
    p = header('Casos de uso · Atleta / Barra', 1320, 830)
    p.append('<rect x="280" y="100" width="990" height="660" rx="12" style="fill:white;stroke-dasharray:6 4"/>')
    label(p, 775, 133, 'Sistema local: interfaz, API y persistencia', 60)
    for y, name in [(245, 'Atleta'), (565, 'Entrenador')]:
        p.append(f'<circle cx="95" cy="{y-45}" r="20" fill="white" stroke="#41535f"/>')
        p.append(f'<path d="M95 {y-25} V{y+35} M60 {y} H130 M95 {y+35} L65 {y+80} M95 {y+35} L125 {y+80}" fill="none" stroke="#41535f" stroke-width="2"/>')
        label(p, 95, y+112, name)
        p.append(f'<path d="M135 {y} H220" stroke="#73838b" fill="none"/>')
    p.append('<path d="M220 190 V650" stroke="#73838b" fill="none"/>')
    cases = ['CU01 · Preparar perfil y sesión', 'CU02 · Preparar acciones por voz/texto',
             'CU03 · Consultar profundidad opcional', 'CU04 · Revisar vídeo y trayectoria',
             'CU05 · Delimitar fases y medir velocidad', 'CU06 · Contrastar ritmo y percepción',
             'CU07 · Decidir y registrar siguiente serie', 'CU08 · Consultar historial y exportar']
    for index, value in enumerate(cases):
        col, row = index % 2, index // 2
        x, y = 550+col*450, 220+row*150
        route = f'M220 {y} H{x-195}' if col == 0 else f'M220 {y-65} H{x} V{y-51}'
        p.append(f'<path d="{route}" stroke="#9ca8af" fill="none"/>')
        p.append(f'<ellipse cx="{x}" cy="{y}" rx="195" ry="51"/>')
        label(p, x, y-3, value, 30)
    label(p, 660, 800, 'Las asociaciones expresan acceso de ambos roles. Precondiciones y alternativas: documento de casos.', 115, 'small')
    save('casos-de-uso.svg', p)


def flow():
    p = header('Flujo principal y recuperación', 1320, 1340)
    for x, y, value, width, fill in [
        (410, 95, 'Elegir modo y sesión', 420, None),
        (410, 220, 'Cargar vídeo y elegir textura', 420, None),
        (410, 345, 'Solicitar seguimiento local', 420, None),
        (410, 470, '¿Propuestas aprovechables?', 420, '#fff4d9'),
        (910, 470, 'Corregir punto / anotar manualmente', 350, '#fceeea'),
        (410, 595, 'Revisar e incorporar puntos', 420, None),
        (410, 720, 'Delimitar fases; confirmar referencia y tiempo', 420, None),
        (40, 720, 'Ritmo + percepción: explicar coincidencia o conflicto', 310, '#edf4f1'),
        (410, 845, 'Calcular y revisar velocidad', 420, None),
        (910, 845, 'Error: corregir fases, escala o visibilidad', 350, '#fceeea'),
        (410, 970, 'Guardar serie y registrar decisión humana', 420, None),
        (410, 1095, 'Registrar siguiente serie y vincular resultado', 420, None),
        (410, 1220, 'Consultar historial y exportar JSON', 420, None),
    ]:
        box(p, x, y, value, width, 84, fill)
    for top in (95, 220, 345, 595, 720, 970, 1095):
        arrow(p, f'620,{top+84} 620,{top+125}')
    arrow(p, '620,554 620,595', 'Sí', 655, 582)
    arrow(p, '830,512 910,512', 'No', 870, 499)
    arrow(p, '1085,470 1085,262 830,262')
    arrow(p, '410,762 350,762')
    arrow(p, '195,720 195,695 620,695 620,720', 'Revisar fases', 285, 685)
    arrow(p, '830,887 910,887', 'Error', 870, 874)
    arrow(p, '1085,845 1085,762 830,762')
    arrow(p, '620,929 620,970', 'Revisado', 690, 956)
    save('flujo.svg', p)


def sequence(name, title, messages, footer):
    height = 210+len(messages)*85
    p = header(title, 1420, height)
    xs = [140, 420, 700, 980, 1260]
    for x, name_actor in zip(xs, ['Persona', 'React / navegador', 'FastAPI local', 'OpenCV / motor', 'Historial JSON']):
        box(p, x-115, 82, name_actor, 230, 62)
        p.append(f'<path class="life" d="M{x} 145 V{height-70}"/>')
    for index, (sender, receiver, value, dashed) in enumerate(messages):
        y = 198+index*85
        left, right = xs[sender], xs[receiver]
        arrow(p, f'{left},{y} {right},{y}', dashed=dashed)
        label(p, (left+right)/2, y-25, value, max(20, int(abs(right-left)/10)), 'small')
    label(p, 710, height-28, footer, 140, 'small')
    save(name, p)


def main():
    use_cases()
    flow()
    sequence('secuencia-vision.svg', 'Secuencia · vídeo, revisión y cálculo', [
        (0, 1, 'Cargar vídeo', False), (1, 2, 'POST /api/{modo}/videos', False),
        (2, 3, 'Indexar y orientar fotogramas', False), (3, 2, 'Tiempos y dimensiones', True),
        (2, 1, 'Token privado y metadatos', True), (0, 1, 'Elegir textura e intervalo', False),
        (1, 2, 'POST tracking', False), (2, 3, 'Correlación local de textura', False),
        (3, 2, 'Puntos sin validar / motivo de parada', True), (2, 1, 'Propuestas y latencia', True),
        (0, 1, 'Revisar, incorporar y delimitar fases', False),
        (0, 1, 'Confirmar referencia y tiempo original', False),
        (1, 2, 'POST analysis', False), (2, 3, 'Validar puntos, fases y calibración', False),
        (3, 2, 'Velocidades / error explicado', True), (2, 1, 'Resultado revisable y analysis_id', True),
        (0, 1, 'Confirmar revisión y guardar serie', False),
        (1, 2, 'POST sets + If-Match', False), (2, 4, 'Escribir serie con evidencia', False),
        (2, 1, 'Confirmación o conflicto de revisión', True),
    ], 'Pedir propuestas no escribe el historial. El ritmo/percepción se compara en React; no tiene endpoint propio.')
    sequence('secuencia-decision.svg', 'Secuencia · decisión y resultado futuro', [
        (0, 1, 'Consultar recomendación de la serie', False), (1, 2, 'GET state de la sesión', False),
        (2, 3, 'Ajustar modelo y preparar recomendación', False), (2, 1, 'Motivos, límites y versión', True),
        (0, 1, 'Aceptar, modificar o rechazar', False), (1, 2, 'POST decisions + versión + If-Match', False),
        (2, 4, 'Conservar decisión y predicción previa', False), (2, 1, 'Decisión y siguiente borrador', True),
        (0, 1, 'Registrar siguiente serie realizada', False), (1, 2, 'POST sets + If-Match', False),
        (2, 3, 'Enlazar resultado antes de reajustar modelo', False),
        (2, 4, 'Persistir resultado y modelo actualizado', False), (2, 1, 'Historial y validación actualizados', True),
        (0, 1, 'Exportar historial del modo seleccionado', False), (1, 2, 'GET export', False),
        (2, 1, 'JSON para descarga local', True),
    ], 'Las series planificadas y otras sesiones no cierran la decisión. No se reconstruyen predicciones retrospectivas.')


if __name__ == '__main__':
    main()
