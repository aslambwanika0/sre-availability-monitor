# Azure test results

## First observed cycle

On December 18, 2026 at 08:16:45 UTC, monitor.py logged one complete cycle on the Azure VM.

| Endpoint | Event | HTTP | Elapsed (ms) | Consecutive failures |
| --- | --- | --- | --- | --- |
| api | HEALTHY | 200 | 6.84 | 0 |
| orders | HEALTHY | 200 | 5.94 | 0 |
| search | HEALTHY | 200 | 5.95 | 0 |

An indentation error at line 80 blocked compilation. After a backup and indentation corrections to the logging and timing blocks, the syntax check passed and the monitor ran.

## Orders outage observed on December 18, 2026

Terminal 2 showed checks about 30 seconds apart. Both api and search returned HTTP 200 throughout the eight cycles below.

| UTC | Orders HTTP status | Consecutive failures | Event |
| --- | --- | --- | --- |
| 08:19:15 | 503 | 2 | FAILURE |
| 08:19:45 | 503 | 3 | ALERT |
| 08:20:15 | 503 | 4 | FAILURE |
| 08:20:45 | 503 | 5 | FAILURE |
| 08:21:15 | 503 | 6 | FAILURE |
| 08:21:45 | 503 | 7 | FAILURE |
| 08:22:15 | 200 | 0 | RECOVERY |
| 08:22:45 | 200 | 0 | HEALTHY |

Only the third failure triggered an alert. Failures four through seven produced no duplicate alerts. After the operator removed the failure flag, the monitor detected recovery on the first successful orders check and reset the counter to zero. The next check logged HEALTHY without repeating RECOVERY.

## Second orders outage

After the first recovery, orders triggered a fresh ALERT at 08:25:15 UTC on its third consecutive HTTP 503. Checks four through ten logged FAILURE without another alert. At 08:28:45 UTC, orders still returned 503 while api and search returned 200. At 08:29:45 UTC the orders failure count reached 12. The monitor logged one RECOVERY at 08:30:15 UTC with HTTP 200 and reset the count to zero. The next two checks at 08:30:45 and 08:31:15 UTC both logged HEALTHY.

## Intermittent failure test | December 18, 2026

In two-second mode, Terminal 3 created the orders failure flag for four seconds, removed it for two, then repeated the four-second outage. Terminal 2 recorded the following sequence.

| UTC | Orders HTTP | Consecutive failures | Event |
| --- | --- | --- | --- |
| 08:42:08 | 503 | 1 | FAILURE |
| 08:42:10 | 503 | 2 | FAILURE |
| 08:42:12 | 200 | 0 | HEALTHY |
| 08:42:14 | 503 | 1 | FAILURE |
| 08:42:16 | 503 | 2 | FAILURE |
| 08:42:18 | 200 | 0 | HEALTHY |

The success at 08:42:12 reset the counter. Neither outage reached three consecutive failures, so no ALERT or RECOVERY appeared. Both api and search returned 200 throughout.

## Monitor crash test | December 18, 2026

With the HTTP server running separately, I recorded the monitor PID and restart count, simulated a crash in the demo VM and checked the service again.

```bash
systemctl show sre-monitor -p MainPID -p NRestarts
sudo systemctl kill --signal=SIGKILL --kill-whom=main sre-monitor
sleep 7
systemctl show sre-monitor -p MainPID -p NRestarts
sudo systemctl status sre-monitor --no-pager
```

At 08:47:21 UTC, systemd recorded the termination of PID 4039 by signal 9. At 08:47:26 UTC, it started PID 4085 automatically. The restart counter increased from 0 to 1. All three routes returned HTTP 200 at 08:47:26 and 08:47:56 UTC. The five-second restart interval comes from the journal timestamps. The seven-second sleep simply gave the new process time to start.

This test covers a monitor process crash. The endpoint server stayed running. VM reboot recovery remains untested.

## Moving the HTTP server to systemd

At 08:51:26 UTC on December 18, all three probes reported CONNECTION_ERROR during the handoff from the foreground server. The monitor kept running. At 08:51:54 systemd started sre-endpoints (PID 4250). At 08:51:56 all three probes returned HTTP 200 with zero failures. One failed cycle was below the alert threshold, so HEALTHY was correct. Both units were enabled and active. Reboot behavior was not tested.

