param(
    [string]$RepoRoot = (Get-Location).Path,
    [string]$SdkVersion = "8.5.3",
    [string]$SdkSha256 = "",
    [string]$Python = "py -3.12"
)

$ErrorActionPreference = "Stop"
$PortRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$RepoRoot = (Resolve-Path $RepoRoot).Path
$BuildRoot = Join-Path $PortRoot "build"
$Venv = Join-Path $BuildRoot ".venv-build"
$Dist = Join-Path $BuildRoot "dist"
$Work = Join-Path $BuildRoot "work"
$SdkZip = Join-Path $BuildRoot "renpy-$SdkVersion-sdk.zip"
$SdkDir = Join-Path $BuildRoot "renpy-$SdkVersion-sdk"
$out = Join-Path $Dist "LinguaForge"

Write-Host "LinguaForge Windows build"
Write-Host "  repo: $RepoRoot"
Write-Host "  port: $PortRoot"

if (-not (Test-Path (Join-Path $RepoRoot "pyproject.toml"))) {
    throw "RepoRoot no contiene pyproject.toml: $RepoRoot"
}

if (Test-Path $Venv) { Remove-Item -Recurse -Force $Venv }
Invoke-Expression "$Python -m venv `"$Venv`""
$Py = Join-Path $Venv "Scripts\python.exe"
& $Py -m pip install --upgrade pip
& $Py -m pip install -r (Join-Path $BuildRoot "requirements-windows.txt")
& $Py -m pip install -e $RepoRoot
& $Py -m pip install "pyinstaller==6.16.0"
# El instalador de modelos se ejecuta aparte:
#   $Py scripts\install_models.py --model base


if (-not $SdkSha256) {
    Write-Warning "SdkSha256 vacío: se omite la comprobación de integridad. Define -SdkSha256 en CI."
}
if (-not (Test-Path $SdkZip)) {
    $url = "https://www.renpy.org/dl/$SdkVersion/renpy-$SdkVersion-sdk.zip"
    Write-Host "Descargando $url"
    Invoke-WebRequest -Uri $url -OutFile $SdkZip
}
if ($SdkSha256) {
    $hash = (Get-FileHash -Algorithm SHA256 $SdkZip).Hash.ToLowerInvariant()
    if ($hash -ne $SdkSha256.ToLowerInvariant()) {
        throw "SHA-256 del SDK no coincide: $hash"
    }
}
if (-not (Test-Path $SdkDir)) {
    Expand-Archive -Path $SdkZip -DestinationPath $BuildRoot -Force
}
$rootSdk = Get-ChildItem -Path $BuildRoot -Directory -Filter "renpy-*-sdk" |
    Sort-Object Name | Select-Object -First 1
if (-not $rootSdk) { throw "No se encontró el SDK extraído" }

if (Test-Path $Dist) { Remove-Item -Recurse -Force $Dist }
New-Item -ItemType Directory -Force -Path $Dist | Out-Null

$env:LF_PROJECT_ROOT = $RepoRoot
$env:LF_PORT_ROOT = $PortRoot
& $Py -m PyInstaller --noconfirm --clean `
    --distpath $Dist --workpath $Work `
    (Join-Path $BuildRoot "LinguaForge.spec")

New-Item -ItemType Directory -Force -Path (Join-Path $out "sdks") | Out-Null
Copy-Item -Recurse -Force $rootSdk.FullName (Join-Path $out "sdks")
Copy-Item -Force (Join-Path $PortRoot "models") (Join-Path $out "models") -Recurse
Copy-Item -Force (Join-Path $PortRoot "launchers") (Join-Path $out "launchers") -Recurse
Copy-Item -Force (Join-Path $PortRoot "LEEME.md") $out
Copy-Item -Force (Join-Path $PortRoot "PRUEBAS_WINDOWS.md") $out
Copy-Item -Force (Join-Path $PortRoot "AUDITORIA.md") $out

$zip = Join-Path $Dist "LinguaForge-windows.zip"
if (Test-Path $zip) { Remove-Item -Force $zip }
Compress-Archive -Path $out -DestinationPath $zip

Write-Host "Listo: $zip"
Write-Host "Prueba en Windows con PRUEBAS_WINDOWS.md"
