[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$source = Join-Path $projectRoot '.deps/lwjgl3-3.3.1'
$expectedCommit = 'ad602750ad87939276d1889b28a757061e90715b'
$expectedTag = '65b1730a0cfff48110fb2d5ec3d9850442986174'
$expectedTree = 'dc05ff0dc4b07272d324a7601a106fbf11f6135b'
if (!(Test-Path -LiteralPath $source)) {
    & git clone --depth 1 --branch 3.3.1 https://github.com/LWJGL/lwjgl3.git $source
    if ($LASTEXITCODE -ne 0) { throw 'Official LWJGL source clone failed.' }
}
function Read-Ref([string]$ref) {
    $value = & git -c "safe.directory=$source" -C $source rev-parse $ref
    if ($LASTEXITCODE -ne 0) { throw "Cannot resolve LWJGL reference: $ref" }
    return "$value".Trim()
}
if ((Read-Ref 'HEAD') -ne $expectedCommit -or (Read-Ref 'refs/tags/3.3.1') -ne $expectedTag -or (Read-Ref "$expectedCommit^{tree}") -ne $expectedTree) {
    throw 'Existing LWJGL checkout differs from the pinned 3.3.1 source. Preserve it and supply the expected checkout.'
}
Write-Output "Verified LWJGL 3.3.1 source: $expectedCommit"
