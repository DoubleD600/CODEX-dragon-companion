param([string]$Remote = 'origin')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $root
try {
    $url = & git remote get-url --push $Remote
    if ($LASTEXITCODE -ne 0 -or $url -notmatch '^(https://github\.com/|git@github\.com:)DoubleD600/CODEX-dragon-companion(\.git)?$') {
        throw 'Check the target repository before publishing'
    }
    $tree = & git status --porcelain
    if ($LASTEXITCODE -ne 0 -or $tree) {throw 'Commit the reviewed release files first'}
    $branch = & git branch --show-current
    if ($LASTEXITCODE -ne 0 -or $branch -ne 'main') {throw 'Publish from main'}
    $version = (Get-Content -LiteralPath 'src/dragon_companion/__init__.py' -Raw)
    if ($version -notmatch '__version__\s*=\s*["'']([0-9]+\.[0-9]+\.[0-9]+)["'']') {throw 'Cannot read package version'}
    $tag = "v$($Matches[1])"
    $head = & git rev-parse HEAD
    $target = & git rev-parse --verify "refs/tags/$tag^{commit}"
    if ($LASTEXITCODE -ne 0 -or $head -ne $target) {throw "Prepare the reviewed local tag $tag at HEAD first"}
    & git push --atomic $Remote 'main:refs/heads/main' "refs/tags/$tag"
    if ($LASTEXITCODE -ne 0) {throw 'Push failed'}
    Write-Output "Watch Verify and release on GitHub Actions for $tag"
} finally {
    Pop-Location
}
