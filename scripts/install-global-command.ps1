[CmdletBinding()]
param(
    [string]$CommandName = "mdpdf",
    [ValidateSet("markdown", "images-folder")]
    [string]$CommandType = "markdown",
    [string]$ScriptFile = "",
    [string]$RepoPath = "",
    [string]$ProfilePath = $PROFILE,
    [switch]$NoReload
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($CommandName)) {
    throw "CommandName cannot be empty."
}

$resolvedRepoPath = $null
if ([string]::IsNullOrWhiteSpace($RepoPath)) {
    if (-not [string]::IsNullOrWhiteSpace($PSScriptRoot)) {
        $resolvedRepoPath = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
    } else {
        $resolvedRepoPath = (Get-Location).Path
    }
} else {
    $resolvedRepoPath = (Resolve-Path -LiteralPath $RepoPath).Path
}
$RepoPath = $resolvedRepoPath

if ([string]::IsNullOrWhiteSpace($ScriptFile)) {
    $ScriptFile = if ($CommandType -eq "images-folder") { "images_to_pdf.py" } else { "inkpress.py" }
}

$commandScript = Join-Path $RepoPath $ScriptFile
if (-not (Test-Path -LiteralPath $commandScript)) {
    throw "$ScriptFile was not found at: $commandScript"
}

$profileDir = Split-Path -Parent $ProfilePath
if ($profileDir -and -not (Test-Path -LiteralPath $profileDir)) {
    New-Item -ItemType Directory -Path $profileDir -Force | Out-Null
}

if (-not (Test-Path -LiteralPath $ProfilePath)) {
    New-Item -ItemType File -Path $ProfilePath -Force | Out-Null
}

$safeRepoPath = $RepoPath.Replace("'", "''")
$safeScriptFile = $ScriptFile.Replace("'", "''")
$markerKey = $CommandName.ToLowerInvariant()
$startMarker = "# >>> inkpress-global-command:$markerKey >>>"
$endMarker = "# <<< inkpress-global-command:$markerKey <<<"
$legacyStartMarker = "# >>> inkpress-global-command >>>"
$legacyEndMarker = "# <<< inkpress-global-command <<<"

$markdownTemplate = @'
# >>> inkpress-global-command:__MARKER_KEY__ >>>
function __COMMAND_NAME__ {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true, Position = 0)]
        [string]$InputMd,

        [Parameter(Position = 1)]
        [string]$OutDir,

        [string]$OutFile,

        [string]$Style,

        [Alias("w")]
        [switch]$White,

        [Parameter(ValueFromRemainingArguments = $true)]
        [string[]]$ExtraArgs
    )

    $inkpressRoot = '__REPO_PATH__'
    $inkpressScript = Join-Path $inkpressRoot '__SCRIPT_FILE__'

    if (-not (Test-Path -LiteralPath $inkpressScript)) {
        throw "inkpress.py not found at $inkpressScript"
    }

    $resolvedInput = (Resolve-Path -LiteralPath $InputMd).Path
    $outputPath = $null

    if ($OutDir -eq "--white" -or $OutDir -eq "-w") {
        $White = $true
        $OutDir = $null
    }

    $passthroughArgs = @()
    foreach ($token in ($ExtraArgs | Where-Object { $_ })) {
        if ($token -eq "--white" -or $token -eq "-w") {
            $White = $true
            continue
        }
        $passthroughArgs += $token
    }

    if ($OutDir) {
        if (-not (Test-Path -LiteralPath $OutDir)) {
            New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
        }

        $resolvedOutDir = (Resolve-Path -LiteralPath $OutDir).Path
        $fileName = if ($OutFile) { $OutFile } else { ([System.IO.Path]::GetFileNameWithoutExtension($resolvedInput) + '.pdf') }

        if ([System.IO.Path]::GetExtension($fileName) -eq '') {
            $fileName = "$fileName.pdf"
        }

        $outputPath = Join-Path $resolvedOutDir $fileName
    } elseif ($OutFile) {
        $candidate = $OutFile

        if ([System.IO.Path]::GetExtension($candidate) -eq '') {
            $candidate = "$candidate.pdf"
        }

        $outputPath = [System.IO.Path]::GetFullPath((Join-Path (Get-Location) $candidate))
        $parent = Split-Path -Parent $outputPath

        if ($parent -and -not (Test-Path -LiteralPath $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
    }

    $python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $python) {
        $python = Get-Command py -ErrorAction SilentlyContinue
    }

    if (-not $python) {
        throw 'Python was not found on PATH. Install Python and reopen PowerShell.'
    }

    $args = @($inkpressScript, $resolvedInput)

    if ($outputPath) {
        $args += @('-o', $outputPath)
    }

    if ($White) {
        $args += '--white'
    }

    if ($Style) {
        $resolvedStyle = (Resolve-Path -LiteralPath $Style).Path
        $args += @('-s', $resolvedStyle)
    }

    if ($passthroughArgs.Count -gt 0) {
        $args += $passthroughArgs
    }

    & $python.Source @args
}
# <<< inkpress-global-command:__MARKER_KEY__ <<<
'@

$imagesFolderTemplate = @'
# >>> inkpress-global-command:__MARKER_KEY__ >>>
function __COMMAND_NAME__ {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory = $true, Position = 0)]
        [string]$InputFolder,

        [Parameter(Position = 1)]
        [string]$OutDir,

        [string]$OutFile,

        [Parameter(ValueFromRemainingArguments = $true)]
        [string[]]$ExtraArgs
    )

    $inkpressRoot = '__REPO_PATH__'
    $converterScript = Join-Path $inkpressRoot '__SCRIPT_FILE__'

    if (-not (Test-Path -LiteralPath $converterScript)) {
        throw "__SCRIPT_FILE__ not found at $converterScript"
    }

    $resolvedInput = (Resolve-Path -LiteralPath $InputFolder).Path
    if (-not (Test-Path -LiteralPath $resolvedInput -PathType Container)) {
        throw "Input folder not found: $resolvedInput"
    }

    foreach ($token in ($ExtraArgs | Where-Object { $_ })) {
        throw "Unknown argument '$token'."
    }

    $folderName = Split-Path -Leaf $resolvedInput
    $outputPath = Join-Path (Split-Path -Parent $resolvedInput) "$folderName.pdf"

    if ($OutDir) {
        if (-not (Test-Path -LiteralPath $OutDir)) {
            New-Item -ItemType Directory -Path $OutDir -Force | Out-Null
        }

        $resolvedOutDir = (Resolve-Path -LiteralPath $OutDir).Path
        $fileName = if ($OutFile) { $OutFile } else { "$folderName.pdf" }

        if ([System.IO.Path]::GetExtension($fileName) -eq '') {
            $fileName = "$fileName.pdf"
        }

        $outputPath = Join-Path $resolvedOutDir $fileName
    } elseif ($OutFile) {
        $candidate = $OutFile

        if ([System.IO.Path]::GetExtension($candidate) -eq '') {
            $candidate = "$candidate.pdf"
        }

        $outputPath = [System.IO.Path]::GetFullPath((Join-Path (Get-Location) $candidate))
        $parent = Split-Path -Parent $outputPath

        if ($parent -and -not (Test-Path -LiteralPath $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
    }

    $python = Get-Command python -ErrorAction SilentlyContinue
    if (-not $python) {
        $python = Get-Command py -ErrorAction SilentlyContinue
    }

    if (-not $python) {
        throw 'Python was not found on PATH. Install Python and reopen PowerShell.'
    }

    $args = @($converterScript, $resolvedInput, '-o', $outputPath)
    & $python.Source @args
}
# <<< inkpress-global-command:__MARKER_KEY__ <<<
'@

$template = if ($CommandType -eq "images-folder") { $imagesFolderTemplate } else { $markdownTemplate }
$profileBlock = ($template.
    Replace("__COMMAND_NAME__", $CommandName).
    Replace("__REPO_PATH__", $safeRepoPath).
    Replace("__SCRIPT_FILE__", $safeScriptFile).
    Replace("__MARKER_KEY__", $markerKey))
$profileContent = Get-Content -LiteralPath $ProfilePath -Raw
$profileContent = if ($null -eq $profileContent) { "" } else { $profileContent }
$pattern = "(?s)$([regex]::Escape($startMarker)).*?$([regex]::Escape($endMarker))"
$legacyPattern = "(?s)$([regex]::Escape($legacyStartMarker)).*?$([regex]::Escape($legacyEndMarker))"
$match = [regex]::Match($profileContent, $pattern)

if (-not $match.Success -and $CommandType -eq "markdown" -and $markerKey -eq "mdpdf") {
    $match = [regex]::Match($profileContent, $legacyPattern)
}

if ($match.Success) {
    $updatedContent = $profileContent.Substring(0, $match.Index) + $profileBlock + $profileContent.Substring($match.Index + $match.Length)
} else {
    if ($profileContent.Length -gt 0 -and -not $profileContent.EndsWith("`n")) {
        $profileContent += "`r`n"
    }
    $updatedContent = $profileContent + $profileBlock + "`r`n"
}

Set-Content -LiteralPath $ProfilePath -Value $updatedContent -Encoding UTF8

if (-not $NoReload -and ($ProfilePath -eq $PROFILE)) {
    . $PROFILE
}

Write-Host "Installed global command '$CommandName'."
Write-Host "Profile: $ProfilePath"
Write-Host ""
Write-Host "Usage:"
if ($CommandType -eq "images-folder") {
    Write-Host "  $CommandName <input-folder>"
    Write-Host "  $CommandName <input-folder> <output-folder>"
    Write-Host "  $CommandName <input-folder> <output-folder> -OutFile combined.pdf"
    Write-Host "  $CommandName <input-folder> -OutFile .\pdf\combined.pdf"
} else {
    Write-Host "  $CommandName <input.md>"
    Write-Host "  $CommandName <input.md> <output-folder>"
    Write-Host "  $CommandName <input.md> <output-folder> -OutFile report.pdf"
    Write-Host "  $CommandName <input.md> -OutFile .\pdf\report.pdf"
    Write-Host "  $CommandName <input.md> -Style .\style.css"
    Write-Host "  $CommandName <input.md> -w"
    Write-Host "  $CommandName <input.md> --white"
    Write-Host "  $CommandName <input.md> --renderer pandoc --pdf-engine xelatex --mainfont `"Nirmala UI`" --lang hi"
}
