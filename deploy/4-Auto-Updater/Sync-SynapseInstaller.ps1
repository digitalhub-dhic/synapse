# Sync-SynapseInstaller.ps1
# Automates synchronization & silent installation of Synapse-Setup-Lab.exe across DigiHub lab fleet
$ErrorActionPreference = "SilentlyContinue"

# 1. Mutex to guarantee single running instance per machine
$mutex = New-Object System.Threading.Mutex($false, "Global\SynapseInstallerSync_Mutex")
if (-not $mutex.WaitOne(0, $false)) {
    exit 0
}

# 2. Candidate installer locations
$installerPaths = @(
    "\\192.168.1.50\public\Synapse\1-Windows\Lab\Synapse-Setup-Lab.exe",
    "\\fileserver\public\Synapse\1-Windows\Lab\Synapse-Setup-Lab.exe",
    "\\digihub.net\SYSVOL\digihub.net\scripts\Synapse-Setup-Lab.exe"
)

$srcInstaller = $null
foreach ($path in $installerPaths) {
    if (Test-Path $path) {
        $srcInstaller = $path
        break
    }
}

if (-not $srcInstaller) {
    $mutex.ReleaseMutex()
    exit 0
}

# 3. Retrieve metadata from source installer
$remoteItem = Get-Item -Path $srcInstaller -ErrorAction SilentlyContinue
if (-not $remoteItem -or $remoteItem.Length -lt 10485760) {
    $mutex.ReleaseMutex()
    exit 0
}

$remoteLength = $remoteItem.Length
$remoteMtime = $remoteItem.LastWriteTimeUtc.Ticks.ToString()

# 4. Read local receipt AND verify core binaries are actually present
$receiptFile = "C:\ProgramData\DigiAgent\installer_receipt.json"
$needsUpdate = $true

if (Test-Path $receiptFile) {
    try {
        $receipt = Get-Content -Path $receiptFile -Raw | ConvertFrom-Json
        if ($receipt.Length -eq $remoteLength -and $receipt.LastWriteTimeUtcTicks -eq $remoteMtime) {
            $needsUpdate = $false
        }
    } catch {
        $needsUpdate = $true
    }
}

$requiredFiles = @(
    "C:\Program Files\DigiAgent\digiagent-service.exe",
    "C:\Program Files\DigiAgent\digiagent-server.exe",
    "C:\Program Files\DigiAgent\digiagent-cli.exe",
    "C:\Program Files\DigiAgent\DigiAgentCore.dll",
    "C:\Program Files\DigiAgent\plugins\powercontrol.dll"
)
foreach ($rf in $requiredFiles) {
    if (-not (Test-Path $rf)) {
        $needsUpdate = $true
        break
    }
}

if (-not $needsUpdate) {
    $svc = Get-Service -Name "DigiAgentService" -ErrorAction SilentlyContinue
    if ($svc -and $svc.Status -ne "Running") {
        sc.exe start DigiAgentService >$null 2>&1
    }
    $mutex.ReleaseMutex()
    exit 0
}

# 5. Staging update
$stagePath = "C:\Windows\Temp\Synapse-Setup-Lab.exe"
if (Test-Path $stagePath) {
    Remove-Item -Path $stagePath -Force -ErrorAction SilentlyContinue
}

Copy-Item -Path $srcInstaller -Destination $stagePath -Force -ErrorAction SilentlyContinue

$stagedItem = Get-Item -Path $stagePath -ErrorAction SilentlyContinue
if (-not $stagedItem -or $stagedItem.Length -ne $remoteLength) {
    if (Test-Path $stagePath) { Remove-Item -Path $stagePath -Force -ErrorAction SilentlyContinue }
    $mutex.ReleaseMutex()
    exit 1
}

$stagedHash = (Get-FileHash -Path $stagePath -Algorithm SHA256).Hash

# 5b. Remove any legacy Users DENY ACE that blocks NSIS file extraction
foreach ($dir in @("C:\Program Files\DigiAgent", "C:\ProgramData\DigiAgent")) {
    if (Test-Path $dir) {
        & icacls.exe $dir /remove:d "BUILTIN\Users" /t /c /q *>$null
        & icacls.exe $dir /grant "SYSTEM:(OI)(CI)F" /grant "Administrators:(OI)(CI)F" /t /c /q *>$null
    }
}

# 6. Stop processes and service cleanly
Stop-Service -Name "DigiAgentService" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "digiagent-server" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "digiagent-worker" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "digiagent-master" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "digiagent-service" -Force -ErrorAction SilentlyContinue
Stop-Process -Name "DigiClient" -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2

# 7. Execute Silent Installation & verify binaries were actually extracted
$installProc = Start-Process -FilePath $stagePath -ArgumentList "/S" -Wait -PassThru -NoNewWindow
Start-Sleep -Seconds 3

if (-not (Test-Path "C:\Program Files\DigiAgent\digiagent-service.exe") -or -not (Test-Path "C:\Program Files\DigiAgent\DigiAgentCore.dll")) {
    Remove-Item -Path $stagePath -Force -ErrorAction SilentlyContinue
    $mutex.ReleaseMutex()
    exit 1
}

# 8. Ensure Public Key and Config (never distribute private keys to lab clients)
$keysDir = "C:\ProgramData\DigiAgent\keys"
$pubKeyDir = "$keysDir\public\Digihub"
if (-not (Test-Path $pubKeyDir)) { New-Item -ItemType Directory -Path $pubKeyDir -Force | Out-Null }

if ($env:COMPUTERNAME -ne "COMPUTER-50") {
    Remove-Item -Path "$keysDir\private" -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -Path "C:\ProgramData\Veyon\keys\private" -Recurse -Force -ErrorAction SilentlyContinue
}

$keySrc = "\\digihub.net\SYSVOL\digihub.net\scripts\Synapse\Digihub.key"
if (Test-Path $keySrc) {
    Copy-Item -Path $keySrc -Destination "$pubKeyDir\key" -Force -ErrorAction SilentlyContinue
}

$veyonPub = "C:\ProgramData\Veyon\keys\public\Digihub"
if (-not (Test-Path $veyonPub)) { New-Item -ItemType Directory -Path $veyonPub -Force | Out-Null }
if (Test-Path $keySrc) { Copy-Item -Path $keySrc -Destination "$veyonPub\key" -Force -ErrorAction SilentlyContinue }

$cfgSrc = "\\digihub.net\SYSVOL\digihub.net\scripts\Synapse\MasterConfig.json"
$cli = "C:\Program Files\DigiAgent\digiagent-cli.exe"
if ((Test-Path $cfgSrc) -and (Test-Path $cli)) {
    & $cli config import $cfgSrc *>$null
}
if (Test-Path $cli) {
    & $cli config set Authentication/Method 1 *>$null
    & $cli config set Network/FirewallExceptionEnabled 1 *>$null
    & $cli config set Windows/SoftwareSASEnabled 1 *>$null
}

# Sync latest version marker & custom theme if staged
$coreDllItem = Get-Item "C:\Program Files\DigiAgent\DigiAgentCore.dll" -ErrorAction SilentlyContinue
$prodVer = if ($coreDllItem -and $coreDllItem.VersionInfo.ProductVersion) { $coreDllItem.VersionInfo.ProductVersion } else { "4.11.9.0" }
Set-Content -Path "C:\ProgramData\DigiAgent\installed_version.txt" -Value $prodVer -Force -ErrorAction SilentlyContinue

$themeSrc = "\\192.168.1.50\public\Synapse\4-Auto-Updater\Payload\custom_theme.qss"
if (Test-Path $themeSrc) {
    Copy-Item -Path $themeSrc -Destination "C:\Program Files\DigiAgent\custom_theme.qss" -Force -ErrorAction SilentlyContinue
}

# 9. Configure Firewall, Service Auto-Start & Recovery
& netsh.exe advfirewall firewall add rule name="DIGIHUB-Synapse-Inbound" dir=in action=allow protocol=TCP localport=11100 profile=any *>$null
$svc = Get-Service -Name "DigiAgentService" -ErrorAction SilentlyContinue
if (-not $svc) {
    & sc.exe create DigiAgentService binPath= "C:\Program Files\DigiAgent\digiagent-service.exe" start= auto DisplayName= "DigiAgent Service" *>$null
}
sc.exe config DigiAgentService binPath= "C:\Program Files\DigiAgent\digiagent-service.exe" start= auto >$null 2>&1
sc.exe failure DigiAgentService reset= 0 actions= restart/1000/restart/2000/restart/5000 >$null 2>&1
sc.exe config VeyonService start= disabled >$null 2>&1
net.exe stop VeyonService >$null 2>&1
Start-Service -Name "DigiAgentService" -ErrorAction SilentlyContinue

# 10. Anti-Tamper Security: Read-execute for standard Users without blocking SYSTEM/Administrators
if (Test-Path "C:\Program Files\DigiAgent") {
    & icacls.exe "C:\Program Files\DigiAgent" /inheritance:r /grant "SYSTEM:(OI)(CI)F" /grant "Administrators:(OI)(CI)F" /grant "Users:(OI)(CI)(RX)" *>$null
}
if (Test-Path "C:\ProgramData\DigiAgent") {
    & icacls.exe "C:\ProgramData\DigiAgent" /inheritance:r /grant "SYSTEM:(OI)(CI)F" /grant "Administrators:(OI)(CI)F" /grant "Users:(OI)(CI)(RX)" *>$null
}

# 10b. Enforce Browser Lockdown & Web Proxy Blocklist
try {
    $proxyPatterns = @(
        "*shifter.io*", "*proxysite*", "*siteproxy*", "*proxyarab*", "*croxyproxy*",
        "*croxy.network*", "*blockaway.net*", "*kproxy.com*", "*hidester.com*", "*hide.me*",
        "*4everproxy*", "*filterbypass*", "*vpnbook.com*", "*whoer.net*", "*megaproxy.com*",
        "*plainproxy.com*", "*free-proxy*", "*zendproxy.com*", "*zalmos.com*", "*proxyium.com*",
        "*rammerhead.org*", "*holyuncblocker*", "*incog.works*", "*incognito.team*", "*metallic.gg*",
        "*hypertabs.io*", "*interstellar-proxy*", "*shuttleproxy*", "*nowgg.me*", "*proxxx*",
        "*proxoxx*", "*proxfree*", "*turboproxy*", "*unblock-web*", "*/web-proxy/*",
        "*web-proxy*", "*webproxy*", "*chat.muse*", "*muse.meta.com*", "chrome://flags", "edge://flags"
    )

    foreach ($browser in @("Google\Chrome", "Microsoft\Edge")) {
        $baseKey = "HKLM:\SOFTWARE\Policies\$browser"
        if (-not (Test-Path $baseKey)) { New-Item -Path $baseKey -Force | Out-Null }
        Set-ItemProperty -Path $baseKey -Name "DnsOverHttpsMode" -Value "off" -Type String
        Set-ItemProperty -Path $baseKey -Name "DeveloperToolsAvailability" -Value 2 -Type DWord
        Set-ItemProperty -Path $baseKey -Name "BlockExternalExtensions" -Value 1 -Type DWord
        
        $blkExtKey = "$baseKey\ExtensionInstallBlocklist"
        if (-not (Test-Path $blkExtKey)) { New-Item -Path $blkExtKey -Force | Out-Null }
        Set-ItemProperty -Path $blkExtKey -Name "1" -Value "*" -Type String
        
        $urlBlkKey = "$baseKey\URLBlocklist"
        if (Test-Path $urlBlkKey) { Remove-Item -Path $urlBlkKey -Recurse -Force -ErrorAction SilentlyContinue }
        New-Item -Path $urlBlkKey -Force | Out-Null
        for ($i = 0; $i -lt $proxyPatterns.Count; $i++) {
            Set-ItemProperty -Path $urlBlkKey -Name ($i + 1).ToString() -Value $proxyPatterns[$i] -Type String
        }
    }
    
    # Remove any unauthorized Muse extension files
    Get-ChildItem -Path C:\Users -Filter "*jnakhhjmpmoohbjgfccbccfoifnmbdjd*" -Recurse -Depth 8 -ErrorAction SilentlyContinue | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
} catch {}

# 11. Record updated receipt
$receiptData = @{
    InstallerPath = $srcInstaller
    Length = $remoteLength
    LastWriteTimeUtcTicks = $remoteMtime
    SHA256 = $stagedHash
    InstalledDate = (Get-Date).ToString("o")
}
$receiptData | ConvertTo-Json | Set-Content -Path $receiptFile -Force

# 12. Cleanup
Remove-Item -Path $stagePath -Force -ErrorAction SilentlyContinue

# 13. Fleet-wide SSL Certificate & Disconnect Task Sync
try {
    # Install root certs into Trusted Root
    Get-ChildItem -Path "\\digihub.net\netlogon\*.crt" -ErrorAction SilentlyContinue | ForEach-Object {
        Import-Certificate -FilePath $_.FullName -CertStoreLocation Cert:\LocalMachine\Root -ErrorAction SilentlyContinue | Out-Null
    }
    
    # Configure Edge & Chrome to start on internet-portal.digihub.net (eliminating ntp.msn.com error)
    foreach ($browser in @("Microsoft\Edge", "Google\Chrome")) {
        $p = "HKLM:\SOFTWARE\Policies\$browser"
        if (-not (Test-Path $p)) { New-Item -Path $p -Force | Out-Null }
        Set-ItemProperty -Path $p -Name "RestoreOnStartup" -Value 4 -Type DWord -Force
        Set-ItemProperty -Path $p -Name "HomepageLocation" -Value "https://internet-portal.digihub.net" -Type String -Force
        Remove-ItemProperty -Path $p -Name "NewTabPageLocation" -ErrorAction SilentlyContinue
        $urls = "$p\RestoreOnStartupURLs"
        if (-not (Test-Path $urls)) { New-Item -Path $urls -Force | Out-Null }
        Set-ItemProperty -Path $urls -Name "1" -Value "https://internet-portal.digihub.net" -Type String -Force
        
        # Auto-allow notifications silently for captive portal
        $notifKey = "$p\NotificationsAllowedForUrls"
        if (-not (Test-Path $notifKey)) { New-Item -Path $notifKey -Force | Out-Null }
        Set-ItemProperty -Path $notifKey -Name "1" -Value "https://internet-portal.digihub.net" -Type String -Force
        Set-ItemProperty -Path $notifKey -Name "2" -Value "https://192.168.1.1" -Type String -Force
        Set-ItemProperty -Path $notifKey -Name "3" -Value "https://192.168.30.1" -Type String -Force
    }

    # Ensure Windows Action Center notifications are enabled for Chrome & Edge
    foreach ($app in @("Chrome", "Microsoft.SkyDrive.Desktop")) {
        $appPath = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Notifications\Settings\$app"
        if (-not (Test-Path $appPath)) { New-Item -Path $appPath -Force | Out-Null }
        Set-ItemProperty -Path $appPath -Name "Enabled" -Value 1 -Type DWord -Force -ErrorAction SilentlyContinue
    }

    # Deploy portal-disconnect script and scheduled task
    if (Test-Path "\\dc1\sysvol\digihub.net\scripts\portal-disconnect.bat") {
        Copy-Item -Path "\\dc1\sysvol\digihub.net\scripts\portal-disconnect.bat" -Destination "C:\Windows\System32\portal-disconnect.bat" -Force -ErrorAction SilentlyContinue
    }
    if (Test-Path "\\dc1\sysvol\digihub.net\scripts\DigitalHubDisconnectTask.xml") {
        schtasks /create /tn "DigitalHub-Disconnect-On-Shutdown" /xml "\\dc1\sysvol\digihub.net\scripts\DigitalHubDisconnectTask.xml" /f >nul 2>&1
    }
} catch {}

$mutex.ReleaseMutex()
