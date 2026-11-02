[CmdletBinding()]
param([string]$SourceDirectory='')
$ErrorActionPreference='Stop'
$projectRoot=Split-Path $PSScriptRoot -Parent
if (!$SourceDirectory) { $SourceDirectory=Join-Path $projectRoot '.deps/openjdk17-bsd' }
$SourceDirectory=[IO.Path]::GetFullPath($SourceDirectory)
$sourceLock=Get-Content -LiteralPath (Join-Path $projectRoot 'native/openjdk/source.lock.json') -Raw -Encoding utf8 | ConvertFrom-Json
function Git-Checked([string[]]$Arguments) {
    & git @Arguments
    if($LASTEXITCODE -ne 0) { throw "OpenJDK source operation failed: git $($Arguments -join ' ')" }
}
$created=$false
if (!(Test-Path -LiteralPath (Join-Path $SourceDirectory '.git'))) {
    if (Test-Path -LiteralPath $SourceDirectory) { throw 'Source directory exists without a Git repository; choose an empty destination.' }
    Git-Checked @('-c','core.autocrlf=false','clone','--no-checkout','--filter=blob:none',$sourceLock.repository,$SourceDirectory)
    $created=$true
}
$gitOptions=@('-c',"safe.directory=$($SourceDirectory.Replace('\','/'))",'-c','core.autocrlf=false','-C',$SourceDirectory)
$status=& git @gitOptions status --porcelain
if($LASTEXITCODE -ne 0) { throw 'Cannot inspect OpenJDK checkout.' }
if(!$created -and $status) { throw 'OpenJDK checkout has local changes. Preserve them and use a separate SourceDirectory.' }
$commitExists=& git @gitOptions cat-file -t $sourceLock.commit 2>$null
if($LASTEXITCODE -ne 0 -or $commitExists -ne 'commit') { Git-Checked ($gitOptions+@('fetch','--depth=1','origin',$sourceLock.commit)) }
Git-Checked ($gitOptions+@('checkout','--detach',$sourceLock.commit))
$actualCommit=(& git @gitOptions rev-parse HEAD).Trim()
$actualTree=(& git @gitOptions rev-parse 'HEAD^{tree}').Trim()
if($actualCommit -ne $sourceLock.commit -or $actualTree -ne $sourceLock.tree) { throw 'OpenJDK commit or Git source tree did not match its lock.' }
foreach($file in $sourceLock.files) {
    $path=Join-Path $SourceDirectory $file.path
    if(!(Test-Path -LiteralPath $path)) { throw "Missing pinned OpenJDK source: $($file.path)" }
    if((Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant() -ne $file.sha256) { throw "OpenJDK source hash mismatch: $($file.path)" }
}
Write-Host "Pinned OpenJDK BSD source verified: $actualCommit"
Write-Host 'This downloads source only. It does not provide a PS4 JVM.'
