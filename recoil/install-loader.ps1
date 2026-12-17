# Injects the VALORANT recoil/camera/movement override loader into OpenVaim.
# It finds the renderer bundle that defines the recoil resolver (anchor below) in every
# site/**/next/js copy, backs it up (.valbak) and injects an import + a call that mutates
# the live hN (recoil+camera) and oM (movement) tables. Reversible with -Uninstall.
#
#   powershell -ExecutionPolicy Bypass -File install-loader.ps1 [-Mjs .\valorant-recoil.mjs] [-App <resources>] [-Uninstall]
#
# Generate valorant-recoil.mjs first with: python make_loader.py  (needs the dumper output).
# Tested on OpenVaim 1.4.x. Close OpenVaim before running.
param(
  [string]$App = (Join-Path $env:LOCALAPPDATA 'Programs\openVaim\resources'),
  [string]$Mjs = (Join-Path $PSScriptRoot 'valorant-recoil.mjs'),
  [switch]$Uninstall
)
$ErrorActionPreference = "Stop"

$ANCHOR = 'function pN(n){return hN[n]??null}'
$INJECT = 'function pN(n){return hN[n]??null}try{__applyValRecoil(hN,oM)}catch(e){console.error("[val-recoil]",e)}'
$IMPORT = 'import{applyValorantRecoil as __applyValRecoil}from"/local/valorant-recoil.mjs";'
$MARK   = '__applyValRecoil'

# find every bundle that contains the anchor (filename/hash varies by build)
$bundles = Get-ChildItem -Path (Join-Path $App 'site') -Recurse -Filter '*.js' -ErrorAction SilentlyContinue |
  Where-Object { (Select-String -Path $_.FullName -SimpleMatch -Pattern $ANCHOR -Quiet) } |
  Select-Object -ExpandProperty FullName
if (-not $bundles) { throw "recoil bundle (anchor) not found under $App\site - wrong path or unsupported build." }
$localDirs = @((Join-Path $App 'site\local'), (Join-Path $App 'base\local'))

if ($Uninstall) {
  foreach ($b in $bundles) {
    $bak = "$b.valbak"
    if (Test-Path $bak) { Copy-Item $bak $b -Force; Remove-Item $bak -Force; "restored: $b" } else { "no backup (skipped): $b" }
  }
  foreach ($d in $localDirs) { $t = Join-Path $d 'valorant-recoil.mjs'; if (Test-Path $t) { Remove-Item $t -Force; "removed: $t" } }
  "uninstalled."; return
}

if (-not (Test-Path $Mjs)) { throw "loader module not found: $Mjs  (run: python make_loader.py)" }

foreach ($b in $bundles) {
  $c = Get-Content $b -Raw
  if ($c.Contains($MARK)) { "already injected (skipped): $b"; continue }
  $bak = "$b.valbak"
  if (-not (Test-Path $bak)) { Copy-Item $b $bak -Force }
  $occ = ([regex]::Matches($c, [regex]::Escape($ANCHOR))).Count
  if ($occ -ne 1) { throw "anchor not unique ($occ) in $b" }
  $c = $IMPORT + $c.Replace($ANCHOR, $INJECT)
  [System.IO.File]::WriteAllText($b, $c, (New-Object System.Text.UTF8Encoding($false)))
  "injected: $b"
}
foreach ($d in $localDirs) {
  if (-not (Test-Path $d)) { New-Item -ItemType Directory -Force $d | Out-Null }
  Copy-Item $Mjs (Join-Path $d 'valorant-recoil.mjs') -Force
  "copied mjs -> $d"
}
"installed. Restart OpenVaim."
