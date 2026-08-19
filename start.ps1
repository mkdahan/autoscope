param(
  [switch]$ApiOnly,
  [switch]$WebOnly
)

& (Join-Path $PSScriptRoot "run-autoscope.ps1") @PSBoundParameters
