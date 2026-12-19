# Build PDFDiffer Windows executable with PyInstaller.
# Prerequisites: project .venv with runtime deps installed (Python 3.10-3.12).
#
# Usage (from repo root):
#   .\scripts\build_exe.ps1
#   .\scripts\build_exe.ps1 -Clean
#   .\scripts\build_exe.ps1 -OneFile
#
# Output:
#   onedir (default): dist\PDFDiffer\PDFDiffer.exe
#   onefile:          dist\PDFDiffer.exe

param(
    [switch]$Clean,
    [switch]$OneFile
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
$VenvPyInstaller = Join-Path $Root ".venv\Scripts\pyinstaller.exe"

if (-not (Test-Path $VenvPython)) {
    throw "Missing .venv. Create it first: py -3.12 -m venv .venv && .\.venv\Scripts\pip install -r requirements.txt"
}

Write-Host "==> Ensuring PyInstaller is installed"
& $VenvPython -m pip install -q "pyinstaller>=6.0"

if ($Clean) {
    Write-Host "==> Cleaning build/ dist/"
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue (Join-Path $Root "build")
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue (Join-Path $Root "dist")
}

Write-Host "==> Building PDFDiffer"
if ($OneFile) {
    & $VenvPyInstaller --noconfirm --clean --windowed --onefile `
        --name PDFDiffer `
        --hidden-import pymupdf `
        --hidden-import fitz `
        --hidden-import tkinter `
        --hidden-import tkinter.ttk `
        --hidden-import tkinter.filedialog `
        --exclude-module matplotlib `
        --exclude-module scipy `
        --exclude-module pandas `
        --add-data "$(Join-Path $Root 'pdfdiffer\vendor');pdfdiffer\vendor" `
        (Join-Path $Root "main.py")
} else {
    & $VenvPyInstaller --noconfirm --clean (Join-Path $Root "PDFDiffer.spec")
}

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE"
}

Write-Host ""
if ($OneFile) {
    $exe = Join-Path $Root "dist\PDFDiffer.exe"
    Write-Host "Done: $exe"
} else {
    $exe = Join-Path $Root "dist\PDFDiffer\PDFDiffer.exe"
    Write-Host "Done: $exe"
    Write-Host "Distribute the entire folder: dist\PDFDiffer\"
}
