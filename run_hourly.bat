
@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
setlocal

REM === USTAWIENIA PROJEKTU ===
cd /d "%~dp0" || (
  echo [ERR] Nie moge przejsc do katalogu skryptu.
  goto :end
)
set "PROJ_DIR=%CD%"
set "VENV_DIR=%PROJ_DIR%\.venv"
set "PYTHON=%VENV_DIR%\Scripts\python.exe"
set "PIP=%VENV_DIR%\Scripts\pip.exe"

echo [INFO] PROJ_DIR=%PROJ_DIR%
echo [INFO] VENV_DIR=%VENV_DIR%
echo [INFO] PYTHON=%PYTHON%

REM === SPRAWDZENIE PYTHONA, .VENV I PAKIETOW (instaluje, jesli czegos brakuje) ===
call "%PROJ_DIR%\ensure_env.bat" || goto :end

call "%VENV_DIR%\Scripts\activate.bat"

REM === KATALOGI WYJSCIOWE ===
if not exist "%PROJ_DIR%\data" mkdir "%PROJ_DIR%\data"
if not exist "%PROJ_DIR%\logs" mkdir "%PROJ_DIR%\logs"

REM === PIPELINE 1: POBIERANIE ===
"%PYTHON%" "%PROJ_DIR%\src\imgw_fetch.py"
if errorlevel 1 echo [WARN] imgw_fetch.py zakonczyl sie kodem %ERRORLEVEL%

"%PYTHON%" "%PROJ_DIR%\src\gios_fetch.py"
if errorlevel 1 echo [WARN] gios_fetch.py zakonczyl sie kodem %ERRORLEVEL%

"%PYTHON%" "%PROJ_DIR%\src\airly_fetch.py"
if errorlevel 1 echo [WARN] airly_fetch.py zakonczyl sie kodem %ERRORLEVEL%

"%PYTHON%" "%PROJ_DIR%\src\sensor_community_fetch.py"
if errorlevel 1 echo [WARN] sensor_community_fetch.py zakonczyl sie kodem %ERRORLEVEL%

"%PYTHON%" "%PROJ_DIR%\src\merge_hourly.py"
if errorlevel 1 echo [WARN] merge_hourly.py zakonczyl sie kodem %ERRORLEVEL%
REM === PIPELINE 2: TRENING (model uczony tylko na danych sprzed 2026 - tak samo jak w run_full_pipeline.bat) ===
"%PYTHON%" "%PROJ_DIR%\src\train_pm10_rf.py" --time-col timestamp --test-start 2026-01-01 --lags 1 3 6 12 24 --rolling 3 6 12 24 --n-estimators 300 >> "%PROJ_DIR%\logs\train_pm10_rf.log" 2>&1
if errorlevel 1 echo [WARN] train_pm10_rf.py zakonczyl sie kodem %ERRORLEVEL%

REM === PIPELINE 3: PREDYKCJA (pipeline PM10 + prognoza bezposrednia na przyszle godziny) ===
"%PYTHON%" "%PROJ_DIR%\src\predict_pm10.py" --features "%PROJ_DIR%\data\merged_hourly.csv" --model "%PROJ_DIR%\models\pm10_pipeline.pkl" --out "%PROJ_DIR%\outputs\pm10_pred_latest.csv" --horizon 72 --align-to "%PROJ_DIR%\data\gios_slupsk.csv" >> "%PROJ_DIR%\logs\predict.log" 2>&1
if errorlevel 1 echo [WARN] predict_pm10.py zakonczyl sie kodem %ERRORLEVEL%
"%PYTHON%" "%PROJ_DIR%\src\direct_forecast.py" train --max-age-hours 24 >> "%PROJ_DIR%\logs\direct_forecast.log" 2>&1
if errorlevel 1 echo [WARN] direct_forecast train zakonczyl sie kodem %ERRORLEVEL%
"%PYTHON%" "%PROJ_DIR%\src\direct_forecast.py" predict >> "%PROJ_DIR%\logs\direct_forecast.log" 2>&1
if errorlevel 1 echo [WARN] direct_forecast predict zakonczyl sie kodem %ERRORLEVEL%

"%PYTHON%" "%PROJ_DIR%\src\merge_pm10_results.py" ^
  --backtest "%PROJ_DIR%\data\gios_slupsk.csv" ^
  --prediction "%PROJ_DIR%\outputs\pm10_pred_latest.csv" ^
  --weather "%PROJ_DIR%\data\merged_hourly.csv" ^
  --time-col timestamp ^
  --coalesce-hist ^
  --out "%PROJ_DIR%\outputs\pm10_all_latest.csv" ^
  >> "%PROJ_DIR%\logs\merge.log" 2>&1

echo [OK] Zakonczono run_hourly.bat

:end
endlocal
