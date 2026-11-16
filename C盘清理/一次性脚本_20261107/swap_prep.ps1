# swap_prep.ps1 - STEP 2 prep: stop WorkBuddy.exe (authorized), re-sync .workbuddy copy, report AccioWork processes
# Strictly scoped: does NOT touch CodeBuddy CN.exe, AccioWork, .accio, C originals, or create junctions.

Write-Output '=== step 1: stop WorkBuddy.exe by exact image name (no /T) ==='
& taskkill /F /IM WorkBuddy.exe 2>&1 | ForEach-Object { Write-Output $_ }
Start-Sleep -Seconds 2
$wb = @(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -eq 'WorkBuddy' })
Write-Output ("WorkBuddy.exe remaining: "+$wb.Count)
$cb = @(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -like 'CodeBuddy*' })
Write-Output ("CodeBuddy CN.exe alive: "+$cb.Count+"  (must be >0 = our session safe)")

Write-Output '=== step 2: re-sync .workbuddy to D (now unlocked) ==='
$src='C:\Users\Lenovo\.workbuddy'
$dst='D:\AppData\.workbuddy'
for($i=1;$i -le 2;$i++){ & robocopy $src $dst /E /XJ /R:1 /W:1 /NFL /NDL /NP | Out-Null }
$sRel = @(Get-ChildItem $src -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { $_.FullName.Substring($src.Length) })
$dRel = @(Get-ChildItem $dst -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { $_.FullName.Substring($dst.Length) })
Write-Output ("src_files="+$sRel.Count+"  dst_files="+$dRel.Count)
$missing = @(Compare-Object $sRel $dRel | Where-Object { $_.SideIndicator -eq '<=' } | Select-Object -ExpandProperty InputObject)
Write-Output ("still missing in D: "+$missing.Count)
$missing | Select-Object -First 20 | ForEach-Object { Write-Output ("   "+$_) }

Write-Output '=== step 3: processes whose cmdline mentions accio (for you to close manually) ==='
Get-CimInstance Win32_Process -EA SilentlyContinue | Where-Object { $_.CommandLine -and $_.CommandLine -match 'accio' -and $_.Name -ne 'CodeBuddy CN.exe' } | ForEach-Object { Write-Output ("   PID={0} Name={1}" -f $_.ProcessId,$_.Name) }

Write-Output '=== drives ==='
$dv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
$cv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("D Free="+[math]::Round($dv.FreeSpace/1GB,2)+"GB  C Free="+[math]::Round($cv.FreeSpace/1GB,2)+"GB")
