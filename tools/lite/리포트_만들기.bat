@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
python tools\lite\apply.py %*
if errorlevel 9009 py tools\lite\apply.py %*
pause
