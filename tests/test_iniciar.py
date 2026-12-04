"""El arranque con un solo comando: decisiones que no instalan nada y mensajes cuando falta algo."""
import os
import socket
import time

import pytest

import iniciar


def test_parse_version_reads_node_and_python_formats():
    assert iniciar.parse_version('v22.12.0\n') == (22, 12, 0)
    assert iniciar.parse_version('Python 3.12.4') == (3, 12, 4)
    assert iniciar.parse_version('sin números') == ()


def test_interface_is_built_only_when_missing_or_stale(tmp_path):
    (tmp_path / 'frontend').mkdir()
    source = tmp_path / 'frontend' / 'App.jsx'
    source.write_text('export default 1')
    assert iniciar.needs_build(tmp_path)
    (tmp_path / 'dist').mkdir()
    built = tmp_path / 'dist' / 'index.html'
    built.write_text('<html></html>')
    now = time.time()
    os.utime(source, (now - 60, now - 60))
    os.utime(built, (now, now))
    assert not iniciar.needs_build(tmp_path)
    os.utime(source, (now + 60, now + 60))
    assert iniciar.needs_build(tmp_path)


def test_missing_node_is_explained_without_traceback(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(iniciar, 'ROOT', tmp_path)
    monkeypatch.setattr(iniciar, 'prepare_python', lambda development=False: 'python')
    monkeypatch.setattr(iniciar.shutil, 'which', lambda name: None)
    assert iniciar.main(['--solo-preparar']) == 1
    message = capsys.readouterr().err
    assert 'No se encuentra Node.js' in message and 'nodejs.org' in message


def test_compiled_interface_from_the_zip_starts_without_node(tmp_path, monkeypatch, capsys):
    (tmp_path / 'dist').mkdir()
    (tmp_path / 'dist' / 'index.html').write_text('<html></html>')
    monkeypatch.setattr(iniciar, 'ROOT', tmp_path)
    monkeypatch.setattr(iniciar, 'needs_build', lambda root=tmp_path: True)
    monkeypatch.setattr(iniciar.shutil, 'which', lambda name: None)
    assert iniciar.prepare_interface() is None
    assert 'interfaz ya compilada' in capsys.readouterr().out
    with pytest.raises(iniciar.Problem):
        iniciar.prepare_interface(required=True)


def test_old_node_is_rejected_with_the_installed_version(monkeypatch):
    monkeypatch.setattr(iniciar.shutil, 'which', lambda name: name)
    monkeypatch.setattr(iniciar.subprocess, 'run', lambda *args, **kwargs: type('Done', (), {'stdout': 'v18.20.1\n'})())
    with pytest.raises(iniciar.Problem, match='18.20.1'):
        iniciar.find_npm()


def test_old_python_is_rejected(monkeypatch):
    monkeypatch.setattr(iniciar, 'MIN_PYTHON', (99, 0))
    with pytest.raises(iniciar.Problem, match='Hace falta Python 99.0'):
        iniciar.check_python()


def test_failed_step_points_to_the_readme(monkeypatch):
    def fail(*args, **kwargs):
        raise iniciar.subprocess.CalledProcessError(1, 'npm')
    monkeypatch.setattr(iniciar.subprocess, 'run', fail)
    with pytest.raises(iniciar.Problem, match='Problemas típicos'):
        iniciar.run(['npm', 'ci'], 'Instalando')


def test_missing_modules_are_detected_without_installing(tmp_path):
    assert not iniciar.has_modules(tmp_path / 'no-existe', ['json'])
    assert iniciar.has_modules(iniciar.sys.executable, ['json', 'os'])
    assert not iniciar.has_modules(iniciar.sys.executable, ['modulo_que_no_existe_xyz'])


def test_dependencies_are_reinstalled_only_when_their_file_changes(tmp_path):
    source, stamp = tmp_path / 'requirements.txt', tmp_path / '.instalado'
    source.write_text('fastapi==1\n')
    assert not iniciar.is_current(stamp, source, installed=False)
    # Instalación anterior sin marca: se da por buena y queda marcada.
    assert iniciar.is_current(stamp, source, installed=True) and stamp.is_file()
    source.write_text('fastapi==2\n')
    assert not iniciar.is_current(stamp, source, installed=True)
    iniciar.mark(stamp, source)
    assert iniciar.is_current(stamp, source, installed=True)


def serve(body):
    """Servidor mínimo en un puerto libre que responde siempre con el cuerpo dado."""
    import http.server
    import threading

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def test_browser_opens_only_when_this_application_answers(monkeypatch):
    opened = []
    monkeypatch.setattr(iniciar.webbrowser, 'open', opened.append)
    with socket.socket() as free:
        free.bind(('127.0.0.1', 0))
        assert not iniciar.wait_for_server(free.getsockname()[1], timeout=0.3, pause=0.05)
    other = serve(b'<title>Otro programa</title>')
    try:
        # Otro programa ocupa el puerto: no se da por arrancada la aplicación.
        assert not iniciar.wait_for_server(other.server_address[1], timeout=0.5, pause=0.05)
    finally:
        other.shutdown()
    ours = serve('<title>Atleta / Barra · Cuaderno de entrenamiento</title>'.encode())
    try:
        port = ours.server_address[1]
        # Responde la aplicación pero su proceso ya terminó: tampoco se abre.
        assert not iniciar.wait_for_server(port, timeout=0.5, pause=0.05, alive=lambda: False)
        iniciar.open_browser_when_ready(port, path='?modo=demo')
    finally:
        ours.shutdown()
    assert opened == [f'http://127.0.0.1:{port}/?modo=demo']


def test_changed_package_lock_is_noticed_even_with_a_fresh_build(tmp_path):
    lock, stamp = tmp_path / 'package-lock.json', tmp_path / '.instalado-package-lock'
    lock.write_text('{"a": 1}')
    assert not iniciar.stamp_changed(stamp, lock)  # sin instalación previa no hay nada que comparar
    iniciar.mark(stamp, lock)
    assert not iniciar.stamp_changed(stamp, lock)
    lock.write_text('{"a": 2}')
    assert iniciar.stamp_changed(stamp, lock)
    assert 'package-lock.json' in iniciar.INTERFACE_SOURCES


def test_half_installed_mediapipe_is_not_taken_as_ready(tmp_path):
    import sys
    runtime = tmp_path / 'mediapipe-runtime'
    assert not iniciar.mediapipe_ready(sys.executable, runtime)
    (runtime / 'mediapipe').mkdir(parents=True)  # carpeta creada, instalación interrumpida
    assert not iniciar.mediapipe_ready(sys.executable, runtime)
    (runtime / 'mediapipe' / '__init__.py').write_text('')
    assert iniciar.mediapipe_ready(sys.executable, runtime) and (runtime / '.instalado').is_file()


def test_exact_versions_fall_back_to_ranges_when_unavailable(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(iniciar, 'ROOT', tmp_path)
    (tmp_path / 'requirements-probadas.txt').write_text('fastapi==0.0.0\n')
    calls = []

    def fake_run(command, explanation):
        calls.append([str(part) for part in command])
        if '-c' in calls[-1]:
            raise iniciar.Problem('sin versión')
    monkeypatch.setattr(iniciar, 'run', fake_run)
    iniciar.install_python('python', 'requirements.txt')
    assert len(calls) == 2 and '-c' in calls[0] and '-c' not in calls[1]
    assert 'no se han podido instalar las versiones exactas probadas' in capsys.readouterr().out


def test_port_is_checked_before_anything_else():
    import argparse

    import pytest
    assert iniciar.port_number('8010') == 8010
    for wrong in ('0', '99999', '-5', 'abc'):
        with pytest.raises(argparse.ArgumentTypeError):
            iniciar.port_number(wrong)
