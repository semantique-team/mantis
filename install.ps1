<#
.SYNOPSIS
MANTIS multi-agent skill installer for Windows (PowerShell 5.1+ / 7+, zero dependencies).

.DESCRIPTION
Installs skills/<skill-id>/ directories into OpenCode, Claude Code, Antigravity,
Codex, or a custom destination via copy (default on Windows) or symlink.

.EXAMPLE
.\install.ps1 -Target opencode -DryRun
.\install.ps1 -Target all -Scope project
.\install.ps1 -Target claude -Scope global -Skill pre-register-gates -Force
#>

[CmdletBinding()]
param(
    [ValidateSet("", "opencode", "claude", "antigravity", "codex", "all")]
    [string]$Target = "",

    [ValidateSet("project", "global")]
    [string]$Scope = "project",

    [ValidateSet("copy", "symlink")]
    [string]$Mode = "copy",

    [string]$Skill = "",
    [string]$Dest = "",
    [switch]$Force,
    [switch]$DryRun,
    [switch]$Help
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Show-Usage {
    @'
Usage: .\install.ps1 [OPTIONS]

Install MANTIS skills into an agent's skills directory on Windows.

Options:
  -Target TARGET   opencode | claude | antigravity | codex | all
                   (required unless -Dest is specified)
  -Scope SCOPE     project | global (default: project)
  -Mode MODE       copy | symlink (default: copy)
  -Skill ID        Install only one skill directory (e.g. pre-register-gates)
  -Dest PATH       Explicit destination directory (overrides -Target/-Scope)
  -Force           Replace existing skill directories/symlinks at destination
  -DryRun          Print actions without modifying the filesystem
  -Help            Show this help message

Default destination paths:
  opencode:     project=.opencode\skills   global=%USERPROFILE%\.config\opencode\skills
  claude:       project=.claude\skills     global=%USERPROFILE%\.claude\skills
  antigravity:  project=.agents\skills     global=%USERPROFILE%\.gemini\config\skills
  codex:        project=.agents\skills     global=%USERPROFILE%\.agents\skills

Note: -Mode symlink on Windows requires Developer Mode or an elevated shell.
'@
}

if ($Help) {
    Show-Usage
    exit 0
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$SkillsSrc = Join-Path $ScriptDir "skills"

if (-not (Test-Path -LiteralPath $SkillsSrc -PathType Container)) {
    Write-Error "skills source directory not found: $SkillsSrc"
    exit 1
}

if ($Skill) {
    $singlePath = Join-Path $SkillsSrc $Skill
    if (-not (Test-Path -LiteralPath $singlePath -PathType Container)) {
        Write-Error "skill not found: $Skill"
        exit 1
    }
    $SkillList = @($Skill)
} else {
    $SkillList = @(Get-ChildItem -LiteralPath $SkillsSrc -Directory | Sort-Object Name | Select-Object -ExpandProperty Name)
}

if ($SkillList.Count -eq 0) {
    Write-Error "no skills found under $SkillsSrc"
    exit 1
}

function Resolve-ClientDest {
    param([string]$Client)
    if ($Scope -eq "project") {
        switch ($Client) {
            "opencode"    { return (Join-Path ".opencode" "skills") }
            "claude"      { return (Join-Path ".claude" "skills") }
            "antigravity" { return (Join-Path ".agents" "skills") }
            "codex"       { return (Join-Path ".agents" "skills") }
            default       { throw "invalid -Target '$Client'" }
        }
    } else {
        $homeDir = $env:USERPROFILE
        if (-not $homeDir) {
            $homeDir = [Environment]::GetFolderPath("UserProfile")
        }
        switch ($Client) {
            "opencode"    { return (Join-Path (Join-Path (Join-Path $homeDir ".config") "opencode") "skills") }
            "claude"      { return (Join-Path (Join-Path $homeDir ".claude") "skills") }
            "antigravity" { return (Join-Path (Join-Path (Join-Path $homeDir ".gemini") "config") "skills") }
            "codex"       { return (Join-Path (Join-Path $homeDir ".agents") "skills") }
            default       { throw "invalid -Target '$Client'" }
        }
    }
}

$DestList = New-Object System.Collections.Generic.List[string]
function Add-UniqueDest {
    param([string]$Candidate)
    foreach ($existing in $DestList) {
        if ($existing.Equals($Candidate, [System.StringComparison]::OrdinalIgnoreCase)) {
            return
        }
    }
    $DestList.Add($Candidate)
}

if ($Dest) {
    Add-UniqueDest $Dest
} else {
    if (-not $Target) {
        Write-Error "either -Target or -Dest is required (see -Help)"
        exit 1
    }
    if ($Target -eq "all") {
        Add-UniqueDest (Resolve-ClientDest "opencode")
        Add-UniqueDest (Resolve-ClientDest "claude")
        Add-UniqueDest (Resolve-ClientDest "antigravity")
        Add-UniqueDest (Resolve-ClientDest "codex")
    } else {
        Add-UniqueDest (Resolve-ClientDest $Target)
    }
}

function Install-OneSkill {
    param(
        [string]$SrcPath,
        [string]$DstPath
    )
    $dstParent = Split-Path -Parent $DstPath

    if (Test-Path -LiteralPath $DstPath) {
        if (-not $Force) {
            Write-Output "skip (exists, use -Force to replace): $DstPath"
            return
        }
        if ($DryRun) {
            Write-Output "[dry-run] Remove-Item -Recurse -Force $DstPath"
        } else {
            Remove-Item -LiteralPath $DstPath -Recurse -Force
        }
    }

    if ($DryRun) {
        Write-Output "[dry-run] New-Item -ItemType Directory -Force $dstParent"
        if ($Mode -eq "symlink") {
            Write-Output "[dry-run] New-Item -ItemType SymbolicLink -Path $DstPath -Target $SrcPath"
        } else {
            Write-Output "[dry-run] Copy-Item -Recurse -Path $SrcPath -Destination $DstPath"
        }
        return
    }

    New-Item -ItemType Directory -Path $dstParent -Force | Out-Null
    if ($Mode -eq "symlink") {
        try {
            New-Item -ItemType SymbolicLink -Path $DstPath -Target $SrcPath -ErrorAction Stop | Out-Null
        } catch {
            Write-Error "symlink creation failed (enable Windows Developer Mode, run elevated, or use -Mode copy): $_"
            exit 1
        }
    } else {
        Copy-Item -LiteralPath $SrcPath -Destination $DstPath -Recurse
    }
    Write-Output "installed ($Mode): $DstPath -> $SrcPath"
}

foreach ($destDir in $DestList) {
    foreach ($skillName in $SkillList) {
        $src = Join-Path $SkillsSrc $skillName
        $dst = Join-Path $destDir $skillName
        Install-OneSkill -SrcPath $src -DstPath $dst
    }
}
