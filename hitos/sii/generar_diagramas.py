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
    p = header('D01 · Actores, objetivos y alcance', 1480, 850)
    p.append('<rect x="280" y="100" width="1150" height="650" rx="12" style="fill:white;stroke-dasharray:6 4"/>')
    label(p, 855, 140, 'Sistema local Atleta / Barra', 60)
    for y, name in [(280, 'Atleta'), (570, 'Entrenador')]:
        p.append(f'<circle cx="95" cy="{y-45}" r="20" fill="white" stroke="#41535f"/>')
        p.append(f'<path d="M95 {y-25} V{y+35} M60 {y} H130 M95 {y+35} L65 {y+80} M95 {y+35} L125 {y+80}" fill="none" stroke="#41535f" stroke-width="2"/>')
        label(p, 95, y+112, name)
        p.append(f'<path d="M135 {y} H220" stroke="#73838b" fill="none"/>')
    p.append('<path d="M220 175 V680" stroke="#73838b" fill="none"/>')
    cases = ['CU01 · Preparar perfil y sesión', 'CU02 · Preparar acciones por voz/texto',
             'CU03 · Consultar profundidad opcional', 'CU04 · Revisar vídeo y trayectoria',
             'CU05 · Delimitar fases y medir velocidad', 'CU06 · Contrastar ritmo y percepción',
             'CU07 · Decidir y registrar siguiente serie', 'CU08 · Consultar historial y exportar',
             'CU09 · Adaptar lectura y guía']
    for index, value in enumerate(cases):
        col, row = index % 3, index // 3
        x, y = 500+col*360, 245+row*195
        route = f'M220 {y} H{x-170}' if col == 0 else f'M220 {y-70} H{x} V{y-51}'
        p.append(f'<path d="{route}" stroke="#9ca8af" fill="none"/>')
        p.append(f'<ellipse cx="{x}" cy="{y}" rx="170" ry="51"/>')
        label(p, x, y-10, value, 26)
    label(p, 740, 790, 'Ambos roles pueden operar la interfaz para un atleta local. CU03 es opcional; no forma parte de la demo sintética básica.', 130, 'small')
    label(p, 740, 820, 'Las asociaciones no implican ejecución simultánea. Precondiciones, resultados y errores: CU01–CU09.', 130, 'small')
    save('casos-de-uso.svg', p)


def flow():
    p = header('D02 · Flujo principal y recuperación', 1320, 1340)
    for x, y, value, width, fill in [
        (410, 95, 'Elegir modo, sesión y cargar vídeo', 420, None),
        (410, 220, 'Elegir textura en el vídeo cargado', 420, None),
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
    label(p, 1150, 350, 'Reintentar textura', 20, 'small')
    arrow(p, '1085,554 1085,637 830,637', 'Marcas manuales', 960, 610)
    arrow(p, '410,762 350,762')
    arrow(p, '195,720 195,695 620,695 620,720', 'Revisar fases', 285, 685)
    arrow(p, '830,887 910,887', 'Error', 870, 874)
    arrow(p, '1085,845 1085,762 830,762')
    arrow(p, '620,929 620,970', 'Revisado', 690, 956)
    save('flujo.svg', p)


def sequence(name, title, messages, footer, actors=None, offset=0):
    height = 210+len(messages)*85
    p = header(title, 1420, height)
    xs = [140, 420, 700, 980, 1260]
    for x, name_actor in zip(xs, actors or ['Persona', 'React / navegador', 'FastAPI local', 'OpenCV / motor', 'Historial JSON']):
        box(p, x-115, 82, name_actor, 230, 62)
        p.append(f'<path class="life" d="M{x} 145 V{height-70}"/>')
    for index, (sender, receiver, value, dashed) in enumerate(messages):
        y = 198+index*85
        left, right = xs[sender], xs[receiver]
        arrow(p, f'{left},{y} {right},{y}', dashed=dashed)
        label(p, (left+right)/2, y-40, f'{offset+index+1}. {value}', max(20, int(abs(right-left)/10)), 'small')
    label(p, 710, height-28, footer, 140, 'small')
    save(name, p)
    if len(messages) > 12:
        midpoint = (len(messages)+1)//2
        for part, chunk in enumerate((messages[:midpoint], messages[midpoint:]), 1):
            sequence(f'{Path(name).stem}-{part}.svg', f'{title} · lámina {part}/2', chunk, footer, actors,
                     offset=offset+(0 if part == 1 else midpoint))


def architecture():
    p = header('D05 · Arquitectura y fronteras locales', 1460, 1000)
    p.append('<rect x="35" y="100" width="650" height="810" rx="12" style="fill:#f7fafb"/>')
    p.append('<rect x="750" y="100" width="675" height="810" rx="12" style="fill:#f8faf6"/>')
    label(p, 360, 140, 'NAVEGADOR · interacción y borrador', 50)
    label(p, 1085, 140, 'SERVIDOR LOCAL · validación y cálculo', 50)
    for args in [
        (65, 190, 'Archivo de vídeo / cámara opcional', 250, 90),
        (370, 190, 'Texto / voz local opcional: misma gramática', 280, 90),
        (65, 350, 'React: sesión y vídeo actuales; propuestas revisables, guía y borradores', 585, 120),
        (65, 550, 'Visor: fotograma, coordenadas, puntos e intervalos', 280, 130),
        (370, 550, 'Ritmo: tiempos + objetivo y percepción declarados', 280, 130),
        (65, 760, 'LocalStorage: solo preferencias de lectura y guía', 280, 95),
        (370, 760, 'Salida: texto y síntesis local opcional', 280, 95),
        (790, 190, 'FastAPI: validación de entradas, propiedad de vídeo y revisión del historial', 590, 100),
        (790, 400, 'OpenCV: orientación, tiempos y textura', 270, 115),
        (1100, 400, 'Motor: medidas, modelo y decisiones', 280, 115),
        (790, 620, 'Vídeos temporales: lectores y caducidad', 270, 120),
        (1100, 620, 'JSON real/demo; vídeo conservado opcional', 280, 120),
        (790, 800, 'Opcional: clasificador local en entorno separado; puede abstenerse', 590, 70),
    ]:
        box(p, *args)
    arrow(p, '190,280 190,350')
    arrow(p, '510,280 510,350')
    arrow(p, '650,395 710,395 710,240 790,240', 'HTTP local', 625, 325)
    arrow(p, '790,265 730,265 730,445 650,445', dashed=True)
    arrow(p, '205,470 205,550')
    arrow(p, '510,470 510,550')
    arrow(p, '510,680 510,760')
    arrow(p, '65,805 45,805 45,410 65,410')
    arrow(p, '925,290 925,400')
    arrow(p, '1240,290 1240,400')
    arrow(p, '925,515 925,620')
    arrow(p, '1240,515 1240,620')
    arrow(p, '790,280 770,280 770,835 790,835')
    label(p, 730, 957, 'Las órdenes de revisión y la comparación de ritmo comparten el borrador del vídeo. No se usan APIs externas de inferencia.', 140, 'small')
    save('arquitectura.svg', p)


def fusion():
    p = header('D06 · Fusión, contexto y conflicto', 1460, 1090)
    for args in [
        (55, 150, 'Visión: puntos y fases revisadas; duraciones con tiempos originales', 420, 150),
        (520, 150, 'Persona: objetivo positivo y percepción respecto al mismo objetivo', 420, 150),
        (985, 150, 'Voz o texto: acciones revisadas sobre el vídeo y su borrador actual', 420, 150),
        (380, 450, 'Comparación en React: media de subida frente al objetivo, margen ±20 %. La percepción no sobrescribe la medida.', 700, 150),
        (55, 760, 'Si faltan fases, calidad o tiempo: pedir revisión. Sin percepción, no inventarla.', 420, 160),
        (520, 760, 'Si coinciden: mostrar tiempos y coincidencia con el objetivo y la percepción.', 420, 160),
        (985, 760, 'Si discrepan: conservar ambas fuentes y pedir revisar extremos y tiempo original.', 420, 160),
        (480, 970, 'La persona decide: corregir, mantener su percepción o continuar.', 500, 75),
    ]:
        box(p, *args)
    arrow(p, '265,300 265,380 550,380 550,450')
    arrow(p, '730,300 730,450')
    arrow(p, '1195,300 1195,380 910,380 910,450')
    for x in (265, 730, 1195):
        arrow(p, f'730,600 730,680 {x},680 {x},760')
        arrow(p, f'{x},920 {x},945 730,945 730,970')
    label(p, 730, 105, 'Voz/texto son alternativas al mismo parser; su integración usa contexto compartido.', 100, 'small')
    label(p, 730, 1070, 'No se infieren esfuerzo, fatiga, dolor o profundidad. La comparación no modifica la carga ni el descanso.', 130, 'small')
    save('fusion.svg', p)


def states():
    p = header('D07 · Estados conceptuales e invalidaciones', 1420, 1060)
    for args in [
        (60, 130, 'Sin vídeo', 350, 90), (530, 130, 'Indexando: esperar imagen y tiempos', 350, 90),
        (1000, 130, 'Borrador del vídeo disponible', 350, 90),
        (1000, 350, 'Propuestas pendientes: no son puntos válidos', 350, 90),
        (530, 350, 'Anotaciones revisadas y fases preparadas', 350, 90),
        (60, 580, 'Calculando y validando referencia', 350, 90),
        (530, 580, 'Resultado calculado: revisión final pendiente', 350, 90),
        (1000, 580, 'Medición preparada en formulario de serie', 350, 90),
        (1000, 830, 'Serie guardada; anotación consumida', 350, 90),
        (530, 830, 'Vídeo liberado: volver a cargar para otra serie', 350, 90),
        (60, 830, 'Error explicado: corregir o cambiar grabación', 350, 90),
    ]:
        box(p, *args)
    arrow(p, '410,175 530,175', 'Cargar', 470, 158)
    arrow(p, '880,175 1000,175', 'Índice apto', 940, 158)
    arrow(p, '1175,220 1175,350', 'Pedir propuestas', 1260, 285)
    arrow(p, '1000,395 880,395', 'Revisar e incorporar', 940, 325)
    arrow(p, '1175,220 1175,265 705,265 705,350', 'Marcas manuales', 850, 250)
    arrow(p, '530,395 235,395 235,580', 'Calcular', 300, 495)
    arrow(p, '410,625 530,625', 'Correcto', 470, 608)
    arrow(p, '880,625 1000,625', 'Confirmar', 940, 608)
    arrow(p, '1175,670 1175,830', 'Guardar serie', 1260, 755)
    arrow(p, '1000,875 880,875', 'Liberar', 940, 858)
    arrow(p, '235,670 235,830', 'Error', 275, 750)
    arrow(p, '60,875 40,875 40,395 530,395')
    arrow(p, '705,580 705,440', 'Editar anotación o referencia: invalidar cálculo', 865, 500)
    arrow(p, '1350,395 1380,395 1380,175 1350,175')
    label(p, 710, 980, 'Descartar propuestas vuelve al borrador. Navegar conserva el borrador; recargar pierde lo no guardado.', 130, 'small')
    label(p, 710, 1015, 'Objetivo/percepción no alteran la velocidad. Liberar/cambiar vídeo o caducidad exige cargarlo de nuevo.', 130, 'small')
    save('estados.svg', p)


def data_lifecycle():
    p = header('D09 · Ciclo de datos y conservación', 1460, 1000)
    for args in [
        (55, 150, 'Preferencias de lectura: tres booleanos', 400, 100),
        (530, 150, 'Borrador: puntos, objetivo y percepción', 400, 100),
        (1005, 150, 'Vídeo de trabajo: token privado y lector', 400, 100),
        (55, 390, 'LocalStorage del navegador; no contiene historial ni vídeo', 400, 130),
        (530, 390, 'Memoria de página: se pierde al recargar o liberar vídeo', 400, 130),
        (1005, 390, 'Temporal local: liberar / 30 min de inactividad y barrido periódico', 400, 130),
        (55, 710, 'Historial JSON local, modos real y demo separados', 400, 130),
        (530, 710, 'Exportación JSON: revisar datos personales antes de compartir', 400, 130),
        (1005, 710, 'Vídeo conservado solo si se solicita; fuera del JSON exportado', 400, 130),
    ]:
        box(p, *args)
    for x in (255, 730, 1205):
        arrow(p, f'{x},250 {x},390')
    arrow(p, '730,520 730,600 255,600 255,710', 'Solo serie y evidencia, no objetivo/percepción', 440, 555)
    arrow(p, '1205,520 1205,710', 'Conservar voluntariamente', 1315, 595)
    arrow(p, '455,775 530,775', 'Exportar', 492, 755)
    label(p, 730, 900, 'La cookie separa vídeos de trabajo, no autentica. No hay cifrado de aplicación ni borrado garantizado tras un cierre abrupto.', 135, 'small')
    label(p, 730, 950, 'La inferencia de profundidad opcional usa temporales locales propios. Leer la tabla de conservación y revisar restos tras fallos.', 135, 'small')
    save('datos.svg', p)


def gallery():
    diagrams = [
        ('casos', 'casos-de-uso', 'D01 · Actores y nueve casos de uso',
         'Incluye preferencias y guía. Ambos roles operan el sistema para un atleta local. CU03 es opcional.'),
        ('flujo', 'flujo', 'D02 · Flujo y recuperación',
         'Del vídeo a la decisión y la siguiente serie. Se puede corregir textura o continuar con marcas manuales sin reiniciar.'),
        ('vision', 'secuencia-vision', 'D03 · Secuencia de vídeo y medición',
         'Token privado, propuestas pendientes, revisión, cálculo y guardado con revisión del historial. Mensajes numerados.'),
        ('decision', 'secuencia-decision', 'D04 · Decisión y resultado futuro',
         'La siguiente serie se enlaza antes de reajustar el modelo. La predicción previa permanece inalterada.'),
        ('arquitectura', 'arquitectura', 'D05 · Arquitectura y fronteras',
         'Distingue navegador, servidor, memoria, preferencias, temporales y datos persistentes. El clasificador es opcional.'),
        ('fusion', 'fusion', 'D06 · Fusión y política de conflicto',
         'Distingue voz/texto alternativos, contexto visual compartido y comparación tardía de tiempos con percepción declarada.'),
        ('estados', 'estados', 'D07 · Estados e invalidaciones',
         'Modelo conceptual del borrador. Diferencia propuesta, anotación revisada, cálculo, confirmación y serie guardada.'),
        ('comandos', 'secuencia-comandos', 'D08 · Comandos en el contexto del vídeo',
         'La acción se propone y revisa; se valida el contexto antes de aplicarla. El rechazo conserva la instrucción.'),
        ('datos', 'datos', 'D09 · Conservación y exportación',
         'Las preferencias no contienen entrenamiento. El JSON exportado no incluye vídeos y puede contener datos personales.'),
    ]
    css = 'body{font:17px/1.65 system-ui,sans-serif;background:#f3f4f2;color:#24343e;max-width:1320px;margin:auto;padding:30px 24px}h1{font-size:38px}h2{font-size:26px}a{color:#28536b}nav{display:flex;gap:14px;flex-wrap:wrap}section{margin:36px 0;background:white;padding:24px;border:1px solid #cbd4d8;border-radius:7px}figure{margin:24px 0}figcaption{font-size:14px;color:#52666f}img{display:block;width:100%;height:auto;border:1px solid #dfe5e8}.note{padding:15px 20px;border-left:4px solid #b79a62;background:#fffaf0}.sources{font-size:14px}table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:10px;text-align:left;border:1px solid #cbd4d8}code{background:#e9eff1;padding:3px}@media print{body{background:white;padding:0;max-width:none;font-size:11px}nav{display:none}section{break-before:page;border:0;margin:0;padding:0}figure+figure{break-before:page}figure{break-inside:avoid;margin:0}h2{font-size:20px}img{max-height:235mm;object-fit:contain}a{color:inherit}}'
    parts = ['<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
             '<title>S05 · Diagramas y trazabilidad · V2</title>', f'<style>{css}</style></head><body>',
             '<p><a href="index.html">← Dossier de hitos</a></p><h1>Diagramas de interacción · V2</h1>',
             '<p>22/10/2026 · Nueve diagramas vectoriales, sin conexión y con fuentes editables. Las secuencias largas se dividen en láminas para mejorar su lectura e impresión. Pulse una imagen para ampliarla.</p>',
             '<p class="note">La <a href="versiones/v1-previa-revision/03-diagramas.html">versión previa</a> se conserva. Esta revisión refleja el código actual; no acredita diseño anterior a programar ni aprobación docente. Consulte <a href="02-casos-de-uso.html">los casos descritos</a> y <a href="06-requisitos.html">la matriz de requisitos</a>.</p>',
             '<nav aria-label="Catálogo de diagramas">']
    parts += [f'<a href="#{anchor}">{escape(title)}</a>' for anchor, _, title, _ in diagrams]
    parts += ['</nav><section><h2>Cobertura de la demo S12</h2><table><thead><tr><th>Tramo</th><th>Casos</th><th>Wireframes</th><th>Diagramas</th></tr></thead><tbody>',
              '<tr><td>Preparación y órdenes</td><td>CU01, CU02</td><td>W01, W02</td><td>D01, D05, D08</td></tr>',
              '<tr><td>Vídeo, propuestas y revisión</td><td>CU04</td><td>W04</td><td>D02, D03, D07</td></tr>',
              '<tr><td>Fases, tiempo y percepción</td><td>CU05, CU06</td><td>W05, W06</td><td>D03, D06, D08</td></tr>',
              '<tr><td>Decisión y resultado posterior</td><td>CU07</td><td>W07</td><td>D02, D04</td></tr>',
              '<tr><td>Historial y exportación</td><td>CU08</td><td>W07</td><td>D04, D09</td></tr>',
              '<tr><td>Adaptación y ayuda</td><td>CU09</td><td>W08</td><td>D01, D05, D08</td></tr>',
              '<tr><td>Profundidad opcional, fuera de demo básica</td><td>CU03</td><td>W03</td><td>D01, D05</td></tr>',
              '</tbody></table></section>']
    for anchor, file, title, description in diagrams:
        parts += [f'<section id="{anchor}"><h2>{escape(title)}</h2><p>{escape(description)}</p>']
        images = [f'{file}-1', f'{file}-2'] if file in ('secuencia-vision', 'secuencia-decision') else [file]
        for index, image_name in enumerate(images, 1):
            caption = f'Lámina {index} de {len(images)}. La numeración de mensajes continúa entre láminas.' if len(images) > 1 else description
            parts += [f'<figure><a href="diagramas/{image_name}.svg"><img src="diagramas/{image_name}.svg" alt="{escape(title)}. {escape(caption)}"></a><figcaption>{escape(caption)}</figcaption></figure>']
        parts += [f'<p class="sources"><a href="diagramas/{file}.mmd">Fuente Mermaid</a> · <a href="diagramas/{file}.svg">Secuencia o figura completa en SVG</a></p></section>']
    parts += ['<p>Regenerar SVG y esta galería: <code>python hitos/sii/generar_diagramas.py</code>. Mermaid y generador son representaciones editables; mantener ambas coherentes al cambiar el comportamiento.</p></body></html>']
    (OUT.parent / '03-diagramas.html').write_text('\n'.join(parts), encoding='utf-8')


def main():
    use_cases()
    flow()
    architecture()
    fusion()
    states()
    data_lifecycle()
    sequence('secuencia-comandos.svg', 'D08 · Comandos revisados en contexto de vídeo', [
        (0, 1, 'Escribir o activar voz local voluntariamente', False),
        (1, 2, 'Texto de una instrucción limitada', False),
        (2, 1, 'Acción propuesta; aún sin aplicar', True),
        (0, 1, 'Revisar y solicitar aplicar', False),
        (1, 3, 'Comprobar sesión, vídeo e índice', False),
        (3, 1, 'Si falla: aviso; conservar instrucción', True),
        (3, 4, 'Si es válido: preparar fotograma o ritmo', False),
        (4, 0, 'Visor o comparación actualizados', True),
        (0, 4, 'Corregir con controles manuales', False),
    ], 'Rutas condicionadas por validación. Sin voz local se mantiene texto; ninguna orden valida puntos ni guarda una serie.',
       actors=['Persona', 'Texto / voz local', 'Parser limitado', 'Borrador React', 'Visor y ritmo'])
    sequence('secuencia-vision.svg', 'D03 · Secuencia de vídeo, revisión y cálculo', [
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
    sequence('secuencia-decision.svg', 'D04 · Secuencia de decisión y resultado futuro', [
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
    gallery()


if __name__ == '__main__':
    main()
