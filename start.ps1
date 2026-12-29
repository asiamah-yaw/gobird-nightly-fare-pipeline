# Starts the stack and waits until every service is healthy.
# This is only a convenience: "docker compose up -d" works without it.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

if (-not (Test-Path .env)) {
    Write-Host 'There is no .env file. Copy .env.example to .env and fill in every blank first.'
    exit 1
}
foreach ($name in 'POSTGRES_USER', 'POSTGRES_PASSWORD', 'PAGE_DB_PASSWORD') {
    if (-not (Select-String -Path .env -Pattern "^$name=[A-Za-z0-9_-]+\s*$" -Quiet)) {
        Write-Host "$name in .env is blank or has a symbol. Use only letters, digits, - and _."
        exit 1
    }
}
docker info --format '{{.ServerVersion}}' | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Host 'Docker is not running. Start Docker Desktop first.'; exit 1 }

docker compose up -d
if ($LASTEXITCODE -ne 0) { Write-Host 'docker compose could not start the stack. If airflow-init is named above, Airflow could not reach its database: check POSTGRES_USER and POSTGRES_PASSWORD in .env.'; exit 1 }

$deadline = (Get-Date).AddMinutes(8)
do {
    Start-Sleep -Seconds 10
    $services = docker compose ps -a --format json | ForEach-Object { $_ | ConvertFrom-Json }
    foreach ($service in $services) {
        $restarts = [int](docker inspect --format '{{.RestartCount}}' $service.ID)
        if ($restarts -gt 0) {
            Write-Host "$($service.Service) has crashed and restarted. Read why with: docker compose logs --tail 50 $($service.Service)"
            exit 1
        }
    }
    $waiting = @($services | Where-Object { $_.Health -and $_.Health -ne 'healthy' })
    Write-Host ("{0:HH:mm:ss}  still starting: {1}" -f (Get-Date), (($waiting.Service) -join ', '))
} while ($waiting.Count -gt 0 -and (Get-Date) -lt $deadline)

docker compose ps
if ($waiting.Count -gt 0) { Write-Host 'Some services are not healthy yet.'; exit 1 }
Write-Host 'Every service is healthy.'
