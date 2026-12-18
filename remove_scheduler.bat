@echo off
REM --- Usuniecie starego zadania (Powietrze_Slupsk_Hourly, utworzone z administratorem) wymaga administratora ---
fltmc >nul 2>&1
if errorlevel 1 (
    echo [INFO] Potrzebne uprawnienia administratora. Za chwile pojawi sie okno UAC - kliknij Tak.
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
for %%T in (Powietrze_SmogGuard_Hourly Powietrze_Slupsk_Hourly) do (
    echo [INFO] Usuwanie zadania: %%T
    schtasks /Delete /TN "%%T" /F
    if errorlevel 1 (echo [INFO] Zadania %%T nie ma albo nie da sie go usunac.) else (echo [OK] Zadanie %%T usuniete.)
)
pause
