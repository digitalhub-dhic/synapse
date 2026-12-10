"""
Synapse Git Auto-Sync Engine
Automatically syncs all app modifications, core patches, deployment scripts,
and version manifests into the git repository and pushes directly to GitHub.
"""

import os
import sys
import shutil
import subprocess
import json
from datetime import datetime

REPO_DIR = os.path.dirname(os.path.abspath(__file__))
BUILD_SRC_ROOT = r"C:\Users\administrator\Documents\Codex\2026-10-06\c-users-administrator-documents-veyon-4\work\DigiAgent-build"
PROGRAM_FILES = r"C:\Program Files\DigiAgent"
SENTINEL_DIR = r"C:\SynapseAISentinel"
LINUX_DIR = r"C:\SynapseLinux"
SERVER_SHARE = r"\\192.168.1.50\public\Synapse"

# File mappings: (source_path, repo_dest_path)
SYNC_MAPPINGS = [
    # Core & UI
    (os.path.join(BUILD_SRC_ROOT, r"core\src\LockWidget.cpp"),
     os.path.join(REPO_DIR, r"core-patches\LockWidget.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"core\src\LockWidget.h"),
     os.path.join(REPO_DIR, r"core-patches\LockWidget.h")),
    (os.path.join(BUILD_SRC_ROOT, r"core\src\PlatformInputDeviceFunctions.h"),
     os.path.join(REPO_DIR, r"core-patches\PlatformInputDeviceFunctions.h")),

    # ScreenLock Plugin
    (os.path.join(BUILD_SRC_ROOT, r"plugins\screenlock\ScreenLockFeaturePlugin.cpp"),
     os.path.join(REPO_DIR, r"core-patches\ScreenLockFeaturePlugin.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"plugins\screenlock\ScreenLockFeaturePlugin.h"),
     os.path.join(REPO_DIR, r"core-patches\ScreenLockFeaturePlugin.h")),

    # PowerControl Plugin
    (os.path.join(BUILD_SRC_ROOT, r"plugins\powercontrol\PowerDownTimeInputDialog.cpp"),
     os.path.join(REPO_DIR, r"core-patches\PowerDownTimeInputDialog.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"plugins\powercontrol\PowerDownTimeInputDialog.h"),
     os.path.join(REPO_DIR, r"core-patches\PowerDownTimeInputDialog.h")),
    (os.path.join(BUILD_SRC_ROOT, r"plugins\powercontrol\PowerControlFeaturePlugin.cpp"),
     os.path.join(REPO_DIR, r"core-patches\PowerControlFeaturePlugin.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"plugins\powercontrol\PowerControlFeaturePlugin.h"),
     os.path.join(REPO_DIR, r"core-patches\PowerControlFeaturePlugin.h")),

    # Master Application Components
    (os.path.join(BUILD_SRC_ROOT, r"master\src\ComputerSelectPanel.cpp"),
     os.path.join(REPO_DIR, r"core-patches\ComputerSelectPanel.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\ComputerSelectPanel.h"),
     os.path.join(REPO_DIR, r"core-patches\ComputerSelectPanel.h")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\ComputerInspectorPanel.cpp"),
     os.path.join(REPO_DIR, r"core-patches\ComputerInspectorPanel.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\ComputerInspectorPanel.h"),
     os.path.join(REPO_DIR, r"core-patches\ComputerInspectorPanel.h")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\CheckableItemProxyModel.cpp"),
     os.path.join(REPO_DIR, r"core-patches\CheckableItemProxyModel.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\CheckableItemProxyModel.h"),
     os.path.join(REPO_DIR, r"core-patches\CheckableItemProxyModel.h")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\ComputerItemDelegate.cpp"),
     os.path.join(REPO_DIR, r"core-patches\ComputerItemDelegate.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\ComputerItemDelegate.h"),
     os.path.join(REPO_DIR, r"core-patches\ComputerItemDelegate.h")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\ComputerMonitoringView.cpp"),
     os.path.join(REPO_DIR, r"core-patches\ComputerMonitoringView.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\ComputerMonitoringView.h"),
     os.path.join(REPO_DIR, r"core-patches\ComputerMonitoringView.h")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\ComputerMonitoringModel.cpp"),
     os.path.join(REPO_DIR, r"core-patches\ComputerMonitoringModel.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\ComputerMonitoringModel.h"),
     os.path.join(REPO_DIR, r"core-patches\ComputerMonitoringModel.h")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\MainWindow.cpp"),
     os.path.join(REPO_DIR, r"core-patches\MainWindow.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\MainWindow.h"),
     os.path.join(REPO_DIR, r"core-patches\MainWindow.h")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\MainToolBar.cpp"),
     os.path.join(REPO_DIR, r"core-patches\MainToolBar.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"master\src\MainToolBar.h"),
     os.path.join(REPO_DIR, r"core-patches\MainToolBar.h")),

    # Windows Platform Plugin
    (os.path.join(BUILD_SRC_ROOT, r"plugins\platform\windows\WindowsInputDeviceFunctions.cpp"),
     os.path.join(REPO_DIR, r"core-patches\WindowsInputDeviceFunctions.cpp")),
    (os.path.join(BUILD_SRC_ROOT, r"plugins\platform\windows\WindowsInputDeviceFunctions.h"),
     os.path.join(REPO_DIR, r"core-patches\WindowsInputDeviceFunctions.h")),

    # Themes & Styles
    (os.path.join(PROGRAM_FILES, "custom_theme.qss"),
     os.path.join(REPO_DIR, r"core-patches\custom_theme.qss")),
    (os.path.join(PROGRAM_FILES, "synapse_white_green.qss"),
     os.path.join(REPO_DIR, r"core-patches\synapse_white_green.qss")),

    # Auto-Updater & deployment manifests
    (os.path.join(SERVER_SHARE, r"4-Auto-Updater\client_version.json"),
     os.path.join(REPO_DIR, r"deploy\4-Auto-Updater\client_version.json")),
    (os.path.join(SERVER_SHARE, r"4-Auto-Updater\Check-And-AutoUpdate.ps1"),
     os.path.join(REPO_DIR, r"deploy\4-Auto-Updater\Check-And-AutoUpdate.ps1")),
    (os.path.join(SERVER_SHARE, r"4-Auto-Updater\Payload\client_config.json"),
     os.path.join(REPO_DIR, r"deploy\4-Auto-Updater\Payload\client_config.json")),

    # Linux scripts
    (os.path.join(SERVER_SHARE, r"2-Linux\BYOD\install-synapse-byod.sh"),
     os.path.join(REPO_DIR, r"deploy\2-Linux\BYOD\install-synapse-byod.sh")),
    (os.path.join(SERVER_SHARE, r"2-Linux\Lab\install-synapse-lab.sh"),
     os.path.join(REPO_DIR, r"deploy\2-Linux\Lab\install-synapse-lab.sh")),

    # Sentinel (C:\SynapseAISentinel -> sentinel/)
    (os.path.join(SENTINEL_DIR, "synapse_sentinel_engine.py"),
     os.path.join(REPO_DIR, r"sentinel\synapse_sentinel_engine.py")),
    (os.path.join(SENTINEL_DIR, "sentinel_daemon.py"),
     os.path.join(REPO_DIR, r"sentinel\sentinel_daemon.py")),
    (os.path.join(SENTINEL_DIR, "sentinel_config.json"),
     os.path.join(REPO_DIR, r"sentinel\sentinel_config.json")),
    (os.path.join(SENTINEL_DIR, "SynapseBYODGuard.py"),
     os.path.join(REPO_DIR, r"sentinel\SynapseBYODGuard.py")),
    (os.path.join(SENTINEL_DIR, "SynapseWatchdog.py"),
     os.path.join(REPO_DIR, r"sentinel\SynapseWatchdog.py")),
    (os.path.join(SENTINEL_DIR, "SynapseFleetDiscovery.py"),
     os.path.join(REPO_DIR, r"sentinel\SynapseFleetDiscovery.py")),
    (os.path.join(SENTINEL_DIR, "byod_fleet_manager.py"),
     os.path.join(REPO_DIR, r"sentinel\byod_fleet_manager.py")),
    (os.path.join(SENTINEL_DIR, r"templates\dashboard.html"),
     os.path.join(REPO_DIR, r"sentinel\templates\dashboard.html")),
    (os.path.join(SENTINEL_DIR, r"build_installer_lab\Synapse-Setup-Lab.nsi"),
     os.path.join(REPO_DIR, r"sentinel\build_installer_lab\Synapse-Setup-Lab.nsi")),
    (os.path.join(SENTINEL_DIR, r"build_installer_lab\installer_builder_lab.py"),
     os.path.join(REPO_DIR, r"sentinel\build_installer_lab\installer_builder_lab.py")),

    # Linux agent (C:\SynapseLinux -> linux/)
    (os.path.join(LINUX_DIR, "synapse_linux_agent.py"),
     os.path.join(REPO_DIR, r"linux\synapse_linux_agent.py")),
    (os.path.join(LINUX_DIR, "install-agent.sh"),
     os.path.join(REPO_DIR, r"linux\install-agent.sh")),
    (os.path.join(LINUX_DIR, "run-synapse.sh"),
     os.path.join(REPO_DIR, r"linux\run-synapse.sh")),
    (os.path.join(LINUX_DIR, "agent.conf"),
     os.path.join(REPO_DIR, r"linux\agent.conf")),
    (os.path.join(LINUX_DIR, "synapse-agent.service"),
     os.path.join(REPO_DIR, r"linux\synapse-agent.service")),
    (os.path.join(LINUX_DIR, "synapse-command.desktop"),
     os.path.join(REPO_DIR, r"linux\synapse-command.desktop")),
]

def run_cmd(cmd_list, cwd=REPO_DIR):
    try:
        p = subprocess.run(cmd_list, cwd=cwd, capture_output=True, text=True, check=True)
        return p.stdout.strip()
    except subprocess.CalledProcessError as e:
        print(f"[ERR] Command failed: {' '.join(cmd_list)}")
        if e.stdout:
            print(f"Stdout: {e.stdout.strip()}")
        if e.stderr:
            print(f"Stderr: {e.stderr.strip()}")
        return None

def sync_files():
    copied = 0
    for src, dst in SYNC_MAPPINGS:
        if os.path.exists(src):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            # Compare contents
            should_copy = False
            if not os.path.exists(dst):
                should_copy = True
            else:
                try:
                    with open(src, 'rb') as f1, open(dst, 'rb') as f2:
                        b1 = f1.read().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n', b'\n')
                        b2 = f2.read().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n', b'\n')
                        if b1 != b2:
                            should_copy = True
                except Exception:
                    should_copy = True
            
            if should_copy:
                shutil.copy2(src, dst)
                copied += 1
                print(f"[SYNC] Copied: {src} -> {dst}")
        else:
            print(f"[SKIP] Source path not accessible: {src}")
    return copied

def get_latest_version():
    candidates = [
        os.path.join(SERVER_SHARE, r"4-Auto-Updater\client_version.json"),
        os.path.join(REPO_DIR, r"deploy\4-Auto-Updater\client_version.json"),
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                with open(c, 'r', encoding='utf-8-sig', errors='ignore') as f:
                    data = json.load(f)
                    return data.get('latest_version', 'latest'), data.get('changelog', '')
            except Exception as e:
                print(f"[WARN] Error reading version from {c}: {e}")
    return "update", ""

def commit_and_push(custom_message=None):
    status = run_cmd(["git", "status", "--porcelain"])
    if not status:
        print("[OK] Git working directory is clean. No app changes to push.")
        return False

    print("[*] Detected modifications in Synapse Git Repository:")
    print(status)

    version, changelog = get_latest_version()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    if custom_message:
        commit_msg = f"App update: {custom_message} ({now_str})"
    else:
        commit_msg = f"App update: Synapse v{version} ({now_str})"
        if changelog:
            commit_msg += f"\n\nRelease Notes: {changelog}"

    # Stage all changes
    run_cmd(["git", "add", "-A"])

    # Commit
    commit_res = run_cmd(["git", "commit", "-m", commit_msg])
    if commit_res:
        print(f"[OK] Committed changes:\n{commit_res}")

    # Push to origin main
    push_res = run_cmd(["git", "push", "origin", "main"])
    if push_res is not None:
        print(f"[SUCCESS] Pushed update to GitHub origin/main successfully!")
        return True
    else:
        print("[ERR] Push failed. Check network or credentials.")
        return False

def main():
    custom_msg = " ".join(sys.argv[1:]).strip() if len(sys.argv) > 1 else None
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Checking Synapse app updates for Git...")
    sync_files()
    commit_and_push(custom_msg)

if __name__ == "__main__":
    main()
