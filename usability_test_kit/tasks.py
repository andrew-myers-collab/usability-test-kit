"""Task success and time summaries."""
from .stats import adjusted_wald, geo_stats


def summarize(valid, times="success"):
    """Return one dict per task, in order of first appearance."""
    order, by_task = [], {}
    for r in valid:
        if r["task"] not in by_task:
            order.append(r["task"])
            by_task[r["task"]] = []
        by_task[r["task"]].append(r)
    out = []
    for task in order:
        rs = by_task[task]
        x, n = sum(r["success"] for r in rs), len(rs)
        lo, hi = adjusted_wald(x, n)
        use = [r["time"] for r in rs
               if r["time"] is not None and (times == "all" or r["success"] == 1)]
        g = geo_stats(use)
        out.append({"task": task, "x": x, "n": n, "rate": x / n,
                    "rate_low": lo, "rate_high": hi,
                    "geo": g["geo"], "geo_low": g["low"], "geo_high": g["high"],
                    "median": g["median"], "n_time": g["k"]})
    return out


def best_worst(rows):
    """Return (best, worst) rows by success rate; ties keep the first one."""
    if not rows:
        return None, None
    best = max(rows, key=lambda r: r["rate"])
    worst = min(rows, key=lambda r: r["rate"])
    return best, worst
