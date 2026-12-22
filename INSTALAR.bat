@echo off
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>nul || (echo Instale o Python 3.13 em https://www.python.org/downloads/ e rode de novo. & pause & exit /b 1)
if not exist .venv\Scripts\python.exe py -3 -m venv .venv || (pause & exit /b 1)
.venv\Scripts\python -m pip install -r requirements.txt || (echo Falhou. Copie o erro acima. & pause & exit /b 1)
.venv\Scripts\python main.py --instalar-voz || echo A voz nao foi baixada. O Astro funciona por texto; rode este arquivo de novo para tentar.
echo.
echo Pronto! Agora abra o INICIAR.bat
pause
