@echo off
chcp 65001 >nul
echo 경량 리포트 도구에 필요한 파이썬 부품을 설치할게요.
python -m pip install --upgrade fonttools brotli
if errorlevel 1 py -m pip install --upgrade fonttools brotli
echo.
echo 끝났어요. 이 창은 닫아도 돼요.
pause
