$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $pythonPath)) { throw 'Create the project .venv first.' }
$action = New-ScheduledTaskAction -Execute $pythonPath -Argument '-X utf8 -m daily_update' -WorkingDirectory $projectRoot
$trigger = New-ScheduledTaskTrigger -Daily -At '09:00'
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
$userName = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$principal = New-ScheduledTaskPrincipal -UserId $userName -LogonType Interactive -RunLevel Limited
Register-ScheduledTask -TaskName 'NEXTUP-Daily-Catalog' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Description 'Refresh NEXTUP public contest catalog daily at 09:00 local time (Korea PC); catch up after login.' -Force | Select-Object TaskName,State
