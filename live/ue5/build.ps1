# Run from the repository root. No save operation is performed on the .blend.
[CmdletBinding()]
param(
    [string]$Blender = 'D:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe',
    [string]$Python = 'python',
    [string]$Root = (Get-Location).Path,
    [switch]$VerifyOnly,
    [switch]$Preview
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
if ((Resolve-Path -LiteralPath $Root).Path -ne $repo -or (Get-Location).Path -ne $repo) { throw "Run from $repo with its own build script" }
if (-not (Test-Path -LiteralPath $Blender -PathType Leaf)) { throw 'Supply -Blender with the path to blender.exe' }
$inputModel = 'output/models/Silverville-Closeup.blend'
$out = 'output/UE5/Base'
$expected = (Get-Content -Raw -LiteralPath "$PSScriptRoot\closeup.sha256").Trim()
function Confirm-CloseupSource {
    if ((Get-FileHash -LiteralPath $inputModel).Hash -ne $expected) {
        throw 'This Base pipeline targets the riverfront 348-ID Closeup file. Check the source before rebuilding.'
    }
}
function Invoke-BasePython([string[]]$Arguments) {
    & $Python -B @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Python failed in $($Arguments[0])" }
}
function Invoke-BaseBlender([string]$Script,[switch]$WithCity) {
    $cli = @('-b','--factory-startup','--disable-autoexec')
    if ($WithCity) { $cli += $inputModel }
    $cli += @('--python-exit-code','1','-P',"live/ue5/$Script.py")
    & $Blender @cli
    if ($LASTEXITCODE -ne 0) { throw "Blender failed in $Script" }
}
Confirm-CloseupSource
if (-not $VerifyOnly) {
    Invoke-BaseBlender 'export_base' -WithCity
}
Invoke-BasePython @('live/ue5/validate.py',$out,'--report',"$out/validation.json")
if (-not $VerifyOnly) {
    Invoke-BasePython @('live/ue5/assemble.py')
    Invoke-BasePython @('live/ue5/instances.py')
}
Invoke-BasePython @('live/ue5/check_release.py')
Invoke-BaseBlender 'check_source' -WithCity
Invoke-BaseBlender 'readback'
if ($Preview) { Invoke-BaseBlender 'preview' }
Confirm-CloseupSource
Write-Output "Verified $out"
