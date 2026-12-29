param([string]$Venv = "", [string]$Python = "")
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not $Venv) { $Venv = Join-Path $Root ".venv" }
function Test-Interpreter([string]$Exe, [string[]]$Prefix) {
    try {
        & $Exe @Prefix -c "import sys, venv; sys.exit(0 if sys.version_info >= (3,10) else 1)" 2>$null
        return ($LASTEXITCODE -eq 0)
    } catch { return $false }
}
$Prefix = @()
if ($Python) {
    if (-not (Test-Interpreter $Python @())) { throw "Specified Python is unavailable or older than 3.10" }
} elseif ($env:PCB_AGENT_CORE_PYTHON) {
    $Python = $env:PCB_AGENT_CORE_PYTHON
    if (-not (Test-Interpreter $Python @())) { throw "PCB_AGENT_CORE_PYTHON is invalid" }
} elseif ((Get-Command python -ErrorAction SilentlyContinue) -and (Test-Interpreter "python" @())) {
    $Python = "python"
} elseif ((Get-Command py -ErrorAction SilentlyContinue) -and (Test-Interpreter "py" @("-3"))) {
    $Python = "py"; $Prefix = @("-3")
} else { throw "Install Python >=3.10 or specify -Python <path>" }
& $Python @Prefix -m venv $Venv
if ($LASTEXITCODE -ne 0) { throw "venv creation failed" }
$Core = Join-Path $Venv "Scripts\python.exe"
& $Core -m pip install -r (Join-Path $Root "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "dependency install failed" }
& $Core (Join-Path $Root "scripts\doctor.py")
exit $LASTEXITCODE
