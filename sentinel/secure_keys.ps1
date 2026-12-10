$secDir = "C:\SynapseSecureKeys\MasterPrivate"
if (-not (Test-Path $secDir)) { New-Item -ItemType Directory -Path $secDir -Force | Out-Null }
$src = "\\192.168.1.50\public\Synapse\3-Security-Keys\Master-Private-Key (RESTRICTED - TEACHER ONLY)"
if (Test-Path $src) {
    Copy-Item -Path "$src\*" -Destination $secDir -Recurse -Force
    Remove-Item -Path $src -Recurse -Force
    Write-Host "[OK] Master Private Key moved off the public share to C:\SynapseSecureKeys\MasterPrivate!"
} else {
    Write-Host "[INFO] Master Private Key already removed from public share."
}

# Verify content of public share 3-Security-Keys
Get-ChildItem "\\192.168.1.50\public\Synapse\3-Security-Keys" | Select-Object Name
