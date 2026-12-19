# Pobiera modele z Git LFS bez git-lfs: czyta wskaznik z repozytorium i prosi API LFS o adres pliku.
param([string]$Repo = 'kisielewski-teacher/SmogGuardAI', [string]$Dest = (Join-Path $PSScriptRoot 'models'))
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = 'Tls12'
New-Item -ItemType Directory -Force $Dest | Out-Null
foreach ($m in 'pm10_direct.pkl', 'pm10_pipeline.pkl', 'pm25_pipeline.pkl') {
    $out = Join-Path $Dest $m
    $ptr = (Invoke-WebRequest "https://raw.githubusercontent.com/$Repo/main/models/$m" -UseBasicParsing).Content
    if ($ptr -is [byte[]]) { $ptr = [Text.Encoding]::ASCII.GetString($ptr) }
    if ($ptr -match 'oid sha256:([0-9a-f]{64})\s+size (\d+)') {
        $oid = $Matches[1]; $size = [long]$Matches[2]
        $body = @{ operation = 'download'; transfers = @('basic'); objects = @(@{ oid = $oid; size = $size }) } | ConvertTo-Json -Depth 5
        $r = Invoke-RestMethod -Method Post -Uri "https://github.com/$Repo.git/info/lfs/objects/batch" -Body $body `
            -ContentType 'application/vnd.git-lfs+json' -Headers @{ Accept = 'application/vnd.git-lfs+json' }
        Invoke-WebRequest $r.objects[0].actions.download.href -OutFile "$out.tmp" -UseBasicParsing
        if ((Get-Item "$out.tmp").Length -ne $size) { throw "Model $m ma zly rozmiar" }
        $hash = (Get-FileHash "$out.tmp" -Algorithm SHA256).Hash.ToLower()
        if ($hash -ne $oid) { throw "Model $m ma zla suma kontrolna" }
    } else {
        # repozytorium bez LFS: plik jest zwyklym plikiem
        Invoke-WebRequest "https://raw.githubusercontent.com/$Repo/main/models/$m" -OutFile "$out.tmp" -UseBasicParsing
    }
    Move-Item "$out.tmp" $out -Force
    Write-Host "[OK] $m"
}
