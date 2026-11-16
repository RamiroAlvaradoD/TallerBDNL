param(
    [switch]$Public
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot

function Test-ListeningPort([int]$port) {
    return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
}

$mongoService = Get-Service -Name MongoDB -ErrorAction SilentlyContinue
if (-not $mongoService) {
    throw 'MongoDB no está instalado como servicio. Consulta README.md para usar Docker Compose o MONGODB_URI.'
}
if ($mongoService.Status -ne 'Running') {
    Start-Service -Name MongoDB
}
Write-Host 'MongoDB: activo'

if (-not (Test-ListeningPort 6379)) {
    $redisCommand = Get-Command redis-server -ErrorAction SilentlyContinue
    $redisExe = if ($redisCommand) { $redisCommand.Source } else {
        Get-ChildItem (Join-Path $env:LOCALAPPDATA 'Microsoft\WinGet\Packages') -Recurse -Filter redis-server.exe -ErrorAction SilentlyContinue |
            Select-Object -First 1 -ExpandProperty FullName
    }
    if (-not $redisExe) { throw 'No encontré redis-server.exe. Consulta README.md para iniciar Redis.' }
    Start-Process -FilePath $redisExe -ArgumentList '--port', '6379' -WorkingDirectory $env:TEMP -WindowStyle Hidden
    Start-Sleep -Seconds 2
}
if (-not (Test-ListeningPort 6379)) { throw 'Redis no respondió en el puerto 6379.' }
Write-Host 'Redis: activo'

if (-not (Test-ListeningPort 8000)) {
    $python = (Get-Command python -ErrorAction Stop).Source
    Start-Process -FilePath $python -ArgumentList '-m', 'uvicorn', 'backend.main:app', '--host', '127.0.0.1', '--port', '8000' -WorkingDirectory $projectRoot -WindowStyle Hidden
    Start-Sleep -Seconds 3
}
try {
    $response = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/' -UseBasicParsing -TimeoutSec 5
    if ($response.StatusCode -ne 200 -or $response.Content -notmatch 'Panel de sensores') {
        throw 'El puerto 8000 está ocupado por otra aplicación.'
    }
} catch {
    throw "El backend no respondió. Instala las dependencias con: python -m pip install -r requirements.txt. Detalle: $($_.Exception.Message)"
}
Write-Host 'Panel local: http://127.0.0.1:8000/'
Write-Host 'API: http://127.0.0.1:8000/docs'

if ($Public) {
    $cloudflared = (Get-Command cloudflared -ErrorAction SilentlyContinue).Source
    if (-not $cloudflared) {
        $cloudflared = Join-Path ${env:ProgramFiles(x86)} 'cloudflared\cloudflared.exe'
    }
    if (-not (Test-Path $cloudflared)) { throw 'No encontré cloudflared.exe.' }
    Write-Host 'Iniciando túnel temporal. Copia la nueva URL que aparecerá y mantén esta terminal abierta.'
    & $cloudflared tunnel --url http://127.0.0.1:8000 --no-autoupdate
}
