# identify_procs.ps1 - find processes likely holding .workbuddy / .accio open
$procs=Get-CimInstance Win32_Process -EA SilentlyContinue
Write-Output '--- name/cmdline match workbuddy|accio ---'
$hits=$procs | Where-Object { ($_.Name -match 'workbuddy|accio') -or (($_.CommandLine -ne $null) -and ($_.CommandLine -match 'workbuddy|accio')) }
if($hits){ $hits | ForEach-Object { Write-Output ("PID={0} Name={1}" -f $_.ProcessId,$_.Name) } } else { Write-Output 'none by name/cmdline' }
Write-Output '--- candidate AI-tool/runtime processes ---'
$procs | Where-Object { $_.Name -match 'node|python|code|electron|accio|workbuddy|trae|cursor|app' } | ForEach-Object { Write-Output ("PID={0} Name={1}" -f $_.ProcessId,$_.Name) }
