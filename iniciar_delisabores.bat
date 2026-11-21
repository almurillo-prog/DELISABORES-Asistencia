@echo off
title DELISABORES - Control de Asistencia
cd /d "%~dp0"

echo ============================================
echo   DELISABORES - Control de Asistencia
echo ============================================
echo.

if exist "venv\Scripts\python.exe" (
    echo Iniciando con el entorno virtual del proyecto...
    "venv\Scripts\python.exe" gui_app.py
) else (
    echo No se encontro venv. Intentando con Python del sistema...
    python gui_app.py
)

if errorlevel 1 (
    echo.
    echo La aplicacion se cerro con un error. Revisa el mensaje anterior.
    pause
)
