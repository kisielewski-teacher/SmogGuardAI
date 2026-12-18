# setup_scheduler.ps1 - rejestruje zadanie Harmonogramu Windows (co godzine) z ustawieniami, ktorych nie da schtasks /Create.
# Wywoluje go setup_scheduler.bat (po podniesieniu uprawnien). Plik tylko ASCII.
#   -TaskName  nazwa zadania
#   -BatPath   pelna sciezka do skryptu uruchamianego co godzine
#   -NoRun     nie uruchamiaj zadania od razu po rejestracji
param(
    [Parameter(Mandatory = $true)][string]$TaskName,
    [Parameter(Mandatory = $true)][string]$BatPath,
    [switch]$NoRun
)
$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $BatPath)) { Write-Host "[ERROR] Nie znaleziono pliku: $BatPath"; exit 1 }

$dir = Split-Path -Parent $BatPath
$vbs = Join-Path $dir 'run_hidden.vbs'
if (Test-Path -LiteralPath $vbs) {
    # bez okna konsoli co godzine (wscript //B = tryb wsadowy, bez okien dialogowych)
    $action = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument "//B //Nologo `"$vbs`"" -WorkingDirectory $dir
} else {
    $action = New-ScheduledTaskAction -Execute $BatPath -WorkingDirectory $dir
}
# Co godzine od polnocy; okres 10 lat zamiast "bez konca" (nowsze Windowsy tego wymagaja jawnie).
$trigger = New-ScheduledTaskTrigger -Once -At ([datetime]::Today) `
    -RepetitionInterval (New-TimeSpan -Hours 1) -RepetitionDuration (New-TimeSpan -Days 3650)
$settings = New-ScheduledTaskSettingsSet `
    -StartWhenAvailable `
    -MultipleInstances IgnoreNew `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit (New-TimeSpan -Hours 1)
$principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Settings $settings -Principal $principal `
    -Description 'SmogGuardAI: pobieranie danych, trening, prognoza co godzine' -Force | Out-Null

$t = Get-ScheduledTask -TaskName $TaskName
Write-Host "[OK] Zadanie zarejestrowane: $($t.TaskName), stan: $($t.State)"
Write-Host "[INFO] Nadrabianie pominietych uruchomien (StartWhenAvailable): $($t.Settings.StartWhenAvailable)"
Write-Host "[INFO] Pomijaj nowe uruchomienie, gdy poprzednie trwa: $($t.Settings.MultipleInstances)"

if (-not $NoRun) {
    Start-ScheduledTask -TaskName $TaskName
    Write-Host '[INFO] Zadanie uruchomione. Sprawdz logi w folderze logs\.'
}
