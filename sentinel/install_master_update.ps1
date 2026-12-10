$ErrorActionPreference = 'Stop'
$log = 'C:\SynapseAISentinel\install_master_update.log'
try {
    $source = 'C:\SynapseAISentinel\digiagent-master.next.exe'
    $target = 'C:\Program Files\DigiAgent\digiagent-master.exe'
    $staged = 'C:\Program Files\DigiAgent\digiagent-master.exe.new'
    $backup = 'C:\SynapseAISentinel\digiagent-master.previous.' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.exe'
    if (Get-Process -Name digiagent-master,veyon-master -ErrorAction SilentlyContinue) { throw 'Synapse Command is running; close it before updating.' }
    if (!(Test-Path -LiteralPath $source) -or !(Test-Path -LiteralPath $target)) { throw 'Staged or installed executable is missing.' }
    Copy-Item -LiteralPath $source -Destination $staged -Force
    [System.IO.File]::Replace($staged, $target, $backup, $true)
    [System.IO.File]::WriteAllText($log, "Installed new master executable. Backup: $backup")
} catch {
    [System.IO.File]::WriteAllText($log, ($_ | Out-String))
    exit 1
}
