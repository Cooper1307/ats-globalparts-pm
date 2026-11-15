# 一键汇总入口：顺序调用 01-07，仅向 stdout 输出，不写任何文件。
# 任一段失败会记录并继续，不因单点权限不足让整轮体检作废。
# 用法：powershell -NoProfile -ExecutionPolicy Bypass -File 00-collect-all.ps1

$root = $PSScriptRoot
Write-Output ("PC HEALTH DIAGNOSTICS - READ-ONLY COLLECTION - " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
Write-Output 'No files are written, no settings are changed, no optimization is executed.'
Write-Output ''

$parts = @(
  '01-hardware-system.ps1',
  '02-storage.ps1',
  '03-thermal-drivers.ps1',
  '04-memory-processes.ps1',
  '05-startup-services.ps1',
  '06-network.ps1',
  '07-events-bsod.ps1'
)

foreach($p in $parts){
  $path = Join-Path $root $p
  Write-Output ("######## BEGIN " + $p + " ########")
  if(-not (Test-Path $path)){
    Write-Output ("SEGMENT MISSING: " + $path)
  } else {
    try {
      & $path
    } catch {
      Write-Output ("SEGMENT FAILED: " + $p + " -> " + $_.Exception.Message)
      Write-Output 'Mark the affected dimension as UNAVAILABLE in the report and continue with the rest.'
    }
  }
  Write-Output ("######## END " + $p + " ########")
  Write-Output ''
}

Write-Output ("COLLECTION FINISHED - " + (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'))
Write-Output 'Next: classify every finding as MEASURED / INFERRED / UNAVAILABLE, then use assets/report-template.md.'
