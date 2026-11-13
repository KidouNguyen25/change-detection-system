param([string]$Zip = 'C:\cds_deploy_new.zip')
$ErrorActionPreference = 'Stop'
$root = 'C:\cds'; $bk = 'C:\cds_backup'; $ts = Get-Date -Format 'yyyyMMdd-HHmmss'
New-Item -ItemType Directory -Force $bk | Out-Null
$uv = "$root\bin\uv.exe"

# Cau hinh hien co (khong in gia tri bi mat)
foreach ($l in (Get-Content "$root\run.cmd")) { if ($l -match '^set ([A-Z_]+)=(.*)$') { Set-Item -Path "env:$($Matches[1])" -Value $Matches[2] } }

Write-Host "0. Kiem tra truoc"
$free = [int]((Get-PSDrive C).Free / 1GB)
Write-Host "   o C con $free GB"
if ($free -lt 2) { throw "o C con duoi 2 GB, dung" }
if ((Get-Service postgresql-x64-18).Status -ne 'Running') { throw "PostgreSQL khong chay, dung" }
$h0 = Invoke-RestMethod http://localhost:8765/api/health
if ($h0.status -ne 'ok') { throw "health truoc khi deploy khong ok" }
Write-Host ("   health truoc: version {0}, database {1}" -f $h0.version, $h0.database)

Write-Host "1. Sao luu CSDL va run.cmd"
$pgdump = (Get-ChildItem 'C:\Program Files\PostgreSQL\*\bin\pg_dump.exe' | Select-Object -First 1).FullName
$u = [Uri]($env:CDS_DATABASE_URL -replace '^postgresql://','http://')
$ui = $u.UserInfo.Split(':'); $env:PGPASSWORD = $ui[1]
$dump = "$bk\cds_$ts.dump"
& $pgdump -h $u.Host -p $u.Port -U $ui[0] -d ($u.AbsolutePath.TrimStart('/')) -Fc -f $dump
if ($LASTEXITCODE -ne 0 -or -not (Test-Path $dump)) { throw "pg_dump that bai" }
Remove-Item env:PGPASSWORD
Write-Host ("   dump {0} KB" -f [int]((Get-Item $dump).Length/1KB))
$runBk = "$bk\run_$ts.cmd"
Copy-Item "$root\run.cmd" $runBk

Write-Host "2. Dam bao CDS_SECRETS_KEY (khoa chu ma hoa), khong in gia tri"
$run = Get-Content "$root\run.cmd"
if (-not ($run | Select-String '^set CDS_SECRETS_KEY=')) {
  $b = New-Object byte[] 32; [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
  $key = [Convert]::ToBase64String($b).Replace('+','-').Replace('/','_')
  $out = @(); foreach ($line in $run) { if ($line -match '^cd /d') { $out += "set CDS_SECRETS_KEY=$key" }; $out += $line }
  $out | Set-Content "$root\run.cmd" -Encoding ASCII
  Write-Host "   da tao khoa moi trong run.cmd"
} else { Write-Host "   da co khoa trong run.cmd" }
icacls "$root\run.cmd" /inheritance:r /grant 'SYSTEM:(F)' /grant 'Administrators:(F)' /grant 'cdsapp:(RX)' | Out-Null

Write-Host "3. Dung CDSWeb"
Stop-ScheduledTask -TaskName CDSWeb
Start-Sleep 3
Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }

$old = "$bk\app_old_$ts"
try {
  Write-Host "4. Doi ma nguon cu sang $old, giai nen ban moi"
  Move-Item "$root\app" $old
  Expand-Archive $Zip "$root\app" -Force

  Write-Host "5. uv sync (kem earth-engine)"
  $env:UV_PROJECT_ENVIRONMENT = "$root\venv"; $env:UV_PYTHON_INSTALL_DIR = "$root\python"
  Push-Location "$root\app"
  & $uv sync --no-dev --extra earth-engine --python 3.12
  if ($LASTEXITCODE -ne 0) { throw "uv sync that bai" }

  Write-Host "6. init-db"
  & $uv run --no-sync cds init-db
  if ($LASTEXITCODE -ne 0) { throw "init-db that bai" }
  Pop-Location

  Write-Host "7. Quyen cdsapp cho ma nguon, venv va du lieu (bai hoc loi .pth)"
  icacls "$root\app" /grant 'cdsapp:(OI)(CI)RX' /T /C | Out-Null
  icacls "$root\venv" /grant 'cdsapp:(OI)(CI)RX' /T /C | Out-Null
  icacls "$root\venv" /inheritance:e /T /C | Out-Null

  Write-Host "8. Khoi dong"
  Start-ScheduledTask -TaskName CDSWeb
  $ok = $false
  foreach ($i in 1..25) { Start-Sleep 3; try { $h = Invoke-RestMethod http://localhost:8765/api/health; if ($h.status -eq 'ok') { $ok = $true; break } } catch {} }
  if (-not $ok) { throw "health khong ok" }
  $paths = (Invoke-RestMethod http://localhost:8765/openapi.json).paths.PSObject.Properties.Name
  foreach ($need in '/api/sentinel2/pair','/api/profile/earth-engine','/api/jobs') { if ($paths -notcontains $need) { throw "thieu route $need" } }
  Write-Host ("OK: version {0}, database {1}, {2} route" -f $h.version, $h.database, $paths.Count)
}
catch {
  Write-Host "LOI: $_ -- quay lui"
  try { Pop-Location } catch {}
  Stop-ScheduledTask -TaskName CDSWeb -ErrorAction SilentlyContinue
  Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
  if (Test-Path "$root\app") { Remove-Item "$root\app" -Recurse -Force }
  Move-Item $old "$root\app"
  Copy-Item $runBk "$root\run.cmd" -Force
  icacls "$root\venv" /grant 'cdsapp:(OI)(CI)RX' /T /C | Out-Null
  Start-ScheduledTask -TaskName CDSWeb
  Write-Host "Da khoi phuc ma cu va run.cmd. CSDL co the da them bang moi (an toan)."
  exit 1
}
