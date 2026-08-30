# Generate PDFDiffer test fixtures (requires typst on PATH)
# Usage:  .\tests\generate_fixtures.ps1
#
# Note: PNG/SVG need a page-number template in the output path ({p} / {0p}).
#       Use single-quoted paths in PowerShell so `{0p}` is not rewritten.

$ErrorActionPreference = "Stop"
$testsDir = $PSScriptRoot
$fixtures = Join-Path $testsDir "fixtures"
$out = Join-Path $testsDir "output"
$outL = Join-Path $out "L"
$outR = Join-Path $out "R"

New-Item -ItemType Directory -Force -Path $out, $outL, $outR | Out-Null

# Clear previous page images so stale pages do not linger after typst page-count changes
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $outL "*.png")
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $outR "*.png")
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $out "page_base-*.png")
Remove-Item -Force -ErrorAction SilentlyContinue (Join-Path $out "page_revised-*.png")

function Invoke-TypstCompile([string]$InputPath, [string]$OutputPath) {
    Write-Host "typst compile -> $OutputPath"
    & typst compile $InputPath $OutputPath
    if ($LASTEXITCODE -ne 0) { throw "typst compile failed: $InputPath" }
}

$base = Join-Path $fixtures "page_base.typ"
$rev = Join-Path $fixtures "page_revised.typ"

Invoke-TypstCompile $base (Join-Path $out "page_base.pdf")
Invoke-TypstCompile $rev (Join-Path $out "page_revised.pdf")

# Single quotes keep {0p} literal for Typst (zero-padded page index)
Invoke-TypstCompile $base (Join-Path $outL '{0p}.png')
Invoke-TypstCompile $rev (Join-Path $outR '{0p}.png')
Invoke-TypstCompile $base (Join-Path $out 'page_base-{0p}.png')
Invoke-TypstCompile $rev (Join-Path $out 'page_revised-{0p}.png')

Write-Host ""
Write-Host "Done. Outputs under tests/output/"
Get-ChildItem $out -Recurse -File | Sort-Object FullName | ForEach-Object {
    Write-Host ("  " + $_.FullName.Substring($out.Length + 1))
}
Write-Host ""
Write-Host "PDFDiffer usage:"
Write-Host "  Load PDFs : tests/output/page_base.pdf  +  page_revised.pdf"
Write-Host "  Load dirs : tests/output/L  +  tests/output/R"
