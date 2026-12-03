$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$python = Join-Path $projectRoot ".venv\Scripts\python.exe"
$envFile = Join-Path $projectRoot ".env"
$envExample = Join-Path $projectRoot ".env.example"

function Assert-Command {
    param([Parameter(Mandatory = $true)][string]$Name)

    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found. Install it and try again."
    }
}

function Quote-PowerShellString {
    param([Parameter(Mandatory = $true)][string]$Value)

    return "'" + $Value.Replace("'", "''") + "'"
}

function Start-ServiceWindow {
    param(
        [Parameter(Mandatory = $true)][string]$Title,
        [Parameter(Mandatory = $true)][string]$Command
    )

    $rootLiteral = Quote-PowerShellString $projectRoot
    $titleLiteral = Quote-PowerShellString $Title
    $serviceScript = @"
Set-Location -LiteralPath $rootLiteral
`$Host.UI.RawUI.WindowTitle = $titleLiteral
Write-Host "Starting $Title..."
$Command
"@
    $encodedCommand = [Convert]::ToBase64String(
        [Text.Encoding]::Unicode.GetBytes($serviceScript)
    )
    Start-Process `
        -FilePath (Join-Path $PSHOME "powershell.exe") `
        -ArgumentList @("-NoExit", "-EncodedCommand", $encodedCommand) `
        -WindowStyle Normal | Out-Null
}

function Wait-ForHttp {
    param(
        [Parameter(Mandatory = $true)][string]$Url,
        [Parameter(Mandatory = $true)][string]$ServiceName,
        [int]$TimeoutSeconds = 45
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $null = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2
            return
        }
        catch {
            Start-Sleep -Seconds 1
        }
    }

    throw "$ServiceName did not become ready at $Url. Check its PowerShell window for errors."
}

Set-Location -LiteralPath $projectRoot

Assert-Command "docker"
Assert-Command "npm.cmd"

foreach ($port in @(8000, 8001, 5173)) {
    $listener = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($listener) {
        $process = Get-CimInstance Win32_Process -Filter "ProcessId = $($listener.OwningProcess)"
        $processName = if ($process) { $process.Name } else { "unknown process" }
        throw "Port $port is already used by PID $($listener.OwningProcess) ($processName). Stop that service yourself, then rerun this script."
    }
}

if (-not (Test-Path -LiteralPath $envFile)) {
    if (-not (Test-Path -LiteralPath $envExample)) {
        throw "Neither .env nor .env.example exists in $projectRoot."
    }
    Copy-Item -LiteralPath $envExample -Destination $envFile
    Write-Warning "Created .env from .env.example. Review its development database password and add GEMINI_API_KEY before using Gemini."
}

if (-not (Test-Path -LiteralPath $python)) {
    Assert-Command "py.exe"
    & py.exe -3.12 -m venv (Join-Path $projectRoot ".venv")
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create .venv. Install Python 3.12 and try again."
    }
    & $python -m pip install -r (Join-Path $projectRoot "requirements.txt")
    if ($LASTEXITCODE -ne 0) {
        throw "Installing Python dependencies failed."
    }
}

if (-not (Test-Path -LiteralPath (Join-Path $projectRoot "node_modules"))) {
    $npm = (Get-Command "npm.cmd").Source
    Push-Location $projectRoot
    try {
        & $npm install
        if ($LASTEXITCODE -ne 0) {
            throw "Installing JavaScript dependencies failed."
        }
    }
    finally {
        Pop-Location
    }
}

Write-Host "Starting PostgreSQL..."
& docker compose up -d postgres
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose could not start PostgreSQL. Make sure Docker Desktop is running."
}

$databaseDeadline = (Get-Date).AddSeconds(90)
$databaseHealthy = $false
while ((Get-Date) -lt $databaseDeadline) {
    $health = & docker inspect --format "{{.State.Health.Status}}" llmtrace-postgres 2>$null
    if ($LASTEXITCODE -eq 0 -and $health -eq "healthy") {
        $databaseHealthy = $true
        break
    }
    Start-Sleep -Seconds 2
}
if (-not $databaseHealthy) {
    & docker compose ps
    throw "PostgreSQL did not become healthy within 90 seconds."
}

Write-Host "Applying database migrations..."
& $python -m alembic upgrade head
if ($LASTEXITCODE -ne 0) {
    throw "Database migrations failed."
}

$pythonLiteral = Quote-PowerShellString $python
$apiCommand = "& $pythonLiteral -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload"
Start-ServiceWindow -Title "LLMTrace API" -Command $apiCommand
Wait-ForHttp -Url "http://127.0.0.1:8000/health" -ServiceName "LLMTrace API"

$npmLiteral = Quote-PowerShellString (Get-Command "npm.cmd").Source
$dashboardCommand = "& $npmLiteral run dev -- --host 127.0.0.1 --strictPort"
Start-ServiceWindow -Title "LLMTrace Dashboard" -Command $dashboardCommand
Wait-ForHttp -Url "http://127.0.0.1:5173" -ServiceName "Dashboard"

$playgroundCommand = "& $pythonLiteral -m uvicorn examples.gemini_playground.app:app --host 127.0.0.1 --port 8001 --reload"
Start-ServiceWindow -Title "LLMTrace Gemini Playground" -Command $playgroundCommand
Wait-ForHttp -Url "http://127.0.0.1:8001" -ServiceName "Gemini playground"

Write-Host ""
Write-Host "LLMTrace is ready:"
Write-Host "  Dashboard:         http://127.0.0.1:5173"
Write-Host "  Applications:      http://127.0.0.1:5173/applications"
Write-Host "  Traces:            http://127.0.0.1:5173/traces"
Write-Host "  Gemini playground: http://127.0.0.1:8001"
Write-Host "  API docs:          http://127.0.0.1:8000/docs"
Write-Host "Press Ctrl+C in each service window to stop it. PostgreSQL will remain running."

Start-Process "http://127.0.0.1:5173"
Start-Process "http://127.0.0.1:8001"
