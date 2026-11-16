# cdisk_health_check.ps1
# C-drive read-only health check.
# WHAT IT DOES: reports disk free space, lists big files (>200MB) under the
#   user profile, classifies them, and prints offload-to-D: commands.
# WHAT IT NEVER DOES: deletes nothing, moves nothing, changes no environment
#   variable, writes no file. Pure read + print.
# USAGE: right-click -> Run with PowerShell, or:
#   powershell -ExecutionPolicy Bypass -File cdisk_health_check.ps1
# NOTE: output is intentionally English so the file stays 7-bit ASCII and runs
#   correctly on Windows PowerShell 5.1 without a UTF-8 BOM.

$ErrorActionPreference = 'SilentlyContinue'

# --- 1) Disk water level ---
$d = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
$tot  = [math]::Round($d.Size / 1GB, 2)
$free = [math]::Round($d.FreeSpace / 1GB, 2)
$pct  = [math]::Round($d.FreeSpace / $d.Size * 100, 1)
Write-Output "=== C: HEALTH CHECK ==="
Write-Output ("Total={0}GB  Free={1}GB  FreePercent={2}%" -f $tot, $free, $pct)
if ($pct -lt 15) {
    Write-Output "WARNING: free space is below the 15% red line; consider clean-up."
} else {
    Write-Output "OK: free space is above the 15% red line."
}

# --- 2) Big files (>200MB) under user profile, excluding cloud-sync dirs ---
Write-Output "=== BIG FILES (>200MB) ==="
# Exclude by top-level directory name first (these are cloud-sync / dev dirs
# that must not even be opened; reading their files can trigger re-download).
$skipDir = 'WPS_cloud|WPSDrive|Nutstore|OneDrive|Dropbox|iCloud|cloudmusic|cloudbase'
# Full-path exclusion catches cloud caches buried deeper (e.g. DriveFS).
$exPath = 'WPS_cloud|WPSDrive|wps_drive|OneDrive|GoogleDriveSync|Google_Drive|BaiduSyncdisk|BaiduNetdisk|Dropbox|iCloud|Nutstore|AliYunDrive|aDrive|Quark|115|Cloud|Sync'
$dirs = Get-ChildItem $env:USERPROFILE -Directory -Force -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -notmatch $skipDir }
$top = @()
foreach ($dir in $dirs) {
    Write-Output ("SCAN {0}" -f $dir.Name)
    $files = Get-ChildItem $dir.FullName -Recurse -File -Force -ErrorAction SilentlyContinue |
        Where-Object { $_.Length -gt 200MB -and $_.FullName -notmatch $exPath }
    foreach ($f in $files) {
        $top += [pscustomobject]@{
            MB  = [math]::Round($f.Length / 1MB, 1)
            Path = $f.FullName
        }
    }
}
$top | Sort-Object MB -Descending | Select-Object -First 25 | ForEach-Object {
    Write-Output ("{0} MB  {1}" -f $_.MB, $_.Path)
}
Write-Output "SCAN_DONE"

# --- 3) Classification (informational only, no action) ---
Write-Output "=== CLASSIFICATION ==="
Write-Output "Safe-to-clear (low risk): Temp old files, uv/pnpm/npm/pip cache, thumbnails."
Write-Output "Personal/work data (do NOT auto-delete): Ditto.db, Trae database.db, Edge ExtensionActivityEdge, whisper *.pt."
Write-Output "System (do NOT manual-delete): hiberfil.sys, pagefile.sys, WinSxS, Windows.old."

# --- 4) Offload commands (print ONLY, never executed) ---
Write-Output "=== OFFLOAD CACHE TO D: (print only - run yourself) ==="
Write-Output 'pip config set global.cache-dir D:\cache\pip'
Write-Output 'setx UV_CACHE_DIR "D:\cache\uv"'
Write-Output 'setx npm_config_cache "D:\cache\npm"'
Write-Output 'conda config --add pkgs_dirs D:\cache\conda\pkgs'
Write-Output 'mklink /J "C:\Users\%USERNAME%\.cache" "D:\cache\appcache"   # after copying contents to D:'
Write-Output "=== END (read-only, nothing modified) ==="
