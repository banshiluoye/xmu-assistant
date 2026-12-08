param(
    [ValidateSet('auto','json','dsh','codex','claude','cursor','kimi','all')]
    [string]$Client = 'auto',
    [string]$ProjectDir = '',
    [string]$CodexDirectory = '',
    [switch]$DraftOnly,
    [switch]$AllowSubmit
)

$ErrorActionPreference = 'Stop'
$bundleRoot = $PSScriptRoot

if ($AllowSubmit -and $DraftOnly) {
    throw '请选择一种提交模式（不能同时指定 -AllowSubmit 和 -DraftOnly）。'
}

function Find-McpBinary {
    param([string]$Root)
    $candidates = Get-ChildItem -LiteralPath $Root -File -Filter 'xmu-study-mcp*.exe' -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -notlike '*.before-*' } |
        Sort-Object LastWriteTime -Descending
    if ($candidates) {
        return $candidates[0].FullName
    }
    throw "请从完整运行包执行脚本，当前目录缺少 xmu-study-mcp*.exe：$Root"
}

function Write-Utf8NoBom {
    param([string]$Path, [string]$Text)
    $dir = Split-Path -Parent $Path
    if ($dir) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
    $tmp = "$Path.xmu-study.tmp"
    [IO.File]::WriteAllText($tmp, $Text, [Text.UTF8Encoding]::new($false))
    Move-Item -LiteralPath $tmp -Destination $Path -Force
}

function Backup-IfChanged {
    param([string]$Path, [string]$OldContent, [string]$NewContent)
    if ((Test-Path -LiteralPath $Path) -and $OldContent -ne $NewContent) {
        $backup = "$Path.before-xmu-study-$(Get-Date -Format 'yyyyMMdd-HHmmss')"
        Copy-Item -LiteralPath $Path -Destination $backup -Force
    }
}

function Merge-JsonMcpConfig {
    param(
        [string]$ConfigPath,
        [string]$ServerPath,
        [string[]]$ServerArgs,
        [switch]$IncludeCwdAndEnv
    )
    $oldRaw = if (Test-Path -LiteralPath $ConfigPath) { [IO.File]::ReadAllText($ConfigPath, [Text.UTF8Encoding]::new($false)) } else { '' }
    $rootObj = [ordered]@{}
    if ($oldRaw.Trim()) {
        $parsed = $oldRaw | ConvertFrom-Json
        foreach ($prop in $parsed.PSObject.Properties) {
            $rootObj[$prop.Name] = $prop.Value
        }
    }
    $servers = [ordered]@{}
    if ($rootObj.Contains('mcpServers') -and $null -ne $rootObj['mcpServers']) {
        foreach ($prop in $rootObj['mcpServers'].PSObject.Properties) {
            $servers[$prop.Name] = $prop.Value
        }
    }
    $entry = [ordered]@{
        command = $ServerPath
        args    = @($ServerArgs)
    }
    if ($IncludeCwdAndEnv) {
        $entry['cwd'] = Split-Path -Parent $ServerPath
        $entry['env'] = [ordered]@{}
    }
    $servers['xmu-study'] = $entry
    $rootObj['mcpServers'] = $servers
    $newRaw = ($rootObj | ConvertTo-Json -Depth 12) + "`n"
    Backup-IfChanged -Path $ConfigPath -OldContent $oldRaw -NewContent $newRaw
    Write-Utf8NoBom -Path $ConfigPath -Text $newRaw
}

function Install-CodexConfig {
    param([string]$ServerPath, [string[]]$ServerArgs, [string]$CodexDir)
    $codexRoot = if ($CodexDir) { $CodexDir } elseif ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
    $configPath = Join-Path $codexRoot 'config.toml'
    $oldRaw = if (Test-Path -LiteralPath $configPath) { [IO.File]::ReadAllText($configPath) } else { '' }
    $cmdJson = $ServerPath.Replace('\', '/') | ConvertTo-Json -Compress
    $argsJson = if ($ServerArgs.Count -eq 0) { '[]' } else { ConvertTo-Json -InputObject @($ServerArgs) -Compress }
    $newSection = "[mcp_servers.xmu-study]`ncommand = $cmdJson`nargs = $argsJson`nstartup_timeout_sec = 30`ntool_timeout_sec = 600`n`n"
    $pattern = '(?ms)^\[mcp_servers\.xmu-study\]\s*\r?\n.*?(?=^\[|\z)'
    if ($oldRaw -match $pattern) {
        $updated = [regex]::Replace($oldRaw, $pattern, [System.Text.RegularExpressions.MatchEvaluator]{ param($m) $newSection })
    } elseif ($oldRaw.Trim()) {
        $updated = $oldRaw.TrimEnd() + "`n`n" + $newSection
    } else {
        $updated = $newSection
    }
    Backup-IfChanged -Path $configPath -OldContent $oldRaw -NewContent $updated
    Write-Utf8NoBom -Path $configPath -Text $updated
    return $configPath
}

function Install-Skill {
    param([string]$BundleRoot, [string]$TargetBase)
    $skillSource = Join-Path $BundleRoot 'skills\xmu-study-assistant'
    if (-not (Test-Path -LiteralPath (Join-Path $skillSource 'SKILL.md'))) {
        return $null
    }
    $skillTarget = Join-Path $TargetBase 'xmu-study-assistant'
    New-Item -ItemType Directory -Path $skillTarget -Force | Out-Null
    Copy-Item -LiteralPath (Join-Path $skillSource 'SKILL.md') -Destination $skillTarget -Force
    foreach ($sub in @('agents', 'references')) {
        $srcSub = Join-Path $skillSource $sub
        if (Test-Path -LiteralPath $srcSub) {
            $dstSub = Join-Path $skillTarget $sub
            New-Item -ItemType Directory -Path $dstSub -Force | Out-Null
            Get-ChildItem -LiteralPath $srcSub -File | ForEach-Object {
                Copy-Item -LiteralPath $_.FullName -Destination $dstSub -Force
            }
        }
    }
    return $skillTarget
}

$server = Find-McpBinary -Root $bundleRoot
$serverArgs = if ($DraftOnly) { @('--draft-only') } else { @() }

# 1. 始终在运行包目录生成最新的多客户端配置片段（真实绝对路径）
$genericJsonPath = Join-Path $bundleRoot 'MCP通用配置.json'
$dshSnippetPath = Join-Path $bundleRoot 'dsh配置片段.json'
$codexSnippetPath = Join-Path $bundleRoot 'Codex配置片段.toml'

$genericObj = [ordered]@{
    mcpServers = [ordered]@{
        'xmu-study' = [ordered]@{
            command = $server
            args    = @($serverArgs)
        }
    }
}
Write-Utf8NoBom -Path $genericJsonPath -Text (($genericObj | ConvertTo-Json -Depth 8) + "`n")

$dshObj = [ordered]@{
    mcpServers = [ordered]@{
        'xmu-study' = [ordered]@{
            command = $server
            args    = @($serverArgs)
            cwd     = $bundleRoot
            env     = [ordered]@{}
        }
    }
}
Write-Utf8NoBom -Path $dshSnippetPath -Text (($dshObj | ConvertTo-Json -Depth 8) + "`n")

$cmdToml = $server.Replace('\', '/') | ConvertTo-Json -Compress
$argsToml = if ($serverArgs.Count -eq 0) { '[]' } else { ConvertTo-Json -InputObject @($serverArgs) -Compress }
$tomlSnippet = "[mcp_servers.xmu-study]`ncommand = $cmdToml`nargs = $argsToml`nstartup_timeout_sec = 30`ntool_timeout_sec = 600`n"
Write-Utf8NoBom -Path $codexSnippetPath -Text $tomlSnippet

# 2. 安装通用 Agent Skill（~/.agents/skills/xmu-study-assistant）
$skillBase = if ($CodexDirectory) { Join-Path $CodexDirectory 'skills' } else { Join-Path $env:USERPROFILE '.agents\skills' }
$installedSkill = Install-Skill -BundleRoot $bundleRoot -TargetBase $skillBase

# 3. 按需写入客户端配置文件（已有配置均先同目录备份）
$configured = New-Object System.Collections.Generic.List[string]
$targets = @()
if ($Client -eq 'all') {
    $targets = @('codex', 'claude', 'cursor', 'kimi', 'dsh')
} elseif ($Client -eq 'auto') {
    if ((Test-Path -LiteralPath (Join-Path $env:USERPROFILE '.codex')) -or $CodexDirectory) { $targets += 'codex' }
    if (Test-Path -LiteralPath (Join-Path $env:APPDATA 'Claude')) { $targets += 'claude' }
    if (Test-Path -LiteralPath (Join-Path $env:USERPROFILE '.cursor')) { $targets += 'cursor' }
    if (Test-Path -LiteralPath (Join-Path $env:USERPROFILE '.kimi')) { $targets += 'kimi' }
    if ($ProjectDir -or (Test-Path -LiteralPath (Join-Path (Get-Location).Path '.dsh'))) { $targets += 'dsh' }
} elseif ($Client -ne 'json') {
    $targets = @($Client)
}

foreach ($t in $targets) {
    switch ($t) {
        'codex' {
            $p = Install-CodexConfig -ServerPath $server -ServerArgs $serverArgs -CodexDir $CodexDirectory
            $configured.Add("Codex: $p")
        }
        'claude' {
            $p = Join-Path $env:APPDATA 'Claude\claude_desktop_config.json'
            Merge-JsonMcpConfig -ConfigPath $p -ServerPath $server -ServerArgs $serverArgs
            $configured.Add("Claude Desktop: $p")
        }
        'cursor' {
            $p = Join-Path $env:USERPROFILE '.cursor\mcp.json'
            Merge-JsonMcpConfig -ConfigPath $p -ServerPath $server -ServerArgs $serverArgs
            $configured.Add("Cursor: $p")
        }
        'kimi' {
            $p = Join-Path $env:USERPROFILE '.kimi\mcp.json'
            Merge-JsonMcpConfig -ConfigPath $p -ServerPath $server -ServerArgs $serverArgs
            $configured.Add("Kimi CLI: $p")
        }
        'dsh' {
            $baseDir = if ($ProjectDir) { $ProjectDir } else { (Get-Location).Path }
            $p = Join-Path $baseDir '.dsh\mcp.json'
            Merge-JsonMcpConfig -ConfigPath $p -ServerPath $server -ServerArgs $serverArgs -IncludeCwdAndEnv
            $configured.Add("dsh: $p")
        }
    }
}

Write-Output "已生成最新通用配置片段："
Write-Output "  - 通用 JSON（豆包 Work / Kimi / Cherry Studio / Trae / Windsurf / Cline / Antigravity 等）：$genericJsonPath"
Write-Output "  - dsh 片段：$dshSnippetPath"
Write-Output "  - Codex 片段：$codexSnippetPath"
if ($installedSkill) {
    Write-Output "已同步学习 Skill：$installedSkill"
}
if ($configured.Count -gt 0) {
    Write-Output "已自动写入以下客户端配置（原配置均已同目录备份）："
    foreach ($item in $configured) { Write-Output "  - $item" }
} else {
    Write-Output "未自动修改任何客户端文件；如需自动写入指定客户端，可传 -Client codex|claude|cursor|kimi|dsh|all。"
}
Write-Output ("正式交付：" + $(if ($DraftOnly) { '未启用（仅草稿）' } else { '已启用（提交前由本机窗口请求确认）' }))
Write-Output "提示：豆包 Work、Kimi 桌面端、Cherry Studio 等图形化客户端，请在「MCP 设置 -> 新增 STDIO / 导入 JSON」中直接粘贴 MCP通用配置.json。"
