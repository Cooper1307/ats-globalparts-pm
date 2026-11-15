# Rollback for startup disable performed 2026-11-15
$base = "D:\MyData\projects\02_独立站\C盘清理\startup_backup"
$backup = Get-Content (Join-Path $base 'backup.json') -Raw | ConvertFrom-Json
foreach($r in $backup){
  if($r.kind -eq 'Registry'){ try { New-ItemProperty -Path $r.path -Name $r.name -Value $r.data -PropertyType String -Force | Out-Null; Write-Output ('Restored reg '+$r.name) } catch { Write-Output ('ERR reg '+$r.name+' '+$_.Exception.Message) } }
  if($r.kind -eq 'Service'){ try { Set-Service -Name $r.name -StartupType $r.data; Write-Output ('Restored svc '+$r.name) } catch { Write-Output ('ERR svc '+$r.name) } }
  if($r.kind -eq 'Task'){ try { Enable-ScheduledTask -TaskName $r.name -TaskPath $r.path | Out-Null; Write-Output ('Restored task '+$r.name) } catch { Write-Output ('ERR task '+$r.name) } }
  if($r.kind -eq 'StartupShortcut'){ try { Move-Item -Path $r.data -Destination (Join-Path $r.path $r.name) -Force; Write-Output ('Restored shortcut '+$r.name) } catch { Write-Output ('ERR shortcut '+$r.name) } }
}
Write-Output 'Rollback complete.'
