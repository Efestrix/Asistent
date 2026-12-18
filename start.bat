@echo off
rem Spustí asistenta a otevře ho v prohlížeči. Stačí na tenhle soubor dvakrát kliknout.
rem Okno nech otevřené – když ho zavřeš, asistent se vypne.

rem Přepni se do složky, kde leží tenhle soubor (funguje i když se změní písmeno disku)
cd /d "%~dp0"
chcp 65001 >nul

echo Spoustim asistenta na http://localhost:8000 ...
rem Za 3 sekundy otevře prohlížeč (server mezitím naběhne)
start "" cmd /c "timeout /t 3 >nul & start http://localhost:8000"

.venv\Scripts\python -m uvicorn app.server:app --host 127.0.0.1 --port 8000
pause
