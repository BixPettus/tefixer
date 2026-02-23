[CmdletBinding()]
param(
    [string]$Version = "1.0.0",
    [string]$PythonExe = "",
    [string]$IconPath = ""
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

function Write-Step([string]$Message) {
    Write-Host "[tefixer-installer] $Message"
}

function Ensure-Directory([string]$Path) {
    if (-not (Test-Path $Path)) {
        New-Item -ItemType Directory -Path $Path | Out-Null
    }
}

function Resolve-PythonExe([string]$RepoRoot, [string]$Requested) {
    if ($Requested) {
        return (Resolve-Path $Requested).Path
    }

    $venvPy = Join-Path $RepoRoot '.venv\Scripts\python.exe'
    if (Test-Path $venvPy) {
        return $venvPy
    }

    $pyCmd = Get-Command py -ErrorAction SilentlyContinue
    if ($pyCmd) {
        return "py -3"
    }

    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCmd) {
        return "python"
    }

    throw "Python not found. Install Python 3.10+ or pass -PythonExe."
}

function Invoke-Python([string]$PythonSpec, [string[]]$Args) {
    if ($PythonSpec -like '* *') {
        Invoke-Expression (($PythonSpec + ' ' + ($Args | ForEach-Object { '"' + $_ + '"' }) -join ' '))
        if ($LASTEXITCODE -ne 0) { throw "Python command failed: $PythonSpec" }
        return
    }

    & $PythonSpec @Args
    if ($LASTEXITCODE -ne 0) { throw "Python command failed: $PythonSpec" }
}

$RepoRoot = Split-Path -Parent $PSScriptRoot
$InstallerDir = Join-Path $RepoRoot 'installer'
$ToolsDir = Join-Path $RepoRoot 'tools'
$ReleaseDir = Join-Path $InstallerDir 'release'
$OutDir = Join-Path $InstallerDir 'out'
$StagingDir = Join-Path $InstallerDir 'staging'
$StagingLib = Join-Path $StagingDir 'lib\net45'
$DistDir = Join-Path $RepoRoot 'dist'
$PyInstallerDist = Join-Path $DistDir 'TEFixer'
$NugetExe = Join-Path $ToolsDir 'nuget.exe'
$VenvDir = Join-Path $RepoRoot '.venv'
$VenvPython = Join-Path $VenvDir 'Scripts\python.exe'

$pythonBootstrap = Resolve-PythonExe -RepoRoot $RepoRoot -Requested $PythonExe

Write-Step "Ensuring packaging virtualenv"
if (-not (Test-Path $VenvPython)) {
    if (Test-Path $pythonBootstrap) {
        & $pythonBootstrap -m venv $VenvDir
    } elseif ($pythonBootstrap -like '* *') {
        Invoke-Expression "$pythonBootstrap -m venv `"$VenvDir`""
    } else {
        & $pythonBootstrap -m venv $VenvDir
    }
    if ($LASTEXITCODE -ne 0) { throw "Failed to create virtualenv" }
}

$Python = $VenvPython
$Pip = @('-m', 'pip')

Write-Step "Upgrading pip"
& $Python @Pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed" }

Write-Step "Installing runtime and build dependencies"
& $Python @Pip install -r (Join-Path $RepoRoot 'requirements-build.txt')
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed" }

Write-Step "Cleaning previous build artifacts"
foreach ($p in @((Join-Path $RepoRoot 'build'), $DistDir, $ReleaseDir, $OutDir, $StagingDir)) {
    if (Test-Path $p) {
        Remove-Item -Recurse -Force $p
    }
}
Ensure-Directory $ReleaseDir
Ensure-Directory $OutDir
Ensure-Directory $StagingLib
Ensure-Directory $ToolsDir

Write-Step "Running PyInstaller"
& (Join-Path $RepoRoot '.venv\Scripts\pyinstaller.exe') `
    --noconfirm `
    --clean `
    --name TEFixer `
    --console `
    --paths $RepoRoot `
    (Join-Path $RepoRoot 'scripts\pyinstaller_entry.py')
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed" }

if (-not (Test-Path (Join-Path $PyInstallerDist 'TEFixer.exe'))) {
    throw "Expected executable not found: dist/TEFixer/TEFixer.exe"
}

Write-Step "Staging files for NuGet/Squirrel"
Copy-Item -Path (Join-Path $PyInstallerDist '*') -Destination $StagingLib -Recurse -Force
$cmdShim = Join-Path $StagingLib 'tefixer.cmd'
$cmdShimText = @'
@echo off
"%~dp0TEFixer.exe" %*
'@
[System.IO.File]::WriteAllText($cmdShim, ($cmdShimText -replace "`n", "`r`n"), (New-Object System.Text.UTF8Encoding($false)))

Write-Step "Downloading nuget.exe (if needed)"
if (-not (Test-Path $NugetExe)) {
    Invoke-WebRequest -UseBasicParsing -Uri 'https://dist.nuget.org/win-x86-commandline/latest/nuget.exe' -OutFile $NugetExe
}

Write-Step "Installing Squirrel.Windows via NuGet (if needed)"
$existingSquirrel = Get-ChildItem -Path $ToolsDir -Recurse -Filter 'Squirrel.exe' -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $existingSquirrel) {
    & $NugetExe install squirrel.windows -Version 2.0.1 -OutputDirectory $ToolsDir -DirectDownload -NoHttpCache
    if ($LASTEXITCODE -ne 0) { throw "Failed to install squirrel.windows via NuGet" }
}

Write-Step "Packing NuGet package"
& $NugetExe pack (Join-Path $InstallerDir 'TEFixer.nuspec') -BasePath $StagingDir -OutputDirectory $ReleaseDir -Version $Version
if ($LASTEXITCODE -ne 0) { throw "NuGet pack failed" }

$nupkg = Get-ChildItem -Path $ReleaseDir -Filter 'TEFixer*.nupkg' | Sort-Object LastWriteTime -Descending | Select-Object -First 1
if (-not $nupkg) { throw "NuGet package not created" }

$squirrelExe = Get-ChildItem -Path $ToolsDir -Recurse -Filter 'Squirrel.exe' | Select-Object -First 1
if (-not $squirrelExe) { throw "Squirrel.exe not found after extraction" }

Write-Step "Running Squirrel releasify"
$releasifyArgs = @('--releasify', $nupkg.FullName, '--releaseDir', $OutDir, '--no-msi')
if ($IconPath) {
    $resolvedIcon = (Resolve-Path $IconPath).Path
    $releasifyArgs += @('--setupIcon', $resolvedIcon)
}
& $squirrelExe.FullName @releasifyArgs
if ($LASTEXITCODE -ne 0) { throw "Squirrel releasify failed" }

$setupExe = $null
for ($i = 0; $i -lt 120 -and -not $setupExe; $i++) {
    $candidate = Get-ChildItem -Path $OutDir -Filter '*setup*.exe' -ErrorAction SilentlyContinue |
        Sort-Object LastWriteTime -Descending |
        Select-Object -First 1
    if ($candidate) {
        $setupExe = $candidate.FullName
        break
    }
    Start-Sleep -Milliseconds 500
}
if (-not $setupExe -or -not (Test-Path $setupExe)) {
    throw "Setup.exe not produced by Squirrel"
}

$distSetup = Join-Path $DistDir 'TEFixerSetup.exe'
Copy-Item -Path $setupExe -Destination $distSetup -Force

Write-Step "Build completed"
Write-Host ''
Write-Host 'Checklist:'
Write-Host "[x] virtualenv created/available: $(Test-Path (Join-Path $RepoRoot '.venv\Scripts\python.exe'))"
Write-Host "[x] dependencies installed (requirements-build.txt)"
Write-Host "[x] PyInstaller EXE generated: $(Test-Path (Join-Path $PyInstallerDist 'TEFixer.exe'))"
Write-Host "[x] Squirrel Windows installer generated: $(Test-Path $OutDir)"
Write-Host "[x] Setup.exe produced: $(Test-Path $setupExe)"
Write-Host "Output setup: $distSetup"
