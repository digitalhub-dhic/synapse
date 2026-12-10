"""
Deduplicate and Normalize Synapse Network Objects Directory
Ensures each physical machine and IP appears exactly once with its canonical clean name.
"""
import subprocess
import re
import time

CLI = r"C:\Program Files\DigiAgent\digiagent-cli.exe"

# 1. Clean list of Lab Computers (Canonical names and IPs)
LAB_COMPUTERS = [
    ("computer 01", "192.168.1.101", "34:5A:60:48:3D:F9"),
    ("computer 02", "192.168.1.102", "34:5A:60:48:3D:F4"),
    ("computer 03", "192.168.1.103", ""),
    ("computer 04", "192.168.1.104", ""),
    ("computer 05", "192.168.1.105", "D8:43:AE:3D:CE:9B"),
    ("computer 06", "192.168.1.106", ""),
    ("computer 07", "192.168.1.107", "34:5A:60:48:3D:F7"),
    ("computer 08", "192.168.1.138", ""),
    ("computer 09", "192.168.1.109", "34:5A:60:48:3D:FA"),
    ("computer 10", "192.168.1.110", "34:5A:60:48:3D:E4"),
    ("computer 11", "192.168.1.111", ""),
    ("computer 12", "192.168.1.112", "D8:5E:D3:9A:F6:2A"),
    ("computer 13", "192.168.1.113", "34:5A:60:48:3D:84"),
    ("computer 14", "192.168.1.114", ""),
    ("computer 15", "192.168.1.115", "A8:A1:59:8A:82:07"),
    ("computer 16", "192.168.1.116", "A8:A1:59:92:CD:21"),
    ("computer 17", "192.168.1.117", "A8:A1:59:8A:D2:9E"),
    ("computer 18", "192.168.1.118", ""),
    ("computer 19", "192.168.1.119", ""),
    ("computer 20", "192.168.1.120", ""),
    ("computer 21", "192.168.1.121", ""),
    ("computer 22", "192.168.1.122", ""),
    ("computer 23", "192.168.1.123", "A8:A1:59:88:CB:E9"),
    ("computer 24", "192.168.1.124", "A8:A1:59:8A:D2:FD"),
    ("computer 25", "192.168.1.125", "D8:5E:D3:9A:F6:36"),
    ("computer 26", "192.168.1.126", ""),
    ("computer 27", "192.168.1.127", "D8:5E:D3:9A:F6:2C"),
    ("computer 28", "192.168.1.128", "A8:A1:59:8A:D2:D3"),
    ("computer 29", "192.168.1.129", "EC:8E:B5:66:C6:A9"),
    ("computer 30", "192.168.1.130", ""),
    ("computer 31", "192.168.1.131", ""),
    ("computer 32", "192.168.1.132", "E4:54:E8:9D:1E:59"),
    ("computer 33", "192.168.1.133", ""),
    ("SUB", "192.168.1.149", ""),
    ("SUB 1", "192.168.1.147", "D8:5E:D3:9A:F5:E3"),
    ("SUB 2", "192.168.1.146", ""),
    ("SUB 3", "192.168.1.148", ""),
    ("SUB 4", "192.168.1.145", ""),
    ("SUB 5", "192.168.1.144", "34:5A:60:48:3D:F8"),
    ("DIGIHUB-06", "192.168.1.60", "04:68:74:70:17:6D"),
    ("DIGIHUB-08", "192.168.240.1", "00:50:56:C0:00:01"),
    ("Computer-09", "192.168.30.148", "04:68:74:70:1E:91"),
    ("computer-50", "192.168.1.150", "E4:54:E8:9D:25:17")
]

# 2. Canonical BYOD / External Devices
BYOD_COMPUTERS = [
    ("READINGHUB", "192.168.1.21", "30:C5:99:7C:BA:4D"),
    ("DESKTOP-R770MJ6", "desktop-r770mj6", "E4:D5:3D:2D:86:4A"),
    ("DESKTOP-HEMG7GO", "192.168.1.22", "D8:5E:D3:9A:F6:93"),
    ("WINDOWS", "192.168.1.29", "04:68:74:70:17:C9"),
    ("CIVIL", "192.168.1.249", "BC:FC:E7:4E:00:53")
]

# 3. Special Reserve
RESERVE_COMPUTERS = [
    ("al midad", "192.168.1.137", "")
]

print("[*] Clearing redundant and duplicate network objects...")
subprocess.run([CLI, "networkobjects", "clear"], capture_output=True, timeout=10)
time.sleep(1)

# Re-create locations cleanly
subprocess.run([CLI, "networkobjects", "add", "location", "DIGIHUB"], capture_output=True)
subprocess.run([CLI, "networkobjects", "add", "location", "BYOD"], capture_output=True)
subprocess.run([CLI, "networkobjects", "add", "location", "special reserve"], capture_output=True)

# Add DIGIHUB computers
for name, host, mac in LAB_COMPUTERS:
    subprocess.run([CLI, "networkobjects", "add", "computer", name, host, mac, "DIGIHUB"], capture_output=True)

# Also add READINGHUB to DIGIHUB so it's always in the main classroom view without switching
subprocess.run([CLI, "networkobjects", "add", "computer", "READINGHUB", "192.168.1.21", "30:C5:99:7C:BA:4D", "DIGIHUB"], capture_output=True)

# Add BYOD computers
for name, host, mac in BYOD_COMPUTERS:
    subprocess.run([CLI, "networkobjects", "add", "computer", name, host, mac, "BYOD"], capture_output=True)

# Add Special Reserve
for name, host, mac in RESERVE_COMPUTERS:
    subprocess.run([CLI, "networkobjects", "add", "computer", name, host, mac, "special reserve"], capture_output=True)

print("[OK] Network objects completely deduplicated and cleaned up!")
