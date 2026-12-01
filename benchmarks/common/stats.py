"""Summary statistics used by all benchmarks."""
import numpy as np


def summarize(values, digits=4):
    """Return the standard summary (see docs/evaluation-plan.md, Statistics)."""
    a = np.asarray(values, dtype=float)
    if a.size == 0:
        return {"n": 0}
    s = {
        "min": a.min(),
        "median": np.median(a),
        "mean": a.mean(),
        "std": a.std(ddof=1) if a.size > 1 else 0.0,
        "p95": np.percentile(a, 95),
        "p99": np.percentile(a, 99),
        "max": a.max(),
    }
    return {"n": int(a.size), **{k: round(float(v), digits) for k, v in s.items()}}
