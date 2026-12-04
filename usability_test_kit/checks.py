"""Data checks. A finding is (id, severity, message)."""
from collections import Counter, namedtuple

from . import sus as susmod
from .stats import geo_stats

Finding = namedtuple("Finding", "id severity message")


def _int(text):
    try:
        v = int(text)
    except (TypeError, ValueError):
        return None
    return v if 1 <= v <= 5 else None


def check_sus(rows):
    """Return (scored, findings). scored is a list of (participant, answers)."""
    findings, scored, seen = [], [], set()
    for r in rows:
        who, line = r["participant"], r["line"]
        if who in seen:
            findings.append(Finding("SUS003", "error",
                "line %d: duplicate participant %s (row left out)" % (line, who)))
            continue
        seen.add(who)
        bad = [i for i, a in enumerate(r["answers"], 1) if a is not None and _int(a) is None]
        blank = [i for i, a in enumerate(r["answers"], 1) if a is None]
        for i in bad:
            findings.append(Finding("SUS001", "error",
                "line %d: %s q%d = %r is not an integer 1..5 (sheet left out)"
                % (line, who, i, r["answers"][i - 1])))
        if blank:
            findings.append(Finding("SUS002", "error",
                "line %d: %s has blank item(s) %s (sheet not scored)"
                % (line, who, ", ".join("q%d" % i for i in blank))))
        if bad or blank:
            continue
        answers = [int(a) for a in r["answers"]]
        if len(set(answers)) == 1:
            findings.append(Finding("SUS010", "warning",
                "line %d: %s gave the same answer %d to all 10 items (items alternate tone)"
                % (line, who, answers[0])))
        scored.append((who, answers))
    if len(scored) < 5:
        findings.append(Finding("SUS011", "warning",
            "only %d scored sheet(s); fewer than 5" % len(scored)))
    return scored, findings


def check_tasks(rows):
    """Return (valid_rows, findings). Valid rows: {participant, task, success, time}."""
    findings, valid, seen = [], [], set()
    for r in rows:
        who, task, line = r["participant"], r["task"], r["line"]
        ok = True
        if r["success"] not in ("0", "1"):
            findings.append(Finding("TSK001", "error",
                "line %d: %s %s success %r is not 0 or 1 (row left out)"
                % (line, who, task, r["success"])))
            ok = False
        t = None
        if r["time"] is not None:
            try:
                t = float(r["time"])
                if not t > 0 or t != t or t == float("inf"):
                    raise ValueError
            except ValueError:
                findings.append(Finding("TSK002", "error",
                    "line %d: %s %s time_s %r is not a number > 0 (row left out)"
                    % (line, who, task, r["time"])))
                ok = False
        key = (who, task)
        if key in seen:
            findings.append(Finding("TSK003", "error",
                "line %d: %s %s appears more than once (row left out)" % (line, who, task)))
            ok = False
        seen.add(key)
        if ok:
            valid.append({"participant": who, "task": task,
                          "success": int(r["success"]), "time": t})
    return valid, findings


def check_cross(sus_rows, task_rows):
    """TSK010: participants present in only one file."""
    a = {r["participant"] for r in sus_rows}
    b = {r["participant"] for r in task_rows}
    out = []
    for who in sorted(b - a):
        out.append(Finding("TSK010", "warning", "%s is in the tasks file but not in the SUS file" % who))
    for who in sorted(a - b):
        out.append(Finding("TSK010", "warning", "%s is in the SUS file but not in the tasks file" % who))
    return out


def check_outliers(valid):
    """TSK011: report times above 3 x the task geometric mean. Nothing is removed."""
    out = []
    by_task = {}
    for r in valid:
        if r["time"] is not None:
            by_task.setdefault(r["task"], []).append(r)
    for task, rs in by_task.items():
        geo = geo_stats([r["time"] for r in rs])["geo"]
        for r in rs:
            if r["time"] > 3 * geo:
                out.append(Finding("TSK011", "info",
                    "%s %s time %.1f s is more than 3 x the task geometric mean %.1f s (kept)"
                    % (r["participant"], task, r["time"], geo)))
    return out


def has_errors(findings):
    return any(f.severity == "error" for f in findings)


def summary_counts(findings):
    return Counter(f.severity for f in findings)
