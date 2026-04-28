import requests
import time
import threading
import urllib3
from datetime import datetime

# Suppress SSL warnings for self-signed cert
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ── Configuration ─────────────────────────────
TARGET      = "https://app.localhost"  # Your stack's URL
VERIFY_SSL  = False                    # Self-signed cert — skip verification
SEPARATOR   = "─" * 60


def log(msg, level="INFO"):
    ts = datetime.now().strftime("%H:%M:%S")
    icons = {"INFO": "ℹ️ ", "WARN": "⚠️ ", "ATTACK": "🔴", "SUCCESS": "✅", "RESULT": "📊"}
    print(f"[{ts}] {icons.get(level, '  ')} {msg}")


def send_request(url, label=""):
    """Send a single HTTP request and return status code."""
    try:
        r = requests.get(url, verify=VERIFY_SSL, timeout=5)
        return r.status_code
    except requests.exceptions.ConnectionError:
        return "BANNED"   # Connection refused = Fail2Ban working
    except Exception:
        return "ERR"


# ══════════════════════════════════════════════
#  ATTACK 1: Path Scanner / Enumeration
#  Simulates a bot scanning for hidden files,
#  admin panels, and common vulnerabilities.
#  Each generates a 404 — Fail2Ban counts these.
# ══════════════════════════════════════════════
def attack_path_scanner():
    print(f"\n{SEPARATOR}")
    log("ATTACK 1: Path Scanner / Enumeration", "ATTACK")
    log("Simulating automated vulnerability scanner...", "ATTACK")
    print(SEPARATOR)

    common_paths = [
        "/.env", "/admin", "/wp-admin", "/config.php",
        "/phpinfo.php", "/.git/config", "/backup.zip",
        "/api/v1/users", "/.htaccess", "/server-status",
        "/actuator/health", "/.aws/credentials", "/etc/passwd",
        "/robots.txt", "/sitemap.xml", "/.DS_Store",
        "/admin/login", "/administrator", "/wp-login.php",
        "/cgi-bin/", "/phpmyadmin", "/manager/html",
    ]

    results = {"200": 0, "404": 0, "403": 0, "429": 0, "BANNED": 0}

    for i, path in enumerate(common_paths):
        url = f"{TARGET}{path}"
        code = send_request(url)
        results[str(code)] = results.get(str(code), 0) + 1
        log(f"  GET {path:<30} → {code}", "ATTACK")
        time.sleep(0.1)

        if code == "BANNED":
            log("IP has been BANNED by Fail2Ban! Attack stopped.", "SUCCESS")
            break

    print()
    log(f"Scanner results: {results}", "RESULT")


# ══════════════════════════════════════════════
#  ATTACK 2: Rate Limit Flood
#  Fires 150 rapid requests to trigger Traefik's
#  rate limiter (set to 100 req/s burst 50).
#  You'll see 429s spike on Grafana.
# ══════════════════════════════════════════════
def attack_rate_flood():
    print(f"\n{SEPARATOR}")
    log("ATTACK 2: Rate Limit Flood", "ATTACK")
    log("Sending 150 rapid requests to trigger rate limiting...", "ATTACK")
    print(SEPARATOR)

    results = {"200": 0, "429": 0, "BANNED": 0, "other": 0}
    start = time.time()

    for i in range(150):
        code = send_request(TARGET)
        key = str(code) if str(code) in results else "other"
        results[key] += 1

        if i % 25 == 0:
            log(f"  Sent {i+1}/150 requests — 200:{results['200']} 429:{results['429']} banned:{results['BANNED']}", "ATTACK")

        if code == "BANNED":
            log("IP BANNED mid-flood! Fail2Ban activated.", "SUCCESS")
            break

        time.sleep(0.01)  # 10ms between requests = 100 req/s

    elapsed = time.time() - start
    log(f"Flood completed in {elapsed:.1f}s", "RESULT")
    log(f"Results — 200 OK: {results['200']} | 429 Rate Limited: {results['429']} | Banned: {results['BANNED']}", "RESULT")

    if results['429'] > 0:
        log("✓ Rate limiter is working! 429s confirmed on Grafana.", "SUCCESS")
    if results['BANNED'] > 0:
        log("✓ Fail2Ban ban confirmed! IP rejected at iptables level.", "SUCCESS")


# ══════════════════════════════════════════════
#  ATTACK 3: Concurrent Connection Storm
#  Launches 20 parallel threads each sending
#  10 requests simultaneously — tests how the
#  stack handles burst concurrency.
# ══════════════════════════════════════════════
def attack_concurrent_storm():
    print(f"\n{SEPARATOR}")
    log("ATTACK 3: Concurrent Connection Storm", "ATTACK")
    log("Launching 20 parallel threads × 10 requests each...", "ATTACK")
    print(SEPARATOR)

    results = {"success": 0, "limited": 0, "banned": 0}
    lock = threading.Lock()

    def worker(thread_id):
        for _ in range(10):
            code = send_request(TARGET, f"T{thread_id}")
            with lock:
                if code == 200:
                    results["success"] += 1
                elif code == 429:
                    results["limited"] += 1
                elif code == "BANNED":
                    results["banned"] += 1
            time.sleep(0.05)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(20)]
    start = time.time()
    for t in threads: t.start()
    for t in threads: t.join()
    elapsed = time.time() - start

    log(f"Storm completed in {elapsed:.1f}s — 200 threads × 10 req = 200 total", "RESULT")
    log(f"Success: {results['success']} | Rate Limited: {results['limited']} | Banned: {results['banned']}", "RESULT")


# ══════════════════════════════════════════════
#  MAIN — Run All Attacks Sequentially
# ══════════════════════════════════════════════
def main():
    print(f"\n{'═' * 60}")
    print("  🔴  ATTACK SIMULATION — NGINX + TRAEFIK SECURITY STACK")
    print(f"  Target: {TARGET}")
    print(f"  Time:   {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'═' * 60}")
    print()
    log("Open Grafana at https://grafana.localhost to watch live!", "INFO")
    log("Dashboard: 'Traefik + NGINX Security Dashboard'", "INFO")
    print()

    input("Press ENTER to begin Attack 1 (Path Scanner)...")
    attack_path_scanner()

    print()
    input("Press ENTER to begin Attack 2 (Rate Flood)...")
    attack_rate_flood()

    print()
    input("Press ENTER to begin Attack 3 (Concurrent Storm)...")
    attack_concurrent_storm()

    print(f"\n{'═' * 60}")
    log("All attacks completed.", "SUCCESS")
    log("Check Grafana for the full attack timeline graph.", "SUCCESS")
    log("Run: docker exec fail2ban fail2ban-client status traefik-auth", "INFO")
    log("  to see banned IPs.", "INFO")
    print(f"{'═' * 60}\n")


if __name__ == "__main__":
    main()
