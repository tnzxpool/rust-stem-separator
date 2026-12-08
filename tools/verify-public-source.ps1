param([string]$SourceRoot = (Split-Path -Parent $PSScriptRoot))

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $SourceRoot).Path.TrimEnd('\', '/')
$rootItem = Get-Item -LiteralPath $root -Force
if ($rootItem.Attributes -band [IO.FileAttributes]::ReparsePoint) {
    throw "Public source root is a reparse point: $root"
}

# These project-local directories are deliberately excluded from the source
# package. Do not descend into build output or private model and audio data.
$excludedRootDirs = @('.git', '.target', 'target', '.runtime', 'cache',
    'data', 'downloads', 'models')
$allowedDirs = @('src', 'src/bin', 'tests', 'tools', 'vendor', 'vendor/demucs-onnx',
    'vendor/demucs-onnx/src', 'vendor/demucs-onnx/src/bin',
    'vendor/candle-roformer', 'vendor/candle-roformer/src',
    'vendor/candle-roformer/src/model', 'vendor/candle-roformer/src/whisper',
    'vendor/candle-roformer/assets', 'vendor/candle-roformer/assets/whisper')
$allowedFiles = @('.gitignore', 'Cargo.toml', 'Cargo.lock', 'LICENSE',
    'README.md', 'STATUS.md', 'THIRD_PARTY.md', 'MODULE_CONTRACT.md', 'MODEL_ACQUISITION.md',
    'MODEL_CATALOG.json', 'tools/verify-public-source.ps1',
    'tools/stage-public-source.ps1',
    'vendor/demucs-onnx/Cargo.toml', 'vendor/demucs-onnx/LICENSE',
    'vendor/demucs-onnx/README.md', 'vendor/demucs-onnx/UPSTREAM.md',
    'vendor/candle-roformer/Cargo.toml', 'vendor/candle-roformer/LICENSE',
    'vendor/candle-roformer/README.md', 'vendor/candle-roformer/UPSTREAM.md',
    'vendor/candle-roformer/assets/whisper/README.md',
    'vendor/candle-roformer/assets/whisper/melfilters.bytes',
    'vendor/candle-roformer/assets/whisper/melfilters128.bytes')

$stack = [Collections.Generic.Stack[string]]::new()
$stack.Push($root)
$problems = [Collections.Generic.List[string]]::new()
$fileCount = 0
$excludedCount = 0
while ($stack.Count -gt 0) {
    $current = $stack.Pop()
    foreach ($entry in Get-ChildItem -LiteralPath $current -Force) {
        $relative = $entry.FullName.Substring($root.Length).TrimStart('\', '/').Replace('\', '/')
        if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            $problems.Add("reparse point: $relative")
            continue
        }
        if ($entry.PSIsContainer) {
            if (($current -eq $root) -and ($excludedRootDirs -contains $entry.Name)) {
                $excludedCount++
                continue
            }
            if ($allowedDirs -contains $relative) {
                $stack.Push($entry.FullName)
            } else {
                $problems.Add("unexpected directory: $relative")
            }
            continue
        }
        $fileCount++
        $allowed = ($allowedFiles -contains $relative) -or
            ($relative -match '^src/(bin/)?[^/]+\.rs$') -or
            ($relative -match '^tests/[^/]+\.rs$') -or
            ($relative -match '^vendor/demucs-onnx/src/(bin/)?[^/]+\.rs$') -or
            ($relative -match '^vendor/candle-roformer/src/([^/]+/)?[^/]+\.rs$')
        if (-not $allowed) { $problems.Add("unexpected file: $relative") }
    }
}
if ($problems.Count -gt 0) {
    throw "Public source verification failed: $($problems -join '; ')"
}
Write-Output "PASS: $fileCount allowlisted source files; $excludedCount private/build directories excluded; no weights, audio, binaries or reparse points in the source package."
