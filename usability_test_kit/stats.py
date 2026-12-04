"""Small-sample statistics. No scipy: t values come from a table."""
import math
import statistics

# t(0.975, df) for df 1..30
T975 = [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
        2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
        2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042]
Z = 1.96


def t_crit(df):
    if df < 1:
        raise ValueError("df must be 1 or more")
    return T975[df - 1] if df <= 30 else 1.960


def mean_sd_ci(values):
    """Return (mean, sd, low, high). sd and CI are None when n < 2."""
    n = len(values)
    m = statistics.fmean(values)
    if n < 2:
        return m, None, None, None
    sd = statistics.stdev(values)
    half = t_crit(n - 1) * sd / math.sqrt(n)
    return m, sd, m - half, m + half


def adjusted_wald(x, n):
    """Return the 95% adjusted-Wald interval (low, high), clipped to 0..1."""
    if n < 1:
        return None, None
    p = (x + Z * Z / 2) / (n + Z * Z)
    half = Z * math.sqrt(p * (1 - p) / (n + Z * Z))
    return max(0.0, p - half), min(1.0, p + half)


def geo_stats(times):
    """Return geometric mean, log-t 95% CI and median of positive times."""
    k = len(times)
    if k == 0:
        return {"k": 0, "geo": None, "low": None, "high": None, "median": None}
    logs = [math.log(t) for t in times]
    m = statistics.fmean(logs)
    res = {"k": k, "geo": math.exp(m), "low": None, "high": None,
           "median": statistics.median(times)}
    if k >= 2:
        half = t_crit(k - 1) * statistics.stdev(logs) / math.sqrt(k)
        res["low"], res["high"] = math.exp(m - half), math.exp(m + half)
    return res
