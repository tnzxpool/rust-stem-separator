param([string]$Destination)

$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path.TrimEnd('\', '/')
$project = (Resolve-Path -LiteralPath (Split-Path -Parent $source)).Path.TrimEnd('\', '/')
if (-not $Destination) {
    $Destination = Join-Path $project 'releases/rust-stem-separator-source-0.6.0'
}
$destinationFull = [IO.Path]::GetFullPath($Destination)
if (-not $destinationFull.StartsWith($project + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Destination must stay inside the VoiceFollowing project on H:'
}
if (Test-Path -LiteralPath $destinationFull) {
    throw "Destination already exists; refusing to overwrite: $destinationFull"
}
$ancestor = Split-Path -Parent $destinationFull
while ($ancestor -and $ancestor.Length -ge $project.Length) {
    if (Test-Path -LiteralPath $ancestor) {
        $item = Get-Item -LiteralPath $ancestor -Force
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "Destination ancestor is a reparse point: $ancestor"
        }
    }
    if ($ancestor -eq $project) { break }
    $ancestor = Split-Path -Parent $ancestor
}
& (Join-Path $PSScriptRoot 'verify-public-source.ps1') -SourceRoot $source

$relativeFiles = [Collections.Generic.List[string]]::new()
$relativeFiles.AddRange([string[]]@('.gitignore', 'Cargo.toml', 'Cargo.lock', 'LICENSE',
    'README.md', 'STATUS.md', 'THIRD_PARTY.md', 'MODULE_CONTRACT.md', 'MODEL_ACQUISITION.md',
    'MODEL_CATALOG.json', 'tools/verify-public-source.ps1',
    'tools/stage-public-source.ps1', 'vendor/demucs-onnx/Cargo.toml',
    'vendor/demucs-onnx/LICENSE', 'vendor/demucs-onnx/README.md',
    'vendor/demucs-onnx/UPSTREAM.md',
    'vendor/candle-roformer/Cargo.toml', 'vendor/candle-roformer/LICENSE',
    'vendor/candle-roformer/README.md', 'vendor/candle-roformer/UPSTREAM.md',
    'vendor/candle-roformer/assets/whisper/README.md',
    'vendor/candle-roformer/assets/whisper/melfilters.bytes',
    'vendor/candle-roformer/assets/whisper/melfilters128.bytes'))
foreach ($directory in @('src', 'tests', 'vendor/demucs-onnx/src', 'vendor/candle-roformer/src')) {
    Get-ChildItem -LiteralPath (Join-Path $source $directory) -Filter '*.rs' -File -Recurse |
        ForEach-Object {
            $relativeFiles.Add($_.FullName.Substring($source.Length).TrimStart('\', '/').Replace('\', '/'))
        }
}
foreach ($relative in $relativeFiles) {
    $target = Join-Path $destinationFull $relative
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
    Copy-Item -LiteralPath (Join-Path $source $relative) -Destination $target
}
& (Join-Path $PSScriptRoot 'verify-public-source.ps1') -SourceRoot $destinationFull
Write-Output "Staged $($relativeFiles.Count) source files in $destinationFull"
