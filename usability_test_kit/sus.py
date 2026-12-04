"""SUS scoring (Brooke 1996)."""
from .stats import mean_sd_ci


def contribution(item, response):
    """item is 1..10. Odd items: response - 1. Even items: 5 - response."""
    return response - 1 if item % 2 == 1 else 5 - response


def score(answers):
    """Return the 0..100 SUS score for 10 integer answers."""
    return 2.5 * sum(contribution(i, a) for i, a in enumerate(answers, 1))


def study(scores):
    """Return n, mean, sd, ci_low, ci_high for a list of scores."""
    n = len(scores)
    if n == 0:
        return {"n": 0, "mean": None, "sd": None, "low": None, "high": None}
    m, sd, lo, hi = mean_sd_ci(scores)
    return {"n": n, "mean": m, "sd": sd, "low": lo, "high": hi}


def benchmark_verdict(mean, benchmark):
    """Compare the mean with the benchmark."""
    if mean > benchmark:
        return "mean above"
    if mean < benchmark:
        return "mean below"
    return "CI includes benchmark"


def ci_includes(st, benchmark):
    return st["low"] is not None and st["low"] <= benchmark <= st["high"]
