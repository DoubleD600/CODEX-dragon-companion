param([string]$Python = "python", [switch]$SkipInstall, [switch]$ReleaseMedia, [switch]$AlreadyTested)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$pythonPath = (Get-Command $Python -ErrorAction Stop).Source
$oldImports = $env:PYTHONPATH
Push-Location -LiteralPath $root
try {
    if(-not $SkipInstall) {
        & $pythonPath -m pip install -e . -r requirements-build.txt
        if($LASTEXITCODE -ne 0){throw 'Dependency installation failed'}
    }
    $env:PYTHONPATH = Join-Path $root 'src'
    & $pythonPath scripts/build_renderer.py
    if($LASTEXITCODE -ne 0){throw 'Native build failed'}
    & $pythonPath scripts/build_icon.py
    if($LASTEXITCODE -ne 0){throw 'Icon build failed'}
    if(-not $AlreadyTested) {
        & $pythonPath -m unittest discover -s tests
        if($LASTEXITCODE -ne 0){throw 'Tests failed'}
    }
    & $pythonPath -m PyInstaller --noconfirm --log-level WARN dragon-companion.spec
    if($LASTEXITCODE -ne 0){throw 'Build failed'}
    if($ReleaseMedia) {
        if(-not $SkipInstall) {
            & $pythonPath -m pip install 'imageio-ffmpeg>=0.6,<1'
            if($LASTEXITCODE -ne 0){throw 'Film encoder installation failed'}
        }
        & $pythonPath scripts/stage_show.py --film-only
        if($LASTEXITCODE -ne 0){throw 'Offline demo render failed'}
        & $pythonPath scripts/release_notes.py
        if($LASTEXITCODE -ne 0){throw 'Invalid release links'}
    }
    & $pythonPath scripts/package.py
    if($LASTEXITCODE -ne 0){throw 'Frozen check or archive failed'}
} finally {
    $env:PYTHONPATH = $oldImports
    Pop-Location
}
