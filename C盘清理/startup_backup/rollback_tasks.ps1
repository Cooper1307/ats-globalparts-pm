# Rollback for scheduled tasks disable
$base = "D:\MyData\projects\02_独立站\C盘清理\startup_backup"
$backup = Get-Content (Join-Path $base 'tasks_backup.json') -Raw | ConvertFrom-Json
foreach($r in $backup){
  if($r.kind -eq 'Task'){ try { Enable-ScheduledTask -TaskName $r.name -TaskPath $r.path | Out-Null; Write-Output ('Restored task '+$r.name) } catch { Write-Output ('ERR task '+$r.name+' '+$_.Exception.Message) } }
}
Write-Output 'Task rollback complete.'
