@echo off
cd /d "%~dp0"
py -3 -m asc %*
if errorlevel 1 pause
