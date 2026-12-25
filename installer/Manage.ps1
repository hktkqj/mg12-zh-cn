#requires -Version 7.0
# Local archive patcher. No downloads, game launch, executable edits or save access.
[CmdletBinding()]
param(
    [ValidateSet('Menu','Status','Check','Install','Restore')][string]$Action='Menu',
    [string]$GameDir
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest

function Get-ByteHash([byte[]]$Bytes) {
    $algorithm=[System.Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($algorithm.ComputeHash($Bytes)).Replace('-','').ToLowerInvariant() }
    finally { $algorithm.Dispose() }
}

function Get-LocalHash([string]$File) {
    (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Expand-MgDelta([byte[]]$Source,[byte[]]$Delta,[int]$Length) {
    if ($Length -le 0 -or $Length -gt 8MB -or $Delta.Length -lt 8 -or
        [Text.Encoding]::ASCII.GetString($Delta,0,8) -cne "MGZH01`r`n") {throw '无效的补丁头。'}
    $output=[byte[]]::new($Length)
    $i=8
    $pos=0
    while ($i -lt $Delta.Length) {
        if ($i+8 -gt $Delta.Length) {throw '补丁指令不完整。'}
        $off=[BitConverter]::ToUInt32($Delta,$i)
        $n=[BitConverter]::ToUInt32($Delta,$i+4)
        $i+=8
        if ($n -eq 0 -or $n -gt ($Length-$pos)) {throw '补丁输出长度错误。'}
        if ($off -eq [uint32]::MaxValue) {
            if ($n -gt ($Delta.Length-$i)) {throw '补丁内容不完整。'}
            [Buffer]::BlockCopy($Delta,$i,$output,$pos,$n)
            $i+=$n
        } else {
            if ($off -gt $Source.Length -or $n -gt ($Source.Length-$off)) {throw '原件引用越界。'}
            [Buffer]::BlockCopy($Source,$off,$output,$pos,$n)
        }
        $pos+=$n
    }
    if ($pos -ne $Length) {throw '补丁不完整。'}
    return ,$output
}

function Assert-MgClosed {
    if (Get-Process -Name 'METAL GEAR','launcher' -ErrorAction SilentlyContinue) {
        throw '请先关闭游戏和合集启动器。'
    }
}

function Set-MgArchive($Job,[byte[]]$Data,[string]$Expected,[string]$Before) {
    $tmp=$Job.Target+'.'+[guid]::NewGuid().ToString('N')+'.tmp'
    [IO.File]::WriteAllBytes($tmp,$Data)
    if ((Get-LocalHash $tmp) -ne $Expected -or (Get-LocalHash $Job.Target) -ne $Before) {
        throw '写入前校验失败，请检查磁盘和游戏版本。'
    }
    [IO.File]::Replace($tmp,$Job.Target,[System.Management.Automation.Language.NullString]::Value)
    if ((Get-LocalHash $Job.Target) -ne $Expected) {throw '写入后校验失败。'}
}

if (!$GameDir) {
    $GameDir=Split-Path -Parent $PSScriptRoot
    if (!(Test-Path -LiteralPath (Join-Path $GameDir 'fr\stage\mg1'))) {
        if ($Action -ne 'Menu') {throw '请指定 -GameDir 游戏安装目录。'}
        $GameDir=(Read-Host '输入游戏根目录（含 METAL GEAR.exe）').Trim().Trim('"')
        if (!$GameDir) {return}
    }
}
$root=(Get-Item -LiteralPath $GameDir).FullName
$manifest=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Raw -Encoding utf8 | ConvertFrom-Json
if ($manifest.build -ne 20367927 -or $manifest.appid -ne 2131680) {throw '版本清单不匹配。'}
Write-Host "MG1 / MG2 简体中文 $($manifest.version)    Steam Build 20367927"
Write-Host $root
if ($Action -eq 'Menu') {
    Write-Host '[1] 安装中文   [2] 恢复英文   [3] 离线校验补丁   [4] 查看状态   [回车] 退出'
    $Action=switch (Read-Host '请选择') {
        '1' {'Install'}
        '2' {'Restore'}
        '3' {'Check'}
        '4' {'Status'}
        default {'Exit'}
    }
    if ($Action -eq 'Exit') {return}
}
$mutate=$Action -in 'Install','Restore'
if ($mutate) {Assert-MgClosed}
if ($Action -in 'Install','Check') {
    $acf=Join-Path $root '..\..\appmanifest_2131680.acf'
    if ((Test-Path -LiteralPath $acf) -and (Get-Content -Raw -LiteralPath $acf) -notmatch '"buildid"\s+"20367927"') {
        throw 'Steam BuildID 不匹配。请等待对应版本的补丁。'
    }
}
$jobs=foreach ($game in 'mg1','mg2') {
    $meta=$manifest.games.$game
    $file=Join-Path $root "fr\stage\$game\cache\ovr_stm\ovr_eu\english.raw"
    $backup=Join-Path $root "_mg12zh\20367927\$game\english.raw"
    $bytes=[IO.File]::ReadAllBytes($file)
    $current=Get-ByteHash $bytes
    $patched=$current -eq $meta.zh
    if (!$patched -and $current -ne $meta.en) {throw "$game 资源不匹配。未覆盖未知文件。"}
    $saved=Test-Path -LiteralPath $backup
    if ($saved -and (Get-LocalHash $backup) -ne $meta.en) {throw "$game 备份异常。请保留文件并核查。"}
    $state=if ($patched) {'中文'} else {'英文'}
    Write-Host "$game 当前为${state}，备份存在 $saved"
    if ($Action -eq 'Status') {continue}
    if ($patched -and !$saved) {throw '找不到本工具的备份，请先用原先的工具恢复英文版。'}
    $source=if ($patched) {,[IO.File]::ReadAllBytes($backup)} else {,$bytes}
    if ((Get-ByteHash $source) -ne $meta.en) {throw '原件摘要异常。'}
    if ($Action -eq 'Restore') {
        $result=$source
        $wanted=$meta.en
    } else {
        $delta=[IO.File]::ReadAllBytes((Join-Path $PSScriptRoot "$game.mgdelta"))
        if ((Get-ByteHash $delta) -ne $meta.patch) {throw "$game 差分文件损坏。"}
        $result=Expand-MgDelta $source $delta $meta.size
        $wanted=$meta.zh
    }
    if ((Get-ByteHash $result) -ne $wanted) {throw "$game 重建摘要不匹配。"}
    [pscustomobject]@{Game=$game;Target=$file;Backup=$backup;Saved=$saved;Before=$current
        Expected=$wanted;Bytes=$bytes;Result=$result}
}
if (!$mutate) {Write-Host '检查完成，未写入游戏。'; return}
foreach ($job in $jobs) {
    if ($Action -eq 'Install' -and !$job.Saved) {
        [void][IO.Directory]::CreateDirectory((Split-Path -Parent $job.Backup))
        [IO.File]::Copy($job.Target,$job.Backup,$false)
        if ((Get-LocalHash $job.Backup) -ne $job.Before) {throw '备份复核失败。'}
    }
}
$changed=@()
try {
    foreach ($job in $jobs) {
        if ($job.Expected -eq $job.Before) {continue}
        Assert-MgClosed
        $changed+=$job
        Set-MgArchive $job $job.Result $job.Expected $job.Before
    }
} catch {
    $problem=$_
    foreach ($job in $changed) {
        if ((Get-LocalHash $job.Target) -eq $job.Expected) {
            Set-MgArchive $job $job.Bytes $job.Before $job.Expected
        }
    }
    throw $problem
}
if ($Action -eq 'Install') {Write-Host '汉化已安装。启动游戏后请选择 English。'}
else {Write-Host '英文原件已恢复。备份仍保留。'}
