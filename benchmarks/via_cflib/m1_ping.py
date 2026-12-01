"""M1: link round-trip time via CRTP echo pings (cflib).

Sends echo packets on the link-control port one at a time (send, wait for the
reply, next) and measures the round trip on the PC clock. Link statistics (M4)
are recorded in parallel. See docs/evaluation-plan.md.

Run from the repo root (cfclient must be closed):
    python -m benchmarks.via_cflib.m1_ping --tag radio-0m --distance-m 0
    python -m benchmarks.via_cflib.m1_ping --uri usb://0 --tag usb

Output: results/m1-ping/<date>_cflib[_<tag>]/
    ping.csv        one row per ping (rtt_ms empty = lost)
    link_stats.csv  M4 values reported by cflib during the run
    summary.yaml    statistics
    meta.yaml       versions and conditions
"""
import argparse
import datetime as dt
import logging
import struct
import threading
import time

import cflib.crtp
from cflib.crazyflie import Crazyflie
from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
from cflib.crtp.crtpstack import CRTPPacket, CRTPPort

from benchmarks.common import cf_info, results, stats

ECHO_CHANNEL = 0
# cflib's own latency ping uses header 0x00 with '<Bd' (9 bytes). We use the same
# packet size with a different header so both callbacks can tell them apart.
OUR_HEADER = 0xB1
PACKET_FMT = "<BII"  # header, sequence number, reserved
WARMUP = 20

LINK_STAT_SIGNALS = [
    "link_quality", "uplink_rssi", "uplink_rate", "downlink_rate",
    "uplink_congestion", "downlink_congestion",
]


class Pinger:
    def __init__(self, cf):
        self._cf = cf
        self._event = threading.Event()
        self._expected_seq = None
        self._recv_ns = None
        cf.add_header_callback(self._on_echo, CRTPPort.LINKCTRL, ECHO_CHANNEL)

    def _on_echo(self, pk):
        t = time.perf_counter_ns()
        if len(pk.data) != struct.calcsize(PACKET_FMT):
            return
        header, seq, _ = struct.unpack(PACKET_FMT, pk.data)
        if header == OUR_HEADER and seq == self._expected_seq:
            self._recv_ns = t
            self._event.set()

    def ping(self, seq, timeout_s):
        """Return RTT in ms, or None if no reply within timeout."""
        pk = CRTPPacket()
        pk.set_header(CRTPPort.LINKCTRL, ECHO_CHANNEL)
        pk.data = struct.pack(PACKET_FMT, OUR_HEADER, seq, 0)
        self._event.clear()
        self._expected_seq = seq
        t_send = time.perf_counter_ns()
        self._cf.send_packet(pk)
        if not self._event.wait(timeout_s):
            self._expected_seq = None
            return t_send, None
        return t_send, (self._recv_ns - t_send) / 1e6


def record_link_stats(cf, t0_ns, rows):
    ls = cf.link_statistics
    for name in LINK_STAT_SIGNALS:
        caller = getattr(ls, f"{name}_updated")
        caller.add_callback(
            lambda v, n=name: rows.append(((time.perf_counter_ns() - t0_ns) / 1e9, n, v)))


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--uri", default="radio://0/80/2M/E7E7E7E7E7")
    ap.add_argument("--samples", type=int, default=1000)
    ap.add_argument("--interval-ms", type=float, default=10.0,
                    help="pause between pings (default 10)")
    ap.add_argument("--timeout-ms", type=float, default=500.0,
                    help="a ping without reply after this time counts as lost")
    ap.add_argument("--tag", help="suffix for the result folder, e.g. radio-2m")
    ap.add_argument("--distance-m", type=float, help="distance drone <-> radio")
    ap.add_argument("--note", action="append", default=[], help="free-text note (repeatable)")
    args = ap.parse_args()

    logging.basicConfig(level=logging.ERROR)
    cflib.crtp.init_drivers()

    print(f"Connecting to {args.uri} ...")
    with SyncCrazyflie(args.uri, cf=Crazyflie(rw_cache="./cache")) as scf:
        cf = scf.cf
        # Stop cflib's own background ping so it doesn't share the link with ours.
        cf.link_statistics.latency.stop()

        drone = cf_info.drone_meta(scf)
        vbat_start = cf_info.read_battery_voltage(scf)
        print(f"Firmware {drone['firmware_revision']}, battery {vbat_start:.2f} V")

        pinger = Pinger(cf)
        link_rows = []
        timeout_s = args.timeout_ms / 1000
        interval_s = args.interval_ms / 1000

        for i in range(WARMUP):
            pinger.ping(0xFFFF0000 + i, timeout_s)
            time.sleep(interval_s)

        t0 = time.perf_counter_ns()
        record_link_stats(cf, t0, link_rows)
        ping_rows = []
        started = dt.datetime.now().isoformat(timespec="seconds")
        for seq in range(args.samples):
            t_send, rtt = pinger.ping(seq, timeout_s)
            ping_rows.append((seq, f"{(t_send - t0) / 1e9:.6f}",
                              "" if rtt is None else f"{rtt:.4f}", int(rtt is None)))
            if (seq + 1) % 100 == 0:
                print(f"  {seq + 1}/{args.samples}")
            time.sleep(interval_s)
        duration_s = (time.perf_counter_ns() - t0) / 1e9

        vbat_end = cf_info.read_battery_voltage(scf)

    rtts = [float(r[2]) for r in ping_rows if r[2]]
    lost = sum(r[3] for r in ping_rows)
    summary = {
        "rtt_ms": stats.summarize(rtts),
        "sent": args.samples,
        "lost": lost,
        "loss_percent": round(100 * lost / args.samples, 3),
        "duration_s": round(duration_s, 2),
    }
    link_summary = {}
    for name in LINK_STAT_SIGNALS:
        vals = [v for _, n, v in link_rows if n == name]
        if vals:
            link_summary[name] = stats.summarize(vals)
    if link_summary:
        summary["link_stats"] = link_summary

    meta = {
        "date": dt.date.today().isoformat(),
        "started": started,
        "test": "M1 link round-trip time (CRTP echo ping)",
        "interface": "cflib",
        "uri": args.uri,
        "parameters": {
            "samples": args.samples,
            "warmup_pings": WARMUP,
            "interval_ms": args.interval_ms,
            "timeout_ms": args.timeout_ms,
            "mode": "sequential (one ping in flight at a time)",
        },
        "distance_drone_radio_m": args.distance_m,
        "drone": {"model": "Crazyflie 2.1 Brushless", **drone,
                  "battery_voltage_start_v": vbat_start,
                  "battery_voltage_end_v": vbat_end},
        "software": results.software_meta(),
        "notes": args.note,
    }

    out = results.make_run_dir("m1-ping", "cflib", args.tag)
    results.write_csv(out / "ping.csv", ["seq", "t_send_s", "rtt_ms", "lost"], ping_rows)
    results.write_csv(out / "link_stats.csv", ["t_s", "signal", "value"], link_rows)
    results.write_yaml(out / "summary.yaml", summary)
    results.write_yaml(out / "meta.yaml", meta)

    s = summary["rtt_ms"]
    print(f"\nRTT [ms]  median {s['median']:.2f}  mean {s['mean']:.2f}  std {s['std']:.2f}  "
          f"p95 {s['p95']:.2f}  p99 {s['p99']:.2f}  max {s['max']:.2f}")
    print(f"Lost: {lost}/{args.samples} ({summary['loss_percent']} %)")
    print(f"Saved to {out.relative_to(results.REPO_ROOT)}")


if __name__ == "__main__":
    main()
