@echo off
REM Arranque rapido en Windows (doble clic). Cambia el token y, si quieres, la IA.
set ADMIN_TOKEN=secreto
set LLM_URL=mock
set TIEMPO_MAX_MIN=30
python server.py
pause
