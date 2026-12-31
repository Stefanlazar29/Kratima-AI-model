@echo off
rem Descarca/actualizeaza motorul llama.cpp + modelul din config.json (reluabil).
cd /d %~dp0
where py >nul 2>nul && (py intretinere.py actualizeaza) || (python intretinere.py actualizeaza)
pause
