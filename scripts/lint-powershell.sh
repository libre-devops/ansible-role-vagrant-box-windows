#!/usr/bin/env bash
# Runs PSScriptAnalyzer over the PowerShell in the role's tasks and templates, in the Libre DevOps
# powershell container image, so neither CI nor a workstation has to install PowerShell.

set -euo pipefail

# renovate: datasource=docker depName=ghcr.io/libre-devops/powershell
image=ghcr.io/libre-devops/powershell:7.6@sha256:14acf739d8d2abe0234bdfefafe8ef2c8317a86caa4b8f2c838c101bb2c6b9fe

repo=$(cd -- "$(dirname -- "$0")/.." && pwd)
engine=$(command -v podman || command -v docker) || {
	echo "lint-powershell.sh: needs podman or docker" >&2
	exit 2
}

work=$(mktemp -d)
trap 'rm -rf -- "${work:?}"' EXIT
chmod 755 "$work"
uv run --no-sync python "$repo/scripts/extract-powershell.py" "$work"
cp -- "$repo/PSScriptAnalyzerSettings.psd1" "$work/"
"$engine" run --rm --volume "$work:/work:ro" --security-opt label=disable "$image" pwsh -NoProfile -Command '
	$found = Get-ChildItem -Path /work -Filter *.ps1 |
		ForEach-Object { Invoke-ScriptAnalyzer -Path $_.FullName -Settings /work/PSScriptAnalyzerSettings.psd1 }
	$found | Format-Table -AutoSize -Wrap ScriptName, Line, Severity, RuleName, Message | Out-String -Width 200
	exit [int] [bool] $found
'
echo "PSScriptAnalyzer found nothing"
