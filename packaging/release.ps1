<#
.SYNOPSIS
  Recodoc 1-Click Release Builder & latest.json Manifest Updater
.EXAMPLE
  .\packaging\release.ps1 -Version "1.2.6" -BaseUrl "https://YOUR_ID.github.io/recodoc" -Notes "Release notes"
#>
param(
    [Parameter(Mandatory = $true)]
    [string]$Version,
    [string]$BaseUrl = "",
    [string]$Notes = "Stability and performance improvements"
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "[1/5] Updating APP_VERSION to $Version ..." -ForegroundColor Cyan
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$updaterPath = Join-Path $root "domain\updater.py"
$updaterText = (Get-Content $updaterPath -Raw -Encoding UTF8) -replace 'APP_VERSION = "[^"]+"', "APP_VERSION = `"$Version`""
[System.IO.File]::WriteAllText($updaterPath, $updaterText, $utf8NoBom)

$issPath = "packaging\Recodoc.iss"
$issText = Get-Content $issPath -Raw -Encoding UTF8
$issText = $issText -replace 'AppVersion=[0-9\.]+', "AppVersion=$Version"
$issText = $issText -replace 'AppVerName=Recodoc [0-9\.]+', "AppVerName=Recodoc $Version"
$issText = $issText -replace 'OutputBaseFilename=Recodoc_Setup_v[0-9\.]+', "OutputBaseFilename=Recodoc_Setup_v$Version"
$issText = $issText -replace 'Recodoc [0-9]+\.[0-9]+\.[0-9]+', "Recodoc $Version"
$issText | Set-Content $issPath -Encoding UTF8

Write-Host "[2/5] Building Recodoc.exe via clean venv ..." -ForegroundColor Cyan
$venvPy = "C:\Users\neff\.gemini\antigravity\brain\e4df2b08-fda9-4aa2-be85-2326eb12b7a8\scratch\venv_recodoc_build\Scripts\python.exe"
if (-not (Test-Path $venvPy)) { $venvPy = "python" }

$stageDist = Join-Path $env:TEMP "recodoc_release_dist"
$stageBuild = Join-Path $env:TEMP "recodoc_release_build"
Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $stageDist, $stageBuild

& $venvPy -m PyInstaller --noconfirm --clean --onedir --windowed --name Recodoc `
    --distpath $stageDist --workpath $stageBuild `
    --icon assets\recodoc.ico --add-data "assets;assets" `
    --collect-all faster_whisper --collect-all ctranslate2 --collect-all tokenizers `
    --collect-all sounddevice --collect-all keyring `
    --hidden-import keyring.backends.Windows --hidden-import tzdata `
    --exclude-module tkinter --exclude-module PySide6.QtWebEngineCore `
    --exclude-module PySide6.QtWebEngineWidgets --exclude-module PySide6.QtQml `
    --exclude-module PySide6.QtQuick --exclude-module PySide6.Qt3DCore `
    --exclude-module hf_xet --exclude-module PySide6.QtNetwork `
    --exclude-module PySide6.QtPdf --exclude-module PySide6.QtOpenGL `
    --exclude-module PySide6.QtQuickWidgets `
    Recodoc.pyw
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Copy-Item "packaging\setup_ollama.bat" "$stageDist\Recodoc\setup_ollama.bat" -Force

# Prune unused Qt / optional dependencies to minimize installer footprint
$bundleDir = Join-Path $stageDist "Recodoc"
$preMb = [math]::Round(((Get-ChildItem $bundleDir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB), 1)
$int = Join-Path $bundleDir "_internal"
$qt = Join-Path $int "PySide6"

$pruneTargets = @(
    "$qt\opengl32sw.dll", "$qt\Qt6Quick.dll", "$qt\Qt6Qml.dll", "$qt\Qt6QmlModels.dll",
    "$qt\Qt6QmlMeta.dll", "$qt\Qt6QmlWorkerScript.dll", "$qt\Qt6VirtualKeyboard.dll",
    "$qt\Qt6Pdf.dll", "$qt\Qt6Network.dll", "$qt\QtNetwork.pyd",
    "$qt\plugins\platforminputcontexts", "$qt\plugins\tls", "$qt\plugins\networkinformation",
    "$qt\plugins\generic", "$qt\plugins\platforms\qdirect2d.dll", "$qt\plugins\platforms\qminimal.dll",
    "$int\hf_xet"
)
foreach ($t in $pruneTargets) {
    Remove-Item -Force -Recurse -ErrorAction SilentlyContinue $t
}
$keepImg = @("qico.dll", "qsvg.dll", "qjpeg.dll")
$imgDir = "$qt\plugins\imageformats"
if (Test-Path $imgDir) {
    Get-ChildItem $imgDir -File | Where-Object { $keepImg -notcontains $_.Name } | Remove-Item -Force -ErrorAction SilentlyContinue
}
$trDir = "$qt\translations"
if (Test-Path $trDir) {
    Get-ChildItem $trDir -File | Where-Object { $_.Name -notlike "*_ko.qm" } | Remove-Item -Force -ErrorAction SilentlyContinue
}

$postMb = [math]::Round(((Get-ChildItem $bundleDir -Recurse -File | Measure-Object Length -Sum).Sum / 1MB), 1)
Write-Host "Bundle pruned: $preMb MB -> $postMb MB" -ForegroundColor Yellow

Write-Host "[3/5] Compiling Recodoc_Setup_v$Version.exe with Inno Setup ..." -ForegroundColor Cyan
$iscc = "C:\Users\neff\AppData\Local\Programs\Antigravity IDE\resources\app\node_modules\innosetup\bin\ISCC.exe"
$tmpIss = Join-Path $stageBuild "Recodoc_release.iss"
$issCompiled = (Get-Content $issPath -Raw -Encoding UTF8) `
    -replace 'SetupIconFile=\.\.\\assets\\recodoc\.ico', "SetupIconFile=$root\assets\recodoc.ico" `
    -replace 'WizardImageFile=\.\.\\assets\\setup_wizard_sidebar\.bmp', "WizardImageFile=$root\assets\setup_wizard_sidebar.bmp" `
    -replace 'WizardSmallImageFile=\.\.\\assets\\setup_wizard_small\.bmp', "WizardSmallImageFile=$root\assets\setup_wizard_small.bmp" `
    -replace '\.\.\\dist\\Recodoc\\\*', "$stageDist\Recodoc\*"
$issCompiled | Set-Content $tmpIss -Encoding UTF8
& $iscc "/O$root\dist" $tmpIss
Remove-Item -Force -ErrorAction SilentlyContinue "Recodoc.spec"

$setupFile = Join-Path $root "dist\Recodoc_Setup_v$Version.exe"
$hash = (Get-FileHash $setupFile -Algorithm SHA256).Hash.ToLower()
$sizeMb = [math]::Round((Get-Item $setupFile).Length / 1MB, 2)

Write-Host "[4/5] Updating web/latest.json (SHA-256: $hash, ${sizeMb} MB) ..." -ForegroundColor Cyan
$downloadUrl = if ($BaseUrl) { "$($BaseUrl.TrimEnd('/'))/Recodoc_Setup_v$Version.exe" } else { "./downloads/Recodoc_Setup_v$Version.exe" }
$manifest = [ordered]@{
    version      = $Version
    released_at  = (Get-Date -Format "yyyy-MM-dd")
    size_mb      = $sizeMb
    download_url = $downloadUrl
    sha256       = $hash
    notes        = $Notes
}
$manifest | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $root "web\latest.json") -Encoding UTF8

Write-Host "[5/5] Release v$Version ready!" -ForegroundColor Green
Write-Host "  Installer : $setupFile ($sizeMb MB)"
Write-Host "  SHA-256   : $hash"
Write-Host "  Manifest  : $root\web\latest.json"
