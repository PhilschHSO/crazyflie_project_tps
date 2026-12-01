"""Result folders, CSV and YAML output (layout: docs/evaluation-plan.md, section 7)."""
import csv
import datetime as dt
import platform
from importlib import metadata
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = REPO_ROOT / "results"


def make_run_dir(metric, interface, tag=None):
    """Create results/<metric>/<date>_<interface>[_<tag>], never overwriting a run.

    metric: e.g. "m1-ping", "m3-log" (one folder per metric)
    """
    name = f"{dt.date.today().isoformat()}_{interface}"
    if tag:
        name += f"_{tag}"
    base = RESULTS_DIR / metric
    path = base / name
    i = 2
    while path.exists():
        path = base / f"{name}_{i}"
        i += 1
    path.mkdir(parents=True)
    return path


def _pkg_version(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def _os_name():
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip('"')
    except OSError:
        pass
    return platform.platform()


def software_meta():
    return {
        "os": _os_name(),
        "python": platform.python_version(),
        "cflib": _pkg_version("cflib"),
        "cfclient": _pkg_version("cfclient"),
        "host": platform.node(),
    }


def write_yaml(path, data):
    with open(path, "w") as f:
        yaml.safe_dump(data, f, sort_keys=False, allow_unicode=True)


def write_csv(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
