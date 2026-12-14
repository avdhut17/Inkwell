# Delegates to run.bat: PowerShell 5.1 mangles native-command arguments,
# which corrupts Python launcher command lines (MZ SyntaxError symptom).
# cmd.exe (via the batch file) passes arguments correctly.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
Remove-Item Env:VIRTUAL_ENV -ErrorAction SilentlyContinue
& cmd.exe /c ".\run.bat"
