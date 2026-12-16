@echo off
rem Double-click this file to start Prasthan on Windows.
cd /d "%~dp0"
set PY=python
where py >nul 2>nul && set PY=py
%PY% run.py %*
set RESULT=%ERRORLEVEL%
if not "%~1"=="--check" pause
exit /b %RESULT%
