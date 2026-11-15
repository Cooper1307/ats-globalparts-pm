# disable_startup_tasks.ps1 - disable scheduled tasks (RUN AS ADMINISTRATOR)
# Reversible: writes tasks_backup.json + rollback_tasks.ps1 into startup_backup\
$ErrorActionPreference = 'SilentlyContinue'
$base = "D:\MyData\projects\02_独立站\C盘清理\startup_backup"
New-Item -ItemType Directory -Force -Path $base | Out-Null

$taskPatterns = @('GoogleDrive','OneDrive','Autodesk','Logi','Foxit','PDF24','Jianying','stepfun','MultiTerm')
$backup = @()
$report = @()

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

$taskBackupPath = Join-Path $base 'tasks_backup.json'
$backup | ConvertTo-Json -Depth 3 | Set-Content -Path $taskBackupPath -Encoding UTF8

$rb = @()
$rb += "# Rollback for scheduled tasks disable"
$rb += '$base = "{0}"' -f $base
$rb += '$backup = Get-Content (Join-Path $base ''tasks_backup.json'') -Raw | ConvertFrom-Json'
$rb += 'foreach($r in $backup){'
$rb += '  if($r.kind -eq ''Task''){ try { Enable-ScheduledTask -TaskName $r.name -TaskPath $r.path | Out-Null; Write-Output (''Restored task ''+$r.name) } catch { Write-Output (''ERR task ''+$r.name+'' ''+$_.Exception.Message) } }'
$rb += '}'
$rb += "Write-Output 'Task rollback complete.'"
Set-Content -Path (Join-Path $base 'rollback_tasks.ps1') -Value ($rb -join "`n") -Encoding UTF8

Write-Output "=== SCHEDULED TASK DISABLE REPORT ==="
$report | ForEach-Object { Write-Output $_ }
Write-Output "=== TASK BACKUP SAVED ==="
Write-Output $taskBackupPath
Write-Output ("Total tasks handled: "+$backup.Count)
