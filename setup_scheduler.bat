@echo off
REM Zadanie dziala na koncie biezacego uzytkownika (tylko gdy zalogowany), wiec NIE wymaga administratora.
REM Starego zadania Powietrze_Slupsk_Hourly (utworzonego z uprawnieniami administratora) usun przez remove_scheduler.bat.
:: ===========================================
:: Ustawienie Harmonogramu dla run_pipeline_scheduled.bat
:: (fetch + merge + trening + predykcja 72h + backtest + merge wynikow;
::  BEZ uruchamiania dashboardu - ten trzymaj wlaczony osobno)
:: Zadanie rejestruje setup_scheduler.ps1: co godzine, z nadrabianiem uruchomien pominietych
:: podczas uspienia/wylaczenia komputera i bez rownoleglych kopii.
:: ===========================================

set "TASK_NAME=Powietrze_SmogGuard_Hourly"
set "BAT_PATH=%~dp0run_pipeline_scheduled.bat"
set "PS_PATH=%~dp0setup_scheduler.ps1"

echo [INFO] Tworzenie zadania Harmonogramu: %TASK_NAME%
echo [INFO] Plik BAT: %BAT_PATH%

:: Sprawdz, czy pliki istnieja
if not exist "%BAT_PATH%" (
    echo [ERROR] Nie znaleziono pliku: %BAT_PATH%
    pause
    exit /b 1
)
if not exist "%PS_PATH%" (
    echo [ERROR] Nie znaleziono pliku: %PS_PATH%
    pause
    exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%PS_PATH%" -TaskName "%TASK_NAME%" -BatPath "%BAT_PATH%"

if %ERRORLEVEL% EQU 0 (
    echo [OK] Zadanie zostalo utworzone pomyslnie!
) else (
    echo [ERROR] Wystapil problem podczas tworzenia zadania.
)

pause
