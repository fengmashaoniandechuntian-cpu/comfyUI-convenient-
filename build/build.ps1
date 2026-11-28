<#
  Builds the portable Windows package:  dist\ComfyUI-Wan\  ->  out\ComfyUI-Wan-win64-<version>.7z

  Runs on GitHub Actions (windows-latest) and also works on a normal Windows PC with
  git, 7-Zip and Visual Studio / Build Tools (for csc.exe) installed.

    pwsh build\build.ps1 -Version dev
#>
param(
    [string]$Version       = "dev",
    [string]$ComfyUIRef    = "v0.37.0",
    [string]$PythonVersion = "3.13.18",
    [string]$PythonBuild   = "20261124",   # github.com/astral-sh/python-build-standalone release tag
    [string]$TorchIndex    = "https://download.pytorch.org/whl/cu128",
    [string]$TorchPackages = "torch==2.11.0 torchvision==0.26.0 torchaudio==2.11.0",
    [string]$WebView2Version = "1.0.3856.49",
    [string]$OutDir        = "out",
    [long]  $VolumeSizeMB  = 1900          # GitHub Releases allows max 2 GiB per file
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"   # makes Invoke-WebRequest much faster
$repo  = Split-Path -Parent $PSScriptRoot
$work  = Join-Path $repo "work"
$stage = Join-Path $repo "dist\ComfyUI-Wan"
$out   = Join-Path $repo $OutDir

function Step($msg) { Write-Host "`n=== $msg ===" -ForegroundColor Cyan }
function Run($exe, [string[]]$argv) {
    & $exe @argv
    if ($LASTEXITCODE -ne 0) { throw "$exe failed with exit code $LASTEXITCODE" }
}
function Download($url, $file) {
    Write-Host "download $url"
    for ($i = 1; $i -le 3; $i++) {
        try { Invoke-WebRequest -Uri $url -OutFile $file -UseBasicParsing; return }
        catch { if ($i -eq 3) { throw }; Start-Sleep -Seconds (5 * $i) }
    }
}

Remove-Item -Recurse -Force $work, (Join-Path $repo "dist"), $out -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $work, $stage, $out | Out-Null

# ------------------------------------------------------------------ Python (standalone, relocatable)
Step "Python $PythonVersion (python-build-standalone $PythonBuild)"
$pyTgz = Join-Path $work "python.tar.gz"
Download "https://github.com/astral-sh/python-build-standalone/releases/download/$PythonBuild/cpython-$PythonVersion%2B$PythonBuild-x86_64-pc-windows-msvc-install_only.tar.gz" $pyTgz
Run tar @("-xzf", $pyTgz, "-C", $work)
$pyDir = Join-Path $stage "python_embeded"
Move-Item (Join-Path $work "python") $pyDir
Get-ChildItem $pyDir -Recurse -Filter "*.pdb" | Remove-Item -Force
$python = Join-Path $pyDir "python.exe"
Run $python @("-m", "ensurepip", "--upgrade")
$pip = @("-m", "pip", "--disable-pip-version-check", "install", "--no-cache-dir", "--no-warn-script-location")

# ------------------------------------------------------------------ PyTorch
Step "PyTorch ($TorchPackages) from $TorchIndex"
Run $python ($pip + ($TorchPackages -split " ") + @("--index-url", $TorchIndex))

# ------------------------------------------------------------------ ComfyUI
Step "ComfyUI $ComfyUIRef"
$core = Join-Path $stage "ComfyUI"
Run git @("clone", "--depth", "1", "--branch", $ComfyUIRef, "https://github.com/Comfy-Org/ComfyUI.git", $core)
Remove-Item -Recurse -Force (Join-Path $core ".git"), (Join-Path $core ".github"), (Join-Path $core "tests"), (Join-Path $core "tests-unit") -ErrorAction SilentlyContinue

# Keep the CUDA build of torch: constrain to the versions already installed.
$constraints = Join-Path $work "constraints.txt"
($TorchPackages -split " ") | Set-Content -Encoding ascii $constraints
Run $python ($pip + @("-r", (Join-Path $core "requirements.txt"), "-c", $constraints, "--extra-index-url", $TorchIndex))

# ------------------------------------------------------------------ Toolkit (our custom node)
Step "ComfyUI-Wan-Toolkit"
$toolkit = Join-Path $core "custom_nodes\ComfyUI-Wan-Toolkit"
Copy-Item -Recurse (Join-Path $repo "toolkit\ComfyUI-Wan-Toolkit") $toolkit
$req = Join-Path $toolkit "requirements.txt"
if (Test-Path $req) { Run $python ($pip + @("-r", $req, "-c", $constraints)) }

# ------------------------------------------------------------------ Folders users see
foreach ($d in @("models\diffusion_models", "models\text_encoders", "models\vae", "models\loras",
                 "models\checkpoints", "output", "input", "user_data")) {
    New-Item -ItemType Directory -Force (Join-Path $stage $d) | Out-Null
}

# ------------------------------------------------------------------ Smoke test
Step "Smoke test (ComfyUI loads, toolkit imports)"
$testLog = Join-Path $work "smoke.log"
$smokeUser = Join-Path $work "smoke-user"
New-Item -ItemType Directory -Force $smokeUser | Out-Null
$ErrorActionPreference = "Continue"   # ComfyUI writes normal log lines to stderr
Push-Location $core
try {
    & $python -s main.py --cpu --quick-test-for-ci `
        --models-directory (Join-Path $stage "models") `
        --output-directory (Join-Path $stage "output") `
        --input-directory (Join-Path $stage "input") `
        --user-directory $smokeUser *>&1 | ForEach-Object { "$_" } | Tee-Object -FilePath $testLog
    $code = $LASTEXITCODE
} finally { Pop-Location; $ErrorActionPreference = "Stop" }
$logText = Get-Content $testLog -Raw
if ($code -ne 0) { throw "ComfyUI smoke test exited with $code" }
if ($logText -match "IMPORT FAILED") { throw "A custom node failed to import (see log above)" }
if ($logText -notmatch "ComfyUI-Wan-Toolkit") { throw "ComfyUI-Wan-Toolkit was not loaded" }
Remove-Item -Recurse -Force $smokeUser -ErrorAction SilentlyContinue
Get-ChildItem $stage -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force
Remove-Item -Force (Join-Path $core "user\*") -Recurse -ErrorAction SilentlyContinue

# ------------------------------------------------------------------ Faster start
Step "Precompile Python files (first start does not need to compile ~10 000 modules)"
$ErrorActionPreference = "Continue"   # a few test files in packages do not compile; that is fine
& $python -m compileall -q -j 0 --invalidation-mode unchecked-hash (Join-Path $pyDir "Lib") | Out-Null
& $python -m compileall -q -j 0 --invalidation-mode checked-hash $core | Out-Null
$ErrorActionPreference = "Stop"

# Skip ComfyUI's own first-run tour/template gallery: the toolkit shows its own beginner guide.
$settingsDir = Join-Path $stage "user_data\comfyui\default"
New-Item -ItemType Directory -Force $settingsDir | Out-Null
Set-Content -Encoding ascii (Join-Path $settingsDir "comfy.settings.json") '{"Comfy.TutorialCompleted": true}'

# ------------------------------------------------------------------ Launcher
Step "Launcher (C# / WebView2 $WebView2Version)"
function Get-NuGet($id, $ver) {
    $lid = $id.ToLowerInvariant()
    $versions = (Invoke-RestMethod "https://api.nuget.org/v3-flatcontainer/$lid/index.json").versions
    if ($versions -notcontains $ver) {
        $wanted = $ver
        $ver = ($versions | Where-Object { $_ -notmatch "-" } | Select-Object -Last 1)
        Write-Warning "$id $wanted not found on NuGet; using $ver"
    }
    $file = Join-Path $work "$lid.$ver.zip"
    Download "https://api.nuget.org/v3-flatcontainer/$lid/$ver/$lid.$ver.nupkg" $file
    $dir = Join-Path $work "$lid.$ver"
    Expand-Archive $file $dir -Force
    return $dir
}
$refs = Get-NuGet "Microsoft.NETFramework.ReferenceAssemblies.net472" "1.0.3"
$refDir = Join-Path $refs "build\.NETFramework\v4.7.2"
$wv = Get-NuGet "Microsoft.Web.WebView2" $WebView2Version
$wvCore  = Get-ChildItem (Join-Path $wv "lib") -Recurse -Filter "Microsoft.Web.WebView2.Core.dll" | Where-Object { $_.FullName -match "net4" } | Select-Object -First 1
$wvForms = Get-ChildItem (Join-Path $wv "lib") -Recurse -Filter "Microsoft.Web.WebView2.WinForms.dll" | Where-Object { $_.FullName -match "net4" } | Select-Object -First 1
$wvLoader = Join-Path $wv "runtimes\win-x64\native\WebView2Loader.dll"
foreach ($f in @($wvCore, $wvForms)) { if (-not $f) { throw "WebView2 .NET Framework assemblies not found in the NuGet package" } }

$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$csc = & $vswhere -latest -products * -find "MSBuild\**\Roslyn\csc.exe" | Select-Object -First 1
if (-not $csc) { throw "csc.exe (Roslyn) not found - install Visual Studio Build Tools" }
$exe = Join-Path $stage "ComfyUI-Wan.exe"
Run $csc @("-nologo", "-noconfig", "-nostdlib+", "-target:winexe", "-platform:x64", "-optimize+",
           "-codepage:65001", "-win32icon:$(Join-Path $repo 'launcher\app.ico')", "-out:$exe",
           "-lib:$refDir", "-lib:$(Join-Path $refDir 'Facades')",
           "-r:mscorlib.dll", "-r:System.dll", "-r:System.Core.dll", "-r:System.Drawing.dll", "-r:System.Windows.Forms.dll",
           "-r:$($wvCore.FullName)", "-r:$($wvForms.FullName)",
           (Join-Path $repo "launcher\ComfyUIApp.cs"))
Copy-Item $wvCore.FullName, $wvForms.FullName, $wvLoader $stage

# ------------------------------------------------------------------ Docs & licenses
Step "Docs"
Copy-Item (Join-Path $repo "package\*") $stage -Recurse -Force
Copy-Item (Join-Path $repo "LICENSE") (Join-Path $stage "LICENSE.txt")
Set-Content -Encoding utf8 (Join-Path $stage "VERSION.txt") @(
    "ComfyUI-Wan $Version",
    "ComfyUI $ComfyUIRef",
    "Python $PythonVersion",
    "PyTorch $TorchPackages ($TorchIndex)",
    "WebView2 SDK $((Split-Path $wv -Leaf))",
    "Built $(Get-Date -Format 'yyyy-MM-dd HH:mm') from $env:GITHUB_SHA"
)

# ------------------------------------------------------------------ Archive
Step "Archive"
$sevenZip = "${env:ProgramFiles}\7-Zip\7z.exe"
if (-not (Test-Path $sevenZip)) { $sevenZip = "7z" }
$name = "ComfyUI-Wan-win64-nvidia-$Version.7z"
Push-Location (Split-Path $stage)
try { Run $sevenZip @("a", "-t7z", "-mx=7", "-mmt=on", "-v$($VolumeSizeMB)m", (Join-Path $out $name), "ComfyUI-Wan") }
finally { Pop-Location }
$parts = Get-ChildItem $out -Filter "$name.*"
if ($parts.Count -eq 1) { Rename-Item $parts[0].FullName $name }   # single volume -> plain .7z
Get-ChildItem $out | ForEach-Object {
    "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLower(), $_.Name
} | Set-Content -Encoding ascii (Join-Path $out "SHA256SUMS.txt")
Get-ChildItem $out | Format-Table Name, @{n = "MB"; e = { [math]::Round($_.Length / 1MB) } }
