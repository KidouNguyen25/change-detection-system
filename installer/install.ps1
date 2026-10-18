# NDVI Change installer for Windows.
#  1. Finds every QGIS / OSGeo4W installation on this machine.
#  2. Checks earthengine-api in each one's Python; installs it with that Python's pip if missing.
#  3. Logs in to Google Earth Engine once if no saved credentials exist.
#  4. Copies the plugin into every QGIS user profile (or -QgisProfile) and enables it.
# Messages are ASCII on purpose: Windows PowerShell 5.1 misreads UTF-8 scripts without BOM.

param(
    [string]$PluginZip = "",
    [string]$QgisProfile = "",
    [switch]$SkipLogin,
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$PluginName = "ndvi_change"

function Write-Step($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }

function Find-QgisRoots {
    $candidates = New-Object System.Collections.Generic.List[string]

    $uninstallKeys = @(
        "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*",
        "HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*",
        "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*"
    )
    foreach ($key in $uninstallKeys) {
        Get-ItemProperty $key -ErrorAction SilentlyContinue |
            Where-Object { $_.DisplayName -like "QGIS*" -or $_.DisplayName -like "OSGeo4W*" } |
            ForEach-Object {
                if ($_.InstallLocation) { $candidates.Add($_.InstallLocation) }
                elseif ($_.UninstallString) { $candidates.Add((Split-Path ($_.UninstallString.Trim('"')) -Parent)) }
            }
    }

    $parents = @($env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:LOCALAPPDATA) |
        Where-Object { $_ }
    $parents += Get-PSDrive -PSProvider FileSystem | Where-Object { $_.Free -ne $null } | ForEach-Object { $_.Root }
    foreach ($parent in $parents) {
        Get-ChildItem $parent -Directory -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -like "QGIS*" -or $_.Name -like "OSGeo4W*" } |
            ForEach-Object { $candidates.Add($_.FullName) }
    }

    $candidates |
        Where-Object { $_ -and (Test-Path (Join-Path $_ "bin\o4w_env.bat")) } |
        ForEach-Object { (Resolve-Path $_).Path.TrimEnd('\') } |
        Sort-Object -Unique
}

# Run a command inside the OSGeo4W environment of one QGIS installation.
# stderr is merged inside cmd.exe: PowerShell 5.1 turns native stderr into terminating errors.
function Invoke-O4W($root, $command) {
    $ErrorActionPreference = "Continue"
    $envBat = Join-Path $root "bin\o4w_env.bat"
    $output = & cmd.exe /d /c "call `"$envBat`" >nul 2>&1 && $command 2>&1"
    return @{ Code = $LASTEXITCODE; Output = ($output | Out-String).Trim() }
}

# Same, but output goes straight to the console (interactive steps).
function Invoke-O4WLive($root, $command) {
    $ErrorActionPreference = "Continue"
    $envBat = Join-Path $root "bin\o4w_env.bat"
    & cmd.exe /d /c "call `"$envBat`" >nul 2>&1 && $command 2>&1" | ForEach-Object { Write-Host $_ }
    return $LASTEXITCODE
}

function Get-EeVersion($root) {
    $r = Invoke-O4W $root "python -c `"import ee; print(ee.__version__)`""
    if ($r.Code -eq 0) { return $r.Output.Split("`n")[-1].Trim() }
    return $null
}

function Get-PythonVersion($root) {
    $r = Invoke-O4W $root "python -c `"import sys; print('.'.join(map(str, sys.version_info[:3])))`""
    if ($r.Code -eq 0) { return $r.Output.Split("`n")[-1].Trim() }
    return $null
}

Write-Step "Tim QGIS / OSGeo4W tren may"
$roots = @(Find-QgisRoots)
if ($roots.Count -eq 0) {
    Write-Host "Khong tim thay QGIS nao (can thu muc co bin\o4w_env.bat). Cai QGIS truoc." -ForegroundColor Red
    exit 1
}

$report = @()
foreach ($root in $roots) {
    $py = Get-PythonVersion $root
    $ee = if ($py) { Get-EeVersion $root } else { $null }
    $report += [pscustomobject]@{ QGIS = $root; Python = $py; EarthEngine = $(if ($ee) { $ee } else { "CHUA CAI" }) }
}
$report | Format-Table -AutoSize | Out-String -Width 200 | Write-Host

if ($CheckOnly) { exit 0 }

Write-Step "Cai earthengine-api cho Python cua QGIS (neu thieu)"
$firstPythonRoot = $null
foreach ($row in $report) {
    if (-not $row.Python) {
        Write-Host "Bo qua $($row.QGIS): khong chay duoc Python." -ForegroundColor Yellow
        continue
    }
    if (-not $firstPythonRoot) { $firstPythonRoot = $row.QGIS }
    if ($row.EarthEngine -ne "CHUA CAI") {
        Write-Host "$($row.QGIS): da co earthengine-api $($row.EarthEngine)" -ForegroundColor Green
        continue
    }
    Write-Host "$($row.QGIS): dang cai earthengine-api ..."
    # pip installs into the QGIS site-packages when writable, otherwise into the user site
    # (%APPDATA%\Python\PythonXY), which the QGIS Python also reads. No admin rights needed.
    $r = Invoke-O4W $row.QGIS "python -m pip install --upgrade --disable-pip-version-check earthengine-api"
    $r.Output.Split("`n") | Select-Object -Last 3 | ForEach-Object { Write-Host "   $_" }
    $ee = Get-EeVersion $row.QGIS
    if ($ee) {
        $row.EarthEngine = $ee
        Write-Host "$($row.QGIS): cai xong earthengine-api $ee" -ForegroundColor Green
    } else {
        Write-Host "$($row.QGIS): cai THAT BAI, xem log o tren." -ForegroundColor Red
    }
}

Write-Step "Dang nhap Google Earth Engine"
$credentials = Join-Path $env:USERPROFILE ".config\earthengine\credentials"
if (Test-Path $credentials) {
    Write-Host "Da co thong tin dang nhap: $credentials" -ForegroundColor Green
} elseif ($SkipLogin) {
    Write-Host "Bo qua dang nhap (-SkipLogin). Co the dung file Service Account key trong plugin." -ForegroundColor Yellow
} elseif ($firstPythonRoot) {
    Write-Host "Trinh duyet se mo de dang nhap tai khoan Google co quyen Earth Engine ..."
    $null = Invoke-O4WLive $firstPythonRoot "python -m ee.cli.eecli authenticate --auth_mode=localhost"
    if (Test-Path $credentials) { Write-Host "Dang nhap xong." -ForegroundColor Green }
    else { Write-Host "Chua dang nhap duoc. Chay lai hoac dung Service Account key." -ForegroundColor Yellow }
}

Write-Step "Cai plugin vao profile QGIS"
if (-not $PluginZip) {
    # The Windows bundle (*-windows.zip) often sits in the same folder; never pick it.
    $PluginZip = Get-ChildItem $PSScriptRoot -Filter "$PluginName-*.zip" |
        Where-Object { $_.Name -notlike "*-windows.zip" } |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $PluginZip -or -not (Test-Path $PluginZip)) {
    Write-Host "Khong thay file $PluginName-*.zip canh install.ps1." -ForegroundColor Red
    exit 1
}

# Every existing profile unless -QgisProfile is given; "default" on a fresh machine.
$profilesRoot = Join-Path $env:APPDATA "QGIS\QGIS3\profiles"
$profiles = if ($QgisProfile) { @($QgisProfile) } else {
    @(Get-ChildItem $profilesRoot -Directory -ErrorAction SilentlyContinue | ForEach-Object { $_.Name })
}
if ($profiles.Count -eq 0) { $profiles = @("default") }

Add-Type -AssemblyName System.IO.Compression.FileSystem
foreach ($name in $profiles) {
    $profileDir = Join-Path $profilesRoot $name
    $pluginsDir = Join-Path $profileDir "python\plugins"
    $target = Join-Path $pluginsDir $PluginName
    New-Item -ItemType Directory -Force $pluginsDir | Out-Null
    if (Test-Path $target) { Remove-Item -Recurse -Force $target }
    [System.IO.Compression.ZipFile]::ExtractToDirectory($PluginZip, $pluginsDir)

    # Enable the plugin in QGIS3.ini ([PythonPlugins] ndvi_change=true).
    # Qt writes this file as ASCII with escapes, UTF-8 without BOM keeps it intact.
    $ini = Join-Path $profileDir "QGIS\QGIS3.ini"
    New-Item -ItemType Directory -Force (Split-Path $ini) | Out-Null
    $lines = New-Object System.Collections.Generic.List[string]
    if (Test-Path $ini) { Get-Content $ini -Encoding UTF8 | ForEach-Object { $lines.Add($_) } }
    $section = $lines.IndexOf("[PythonPlugins]")
    if ($section -lt 0) {
        $lines.Add(""); $lines.Add("[PythonPlugins]"); $lines.Add("$PluginName=true")
    } else {
        $found = $false
        for ($i = $section + 1; $i -lt $lines.Count -and -not $lines[$i].StartsWith("["); $i++) {
            if ($lines[$i] -like "$PluginName=*") { $lines[$i] = "$PluginName=true"; $found = $true }
        }
        if (-not $found) { $lines.Insert($section + 1, "$PluginName=true") }
    }
    [System.IO.File]::WriteAllLines($ini, $lines, (New-Object System.Text.UTF8Encoding $false))
    Write-Host "Profile '$name': da cai va bat plugin ($target)" -ForegroundColor Green
}
if (Get-Process -Name "qgis-bin", "qgis-ltr-bin", "qgis" -ErrorAction SilentlyContinue) {
    Write-Host "QGIS dang mo: dong QGIS roi mo lai de nap plugin." -ForegroundColor Yellow
}

Write-Step "Ket qua"
$report | Format-Table -AutoSize | Out-String -Width 200 | Write-Host
Write-Host "Mo QGIS > Processing Toolbox > NDVI Change." -ForegroundColor Cyan
