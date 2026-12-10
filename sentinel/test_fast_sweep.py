"""
Fast Subnet Sweeper Test for Synapse Agents on Port 11100
"""
import socket
from concurrent.futures import ThreadPoolExecutor

def check_ip(ip):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(0.5)
    try:
        s.connect((ip, 11100))
        s.close()
        return ip, True
    except Exception:
        return ip, False

def run_sweep():
    ips = [f"192.168.1.{i}" for i in range(1, 255)]
    found = []
    with ThreadPoolExecutor(max_workers=50) as executor:
        results = executor.map(check_ip, ips)
        for ip, is_open in results:
            if is_open:
                found.append(ip)
    return found

if __name__ == "__main__":
    import time
    t0 = time.time()
    active_agents = run_sweep()
    t1 = time.time()
    print(f"Sweep completed in {t1-t0:.2f} seconds!")
    print(f"Active Synapse agents found ({len(active_agents)}):")
    for a in active_agents:
        print(f"  - {a}")
