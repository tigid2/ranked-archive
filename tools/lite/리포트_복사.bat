@echo off
chcp 65001 >nul
cd /d "%~dp0..\.."
python tools\lite\pack.py --pull %*
if errorlevel 9009 py tools\lite\pack.py --pull %*
pause
