# disable_startups.ps1 - disable authorized startup items (user approved 2026-11-15)
# Reversible: writes backup.json + rollback.ps1 into startup_backup\
$ErrorActionPreference = 'SilentlyContinue'
$base = "D:\MyData\projects\02_独立站\C盘清理\startup_backup"
New-Item -ItemType Directory -Force -Path $base | Out-Null

$patterns = @('FoxitCapture','PDF24','MicrosoftEdgeAutoLaunch','Logi','MultiTerm','GoogleDrive','OneDrive','Jianying','stepfun','Autodesk Access')
$svcPatterns = @('Autodesk Access','Autodesk Desktop','GoogleDriveFS','OneDrive','Logi')
$taskPatterns = @('GoogleDrive','OneDrive','Autodesk','Logi','Foxit','PDF24','Jianying','stepfun','MultiTerm')
$procPatterns = @('Foxit','PDF24','OneDrive','GoogleDrive','CapCut','Jianying','Logi','MultiTerm','Autodesk','stepfun')

$backup = @()
$report = @()

# 1. Registry Run / RunOnce (current user + all users + system + HKLM + WOW64)
$runRoots = @(
  'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run',
  'HKCU:\Software\Microsoft\Windows\CurrentVersion\RunOnce'
)
try { $sids = (Get-ChildItem HKU: -ErrorAction SilentlyContinue).PSChildName } catch { $sids = @() }
foreach($sid in $sids){
  $runRoots += "HKU:\$sid\Software\Microsoft\Windows\CurrentVersion\Run"
  $runRoots += "HKU:\$sid\Software\Microsoft\Windows\CurrentVersion\RunOnce"
}
$runRoots += 'HKLM:\Software\Microsoft\Windows\CurrentVersion\Run'
$runRoots += 'HKLM:\Software\Microsoft\Windows\CurrentVersion\RunOnce'
$runRoots += 'HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run'

foreach($path in ($runRoots | Sort-Object -Unique)){
  if(-not (Test-Path $path)){ continue }
  try { $names = (Get-Item -Path $path).GetValueNames() } catch { continue }
  foreach($pname in $names){
    $matched = $false
    foreach($pat in $patterns){ if($pname -like "*$pat*"){ $matched=$true; break } }
    if(-not $matched){ continue }
    $pdata = (Get-ItemProperty -Path $path -Name $pname -ErrorAction SilentlyContinue).$pname
    $rec = [PSCustomObject]@{kind='Registry';path=$path;name=$pname;data=[string]$pdata;done=$false;error=''}
    try {
      Remove-ItemProperty -Path $path -Name $pname -Force
      $rec.done = $true
      $report += "Registry $pname @ $path -> REMOVED"
    } catch {
      $rec.error = $_.Exception.Message
      $report += "Registry $pname @ $path -> FAILED: $($_.Exception.Message)"
    }
    $backup += $rec
  }
}

# 2. Startup folders (move shortcuts to backup)
$startupDirs = @(
  [System.Environment]::GetFolderPath('Startup'),
  [System.Environment]::GetFolderPath('CommonStartup')
)
foreach($sd in $startupDirs){
  if(-not (Test-Path $sd)){ continue }
  Get-ChildItem -Path $sd -File | ForEach-Object {
    $matched=$false
    foreach($pat in $patterns){ if($_.Name -like "*$pat*"){ $matched=$true; break } }
    if(-not $matched){ continue }
    $dest = Join-Path $base $_.Name
    try {
      Move-Item -Path $_.FullName -Destination $dest -Force
      $backup += [PSCustomObject]@{kind='StartupShortcut';path=$sd;name=$_.Name;data=$dest;done=$true;error=''}
      $report += "Shortcut $($_.Name) @ $sd -> MOVED to backup"
    } catch {
      $backup += [PSCustomObject]@{kind='StartupShortcut';path=$sd;name=$_.Name;data='';done=$false;error=$_.Exception.Message}
      $report += "Shortcut $($_.Name) -> FAILED: $($_.Exception.Message)"
    }
  }
}

# 3. Services
Get-Service | ForEach-Object {
  $matched=$false
  foreach($pat in $svcPatterns){ if($_.Name -like "*$pat*" -or $_.DisplayName -like "*$pat*"){ $matched=$true; break } }
  if(-not $matched){ return }
  if($_.StartType -eq 'Disabled'){ $report += "Service $($_.Name) already disabled"; return }
  $rec = [PSCustomObject]@{kind='Service';path='';name=$_.Name;data=$_.StartType;done=$false;error=''}
  try {
    Set-Service -Name $_.Name -StartupType Disabled
    $rec.done=$true
    $report += "Service $($_.Name) (was $($_.StartType)) -> DISABLED"
  } catch {
    $rec.error=$_.Exception.Message
    $report += "Service $($_.Name) -> FAILED: $($_.Exception.Message)"
  }
  $backup += $rec
}

# 4. Scheduled tasks
try {
  Get-ScheduledTask | ForEach-Object {
    $matched=$false
    foreach($pat in $taskPatterns){ if($_.TaskName -like "*$pat*" -or $_.TaskPath -like "*$pat*"){ $matched=$true; break } }
    if(-not $matched){ return }
    if($_.State -eq 'Disabled'){ $report += "Task $($_.TaskName) already disabled"; return }
    $rec = [PSCustomObject]@{kind='Task';path=$_.TaskPath;name=$_.TaskName;data=$_.State;done=$false;error=''}
    try {
      Disable-ScheduledTask -TaskName $_.TaskName -TaskPath $_.TaskPath -ErrorAction Stop | Out-Null
      $rec.done=$true
      $report += "Task $($_.TaskName) (was $($_.State)) -> DISABLED"
    } catch {
      $rec.error=$_.Exception.Message
      $report += "Task $($_.TaskName) -> FAILED: $($_.Exception.Message)"
    }
    $backup += $rec
  }
} catch { $report += "ScheduledTask scan failed: $($_.Exception.Message)" }

# 5. Stop currently-running matching processes (best effort, no Edge)
Get-Process | ForEach-Object {
  $matched=$false
  foreach($pat in $procPatterns){ if($_.ProcessName -like "*$pat*"){ $matched=$true; break } }
  if(-not $matched){ return }
  try {
    Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
    $report += "Process $($_.ProcessName) (PID $($_.Id)) -> STOPPED"
  } catch {
    $report += "Process $($_.ProcessName) (PID $($_.Id)) -> stop failed: $($_.Exception.Message)"
  }
}

# save backup + generate rollback
$backupPath = Join-Path $base 'backup.json'
$backup | ConvertTo-Json -Depth 3 | Set-Content -Path $backupPath -Encoding UTF8

$rb = @()
$rb += "# Rollback for startup disable performed 2026-11-15"
$rb += '$base = "{0}"' -f $base
$rb += '$backup = Get-Content (Join-Path $base ''backup.json'') -Raw | ConvertFrom-Json'
$rb += 'foreach($r in $backup){'
$rb += '  if($r.kind -eq ''Registry''){ try { New-ItemProperty -Path $r.path -Name $r.name -Value $r.data -PropertyType String -Force | Out-Null; Write-Output (''Restored reg ''+$r.name) } catch { Write-Output (''ERR reg ''+$r.name+'' ''+$_.Exception.Message) } }'
$rb += '  if($r.kind -eq ''Service''){ try { Set-Service -Name $r.name -StartupType $r.data; Write-Output (''Restored svc ''+$r.name) } catch { Write-Output (''ERR svc ''+$r.name) } }'
$rb += '  if($r.kind -eq ''Task''){ try { Enable-ScheduledTask -TaskName $r.name -TaskPath $r.path | Out-Null; Write-Output (''Restored task ''+$r.name) } catch { Write-Output (''ERR task ''+$r.name) } }'
$rb += '  if($r.kind -eq ''StartupShortcut''){ try { Move-Item -Path $r.data -Destination (Join-Path $r.path $r.name) -Force; Write-Output (''Restored shortcut ''+$r.name) } catch { Write-Output (''ERR shortcut ''+$r.name) } }'
$rb += '}'
$rb += "Write-Output 'Rollback complete.'"
Set-Content -Path (Join-Path $base 'rollback.ps1') -Value ($rb -join "`n") -Encoding UTF8

Write-Output "=== DISABLE REPORT ==="
$report | ForEach-Object { Write-Output $_ }
Write-Output "=== BACKUP SAVED ==="
Write-Output $backupPath
Write-Output ("Total entries handled: "+$backup.Count)
