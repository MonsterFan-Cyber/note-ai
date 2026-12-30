[CmdletBinding(SupportsShouldProcess)]
param([string]$SkillsRoot)
$ErrorActionPreference = 'Stop'
if (-not $SkillsRoot) {
    $base = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME '.codex' }
    $SkillsRoot = Join-Path $base 'skills'
}
$source = Join-Path (Split-Path -Parent $PSScriptRoot) 'skills'
$failed = @()
foreach ($name in 'chat','note','note-reading','note-draw') {
    try {
        $src = (Resolve-Path -LiteralPath (Join-Path $source $name)).ProviderPath
        if (-not (Test-Path -LiteralPath (Join-Path $src 'SKILL.md') -PathType Leaf)) { throw "Missing SKILL.md" }
        $dst = Join-Path $SkillsRoot $name
        $current = Get-Item -LiteralPath $dst -Force -ErrorAction SilentlyContinue
        if ($current) {
            if ($current.LinkType -eq 'Junction' -and $current.Target -contains $src) {
                Write-Output "Already linked: $dst -> $src"
                continue
            }
            throw "Conflict at $dst (left unchanged)"
        }
        if ($PSCmdlet.ShouldProcess($dst, "Create junction to $src")) {
            if (-not (Test-Path -LiteralPath $SkillsRoot)) {
                New-Item -ItemType Directory -Path $SkillsRoot | Out-Null
            }
            $link = New-Item -ItemType Junction -Path $dst -Target $src
            if ($link.Target -notcontains $src -or -not (Test-Path -LiteralPath (Join-Path $dst 'SKILL.md'))) {
                throw "Verification failed at $dst"
            }
            Write-Output "Linked: $dst -> $src"
        }
    } catch {
        $failed += $name
        Write-Warning $_.Exception.Message
    }
}
if ($failed.Count) { throw "Not installed: $($failed -join ', ')" }
