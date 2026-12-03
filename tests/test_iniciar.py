"""El arranque con un solo comando: decisiones que no instalan nada y mensajes cuando falta algo."""
import os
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
