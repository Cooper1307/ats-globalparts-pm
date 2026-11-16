# diag_d_top.ps1 - size every D:\ top-level item individually (per-item error handling)
$d='D:\'
Get-ChildItem $d -Force -EA SilentlyContinue | ForEach-Object {
  $name=$_.Name
  if($_.PSIsContainer){
    try { $s=(Get-ChildItem $_.FullName -Recurse -Force -EA SilentlyContinue | Measure-Object Length -Sum).Sum } catch { $s=-1 }
    $sz = if($s -ge 0){[math]::Round($s/1GB,2)} else {'ERR'}
    Write-Output ("{0} [dir] = {1} GB" -f $name, $sz)
  } else {
    Write-Output ("{0} [file] = {1} MB" -f $name, [math]::Round($_.Length/1MB,1))
  }
}
