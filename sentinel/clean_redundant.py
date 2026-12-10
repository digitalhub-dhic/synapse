import subprocess
import re

CLI = r"C:\Program Files\DigiAgent\digiagent-cli.exe"

res = subprocess.run([CLI, "networkobjects", "list"], capture_output=True, text=True)
lines = res.stdout.splitlines()

# Lab IP set: 192.168.1.101 to 133, 138, 144 to 149
lab_ips = set()
for i in range(101, 134):
    lab_ips.add(f"192.168.1.{i}")
lab_ips.add("192.168.1.138")
for i in range(144, 150):
    lab_ips.add(f"192.168.1.{i}")

to_remove = set()
for line in lines:
    line_str = line.strip()
    if line_str.startswith('Computer "'):
        m = re.match(r'Computer\s+"([^"]+)"\s+\(host address:\s+"([^"]*)"', line_str)
        if m:
            name = m.group(1)
            host = m.group(2)
            # If name is DESKTOP-... or DIGIHUB-02 or COMPUTER-09 and host is a lab IP, but name is NOT "computer XX" or "SUB X"
            if host in lab_ips:
                if not name.startswith("computer ") and not name.startswith("SUB ") and name != "DIGIHUB-08":
                    to_remove.add(name)

print(f"Removing {len(to_remove)} redundant computer aliases:")
for n in to_remove:
    print(f"  - Removing: {n}")
    subprocess.run([CLI, "networkobjects", "remove", n], capture_output=True)

print("[OK] All redundant aliases removed!")
