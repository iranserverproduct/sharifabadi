$ErrorActionPreference = 'Stop'
$deps = Join-Path $env:USERPROFILE '.cache/codex-runtimes/codex-primary-runtime/dependencies'
$env:NODE_PATH = Join-Path $deps 'node/node_modules'
$node = Join-Path $deps 'node/bin/node.exe'
$python = Join-Path $deps 'python/python.exe'
& $node (Join-Path $PSScriptRoot 'manual-browser.cjs') $python
exit $LASTEXITCODE
