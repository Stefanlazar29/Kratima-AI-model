@echo off
rem Fereastra Kratima pe Windows: dublu-clic. Cere doar Python 3 instalat.
cd /d %~dp0
where py >nul 2>nul && (py fereastra_kratima.py) || (python fereastra_kratima.py)
pause
