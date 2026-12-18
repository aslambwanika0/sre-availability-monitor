import time
import subprocess
from datetime import datetime, timezone
import os

ENDPOINTS = {
    "api": "http://127.0.0.1:8000/api",
    "orders": "http://127.0.0.1:8000/orders",
    "search": "http://127.0.0.1:8000/search"
}

INTERVAL = float(os.getenv("INTERVAL", "30"))
TIMEOUT = float(os.getenv("TIMEOUT", "5"))
ALERT_THRESHOLD = 3

failure_counts = {
    "api": 0,
    "orders": 0,
    "search": 0
}

def check_endpoint(url):
    start_time = time.monotonic()

    result = subprocess.run(
        [
            "curl",
            "-q",
            "-s",
            "-o", "/dev/null",
            "-w", "%{http_code}",
            "--max-time", str(TIMEOUT),
            url
        ],
        capture_output=True,
        text=True
    )

    elapsed_ms = (time.monotonic() - start_time) * 1000

    if result.returncode != 0:
        errors = {
            6: "DNS_ERROR",
            7: "CONNECTION_ERROR",
            28: "TIMEOUT",
            35: "TLS_ERROR",
            60: "CERTIFICATE_ERROR"
        }

        error = errors.get(result.returncode, "REQUEST_ERROR")
        return False, error, elapsed_ms

    status_code = int(result.stdout.strip())
    success = 200 <= status_code < 300

    return success, status_code, elapsed_ms

def monitor():
    while True:
        cycle_start = time.monotonic()

        for name, url in ENDPOINTS.items():
            success, status, elapsed_ms = check_endpoint(url)
            timestamp = datetime.now(timezone.utc).isoformat()

            if success:
                if failure_counts[name] >= ALERT_THRESHOLD:
                    event = "RECOVERY"
                else:
                    event = "HEALTHY"

                failure_counts[name] = 0

            else:
                failure_counts[name] += 1

                if failure_counts[name] == ALERT_THRESHOLD:
                    event = "ALERT"
                else:
                    event = "FAILURE"
            print(
                f"{timestamp} | {name} | {event} | "
                f"Status: {status} | "
                f"Latency: {elapsed_ms:.2f}ms | "
                f"Failures: {failure_counts[name]}",
                flush=True
            )
        cycle_duration = time.monotonic() - cycle_start
        sleep_time = max(0, INTERVAL - cycle_duration)
        time.sleep(sleep_time)


if __name__ == "__main__":
    monitor()

