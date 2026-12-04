@echo off
rem Doble clic para instalar lo necesario (solo la primera vez) y abrir la aplicacion.
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
    py -3 iniciar.py %*
) else (
    python iniciar.py %*
)
if errorlevel 1 (
    echo.
    echo Si falta Python, instalelo desde https://www.python.org/downloads/ marcando "Add python.exe to PATH" y repita.
)
echo.
pause
