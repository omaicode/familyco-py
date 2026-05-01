param(
    [string]$PythonBin = "python"
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$BuildScript = Join-Path $RootDir "scripts/build.py"

& $PythonBin $BuildScript --python $PythonBin @args
exit $LASTEXITCODE
