@echo off
rem Doble clic para instalar lo necesario (solo la primera vez) y abrir la aplicacion.
cd /d "%~dp0"
set "LANZADOR="
where py >nul 2>nul && set "LANZADOR=py -3"
if not defined LANZADOR where python >nul 2>nul && set "LANZADOR=python"
if not defined LANZADOR (
    echo No se encuentra Python en este equipo.
    echo Instalelo desde https://www.python.org/downloads/ marcando "Add python.exe to PATH" y repita.
    echo.
    pause
    exit /b 1
)
%LANZADOR% iniciar.py %*
if errorlevel 1 (
    echo.
    echo La aplicacion no ha podido arrancar o se ha cerrado con un error.
    echo El motivo esta en el mensaje de arriba. Los casos habituales ^(falta Node.js, puerto ocupado,
    echo sin conexion durante la instalacion^) estan en el apartado "Problemas tipicos" del README.
)
echo.
pause
