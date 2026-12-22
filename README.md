# Azure availability monitor

The monitor checks three local HTTP endpoints on one Ubuntu VM. It logs each endpoint’s status, elapsed time and consecutive failures in UTC.

## Architecture

```mermaid
flowchart TD
    subgraph VM["Azure Ubuntu VM"]
    S[systemd] --> M["sre-monitor.service • monitor.py"]
    S --> E["sre-endpoints.service • endpoints.py"]
    M -->|curl GET| L["127.0.0.1:8000"]
    L --> E
    E -->|HTTP status| M
    F["/tmp/orders_down"] -->|Simulate 503 on /orders| E
    M -->|Check and alert logs| J[journald]
    end
```

One HTTP server handles /api, /orders and /search on loopback. A route can fail independently, but losing the server affects all three. The monitor uses sequential GETs with redirects disabled and TLS verification left enabled. It treats only 2xx as success. Each cycle subtracts elapsed time from the interval using a monotonic clock. An overrun starts the next cycle immediately after the previous cycle completes.

## What the tests showed

During a simulated orders outage, the monitor logged one alert across 12 consecutive HTTP 503 responses. The first successful check logged recovery. The other routes stayed healthy. In a separate crash test, systemd restarted the monitor in five seconds.

[View test results](docs/results.md) · [Open the architecture diagram](docs/architecture.png)

## Project presentation

Eight slides covering the architecture, monitoring logic, verified healthy baseline, demonstration, engineering trade-offs and OCI production roadmap.

> Slide 6 illustrates a full HTTP server outage. The route-specific `/orders` outage described below is the primary demo and keeps the API and search routes healthy.

<details>
<summary>View all eight presentation slides</summary>

### 1. HTTP availability monitoring and incident detection

![HTTP availability monitoring and incident detection](docs/presentation/slide-1.png)

### 2. Architecture: two independent services

![Architecture: two independent services](docs/presentation/slide-2.png)

### 3. Technology choices

![Technology choices](docs/presentation/slide-3.png)

### 4. Monitoring logic

![Monitoring logic](docs/presentation/slide-4.png)

### 5. Verified healthy baseline

![Verified healthy baseline](docs/presentation/slide-5.png)

### 6. Three-terminal live demo

![Three-terminal live demo](docs/presentation/slide-6.png)

### 7. Technical defense

![Technical defense](docs/presentation/slide-7.png)

### 8. Production roadmap for OCI

![Production roadmap for OCI](docs/presentation/slide-8.png)

</details>

## Install on Ubuntu

I used Ubuntu 24.04 ARM64 on Azure with Python 3.12, curl and systemd. Place this repository at `/home/azureuser/sre-availability-monitor`. For another account, adjust User, WorkingDirectory and ExecStart in both service files first. Keep port 8000 on loopback.

```bash
cd ~/sre-availability-monitor
sudo install -m 644 systemd/sre-endpoints.service systemd/sre-monitor.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sre-endpoints sre-monitor
systemctl is-active sre-endpoints sre-monitor
sudo journalctl -u sre-monitor -n 12 --no-pager -o cat
```

## Live demo with three terminals

I used three SSH tabs on the same Azure VM. During initial testing I ran `python3 endpoints.py` in Terminal 1. Now systemd runs the server, so I follow its logs instead.

**Terminal 1** — Watch HTTP requests.

```bash
sudo journalctl -fu sre-endpoints -o cat
```

**Terminal 2** — Pause the managed monitor and run a faster foreground check. The defaults are a 30-second interval and a five-second timeout.

```bash
cd ~/sre-availability-monitor
sudo systemctl stop sre-monitor
INTERVAL=2 TIMEOUT=0.5 python3 monitor.py
```

**Terminal 3** — Once all routes show HEALTHY, simulate an outage.

```bash
touch /tmp/orders_down
```

Watch Terminal 2 for FAILURE, FAILURE, ALERT, then FAILURE on orders. The fourth failure confirms that the same incident produces no duplicate alert. Leave api and search running throughout.

After the fourth failure, restore orders in Terminal 3.

```bash
rm /tmp/orders_down
```

Expect one RECOVERY with zero failures, then HEALTHY. Press Control+C in Terminal 2 and restore the managed monitor there.

```bash
sudo systemctl start sre-monitor
systemctl is-active sre-monitor sre-endpoints
```

Press Control+C in Terminal 1 to stop following logs.

## Limitations and cleanup

Restarting the monitor resets in-memory counters. Alerts are journal entries. A separate external check is needed to detect VM loss or a hung monitor. Independent startup can briefly produce connection errors. A dedicated timeout test and VM reboot were not demonstrated.

After the interview, save the source, unit files and sanitized logs before retiring the lab. These commands remove the two lab services but leave project files intact.

```bash
rm -f /tmp/orders_down
sudo systemctl disable --now sre-monitor sre-endpoints
sudo rm /etc/systemd/system/sre-monitor.service /etc/systemd/system/sre-endpoints.service
sudo systemctl daemon-reload
```

Deallocate the VM between sessions. For permanent cleanup, review the resource group and delete only dedicated lab resources, including the disk and public IP.

## AI assistance

AI tools assisted with implementation, troubleshooting, and documentation.
