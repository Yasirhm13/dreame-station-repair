$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$PyInstaller = Join-Path $Root ".venv\Scripts\pyinstaller.exe"
if (-not (Test-Path $PyInstaller)) {
    $PyInstaller = "pyinstaller"
}

& $PyInstaller --noconfirm --clean --onefile --windowed `
    --name DreameStationRepair `
    --version-file (Join-Path $Root "build\version_info.txt") `
    --paths (Join-Path $Root "app_src") `
    --collect-data certifi `
    --collect-submodules paho.mqtt `
    --collect-submodules miio `
    --collect-submodules Crypto `
    --collect-submodules cryptography `
    --collect-submodules OpenSSL `
    --distpath (Join-Path $Root "dist") `
    --workpath (Join-Path $Root "build") `
    --specpath (Join-Path $Root "build") `
    (Join-Path $Root "app_src\dreame_station_repair.py")
