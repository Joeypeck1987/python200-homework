@echo off
setlocal
cd /d "%~dp0"
set "ROOT=%~dp0.."
if not exist "%ROOT%\.venv\Scripts\python.exe" set "ROOT=%USERPROFILE%\OneDrive\Documents\python200-homework"
set "BIN=%ROOT%\.venv\Scripts"
if not exist "%BIN%\prefect.exe" (
  echo Could not find the homework virtual environment. See README.md.
  pause
  exit /b 1
)
set "PREFECT_API_URL=http://127.0.0.1:4211/api"
curl.exe -fsS --max-time 2 "%PREFECT_API_URL%/health" >nul 2>nul
if errorlevel 1 start "Week 11 Prefect" "%BIN%\prefect.exe" server start --host 127.0.0.1 --port 4211
echo Waiting for the local Prefect server...
for /L %%i in (1,1,90) do (
  curl.exe -fsS --max-time 2 "%PREFECT_API_URL%/health" >nul 2>nul && goto ready
  timeout /t 2 /nobreak >nul
)
echo Prefect did not start. Check the server window.
pause
exit /b 1
:ready
start "" "http://127.0.0.1:4211"
if exist ".env" goto local
if not exist "%ROOT%\assignments_10\.env" goto local
"%BIN%\python.exe" -m dotenv -f "%ROOT%\assignments_10\.env" run -- "%BIN%\python.exe" etl_pipeline.py
goto finish
:local
"%BIN%\python.exe" etl_pipeline.py
:finish
if errorlevel 1 echo The flow failed. Check the error above.
pause
