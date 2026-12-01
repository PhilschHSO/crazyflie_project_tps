# Evaluation plan: control interfaces for the Crazyflie 2.1 Brushless

Status: **draft**. Items marked *(to verify)* are assumptions that still need
to be checked against the docs or tested.

## 1. Goal

Compare the different ways of writing software for and controlling the
Crazyflie 2.1 Brushless, using **only metrics that are easy and reliable to
measure** with the available hardware.

The result should answer: *which interface fits which use case, and what are
its limits?*

### Available hardware

- 1 × Crazyflie 2.1 Brushless with Lighthouse deck
- 1 × Crazyradio 2.0
- Lighthouse base stations
- No high-speed camera or other external timing reference

### Design rule for metrics

Every metric is measured **on a single clock** (either the PC or the drone),
so no clock synchronization between PC and drone is needed.

## 2. Options under test

| ID | Interface | Runs on | Language | Notes |
|----|-----------|---------|----------|-------|
| A | **cfclient** (GUI) | PC | – | Built on cflib. Practical aspects only. |
| B | **cflib** | PC | Python | Reference for all PC-side measurements. |
| C | **cfzmq** (ZMQ server) | PC | any (ZMQ) | Adds a ZMQ hop on top of cflib. |
| D | **ROS 2 / Crazyswarm2**, cflib backend | PC | Python/C++ | ROS 2 Jazzy on Ubuntu 24.04. |
| E | **ROS 2 / Crazyswarm2**, C++ backend | PC | C++ | Uses the C++ link library instead of cflib *(to verify)*. |
| F | **Onboard app** (firmware, out-of-tree) | drone | C | No radio in the loop. |

All PC options use **CRTP over the Crazyradio 2.0**, at 2 Mbit/s on a fixed
channel. USB is measured once for M1 as a comparison.

## 3. Metrics

| ID | Metric | How it is measured | Clock | Applies to |
|----|--------|--------------------|-------|------------|
| **M1** | **Link round-trip time** | Echo ping on the CRTP link-control port (`LINKCTRL`, echo channel), timestamped on the PC. cflib already implements this in `link_statistics.Latency`; we send our own pings to get raw per-sample values. | PC | B (radio and USB) |
| **M2** | **Interface round-trip time** | Write a parameter through the interface and timestamp until the confirmation comes back through the same interface. This shows the overhead each layer adds on top of M1. | PC | B, C, D, E *(per-interface API to verify)* |
| **M3** | **Log delivery** | Request a log block at a fixed rate (e.g. 10, 50, 100, 500 Hz). Count received vs. expected packets, and compute inter-arrival jitter from the **drone timestamp** in each log packet. | drone | B, C, D, E |
| **M4** | **Link statistics** | Built-in cflib callbacks: link quality, uplink RSSI, uplink/downlink rate, congestion. Recorded during all other tests. | – | B (D if exposed) |
| **M5** | **Host resource usage** | CPU % and RAM of the interface process(es) during M3 at 100 Hz (`psutil`). | PC | B, C, D, E |
| **M6** | **Hover accuracy** | Take off to 0.5 m, hover 30 s, log `stateEstimate.x/y/z` at 100 Hz. Report std and max deviation from the setpoint. | drone | B, D, E, F |
| **M7** | **Trajectory tracking** | Fly a 1 m square at 0.5 m height. Report RMS error between setpoint and estimated position. | drone | B, D, E, F |
| **M8** | **Onboard loop timing** | In the app, measure loop period and jitter with the microsecond timer and log them. | drone | F |
| **M9** | **Practical aspects** | Installation steps, lines of code for the reference task (section 5), feature checklist (logging, params, high-level commander, trajectories, arming), documentation quality. | – | A–F |

### Statistics

- Timing metrics (M1–M3, M8): at least **1000 samples** per configuration.
  Report median, mean, std, p95, p99 and max.
- Flight metrics (M6, M7): **5 runs** per interface. Report mean ± std across runs.

### Known limitations

- M6/M7 use the Lighthouse estimate as ground truth. It is not an independent
  reference, so the results show how well the drone follows **its own estimate**.
- M1 RTT includes radio retries. Collect M4 during M1 so that bad radio
  conditions can be spotted.
- No measurement of latency from command to motor reaction (needs clock sync
  or an external reference, which we don't have).

## 4. Test conditions

Record for every run (in `meta.yaml`, see section 7):

- Firmware version, cflib / cfclient / Crazyswarm2 versions
- Crazyradio firmware, radio channel, data rate
- PC hardware, OS, other load on the PC
- Battery voltage at the start (only start above a fixed threshold, e.g. 3.9 V *(to define)*)
- Distance drone ↔ radio
- Lighthouse geometry file used

Keep the room, radio channel and drone position the same for all timing tests.

## 5. Reference task (for M9)

The same small program is written once for each interface:

1. Connect
2. Arm
3. Start logging position at 100 Hz
4. Take off to 0.5 m
5. Fly a 1 m square
6. Land, disarm, save the log as CSV

## 6. Procedure

| Phase | Content | Result |
|-------|---------|--------|
| 0 | Setup: firmware, Lighthouse geometry, toolchains | Working setup, documented |
| 1 | **cflib (B):** M1–M7, M9 | Reference values and reusable benchmark scripts |
| 2 | **cfzmq (C)** and **cfclient (A)** | Comparison to B |
| 3 | **ROS 2 / Crazyswarm2 (D, E)** | Comparison to B |
| 4 | **Onboard app (F):** M6–M9 | Comparison without the radio link |
| 5 | Analysis and write-up | Comparison table, plots, recommendation |

## 7. Repository layout (proposal)

```
docs/                   documentation, this plan, results write-up
benchmarks/
  common/               shared helpers (timing, stats, CSV output)
  cflib/                tests for B
  cfzmq/                tests for C
  ros2/                 tests for D, E
firmware_apps/          onboard apps for F
config/                 Lighthouse geometry, trajectories, test parameters
results/
  <date>_<interface>_<test>/
    data.csv            raw data
    meta.yaml           versions and conditions (see section 4)
analysis/               scripts for plots and statistics
```

## 8. Open questions

- How does each interface (cfzmq, Crazyswarm2) confirm a parameter write, and is that suitable for M2?
- Does Crazyswarm2 support arming the Brushless out of the box?
- Which ROS 2 distribution and Crazyswarm2 version to pin?
- Battery voltage threshold for starting a test.
