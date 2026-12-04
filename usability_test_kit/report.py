"""Text, CSV, JSON and Markdown output."""
import csv
import io as _io
import json

from . import sus as susmod
from .tasks import best_worst


def f1(x):
    return "n/a" if x is None else "%.1f" % x


def pct(x):
    return "n/a" if x is None else "%.1f%%" % (100 * x)


def sus_study_line(st, benchmark):
    if st["n"] == 0:
        return "SUS  n 0  mean n/a  sd n/a  95% CI n/a  benchmark %s" % f1(benchmark)
    ci = "n/a" if st["low"] is None else "%s..%s" % (f1(st["low"]), f1(st["high"]))
    return "SUS  n %d  mean %s  sd %s  95%% CI %s  benchmark %s (%s)" % (
        st["n"], f1(st["mean"]), f1(st["sd"]), ci, f1(benchmark),
        susmod.benchmark_verdict(st["mean"], benchmark))


def task_line(t):
    ci = "n/a" if t["geo_low"] is None else "%s..%s" % (f1(t["geo_low"]), f1(t["geo_high"]))
    geo = "n/a" if t["geo"] is None else "%s s" % f1(t["geo"])
    return ("%s  success %d/%d %s  95%% CI %s..%s  time geo %s  95%% CI %s  median %s  n_time %d"
            % (t["task"], t["x"], t["n"], pct(t["rate"]), pct(t["rate_low"]),
               pct(t["rate_high"]), geo, ci, f1(t["median"]), t["n_time"]))


def _csv(header, rows):
    buf = _io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    return buf.getvalue()


def _cell(x):
    return "" if x is None else repr(x) if isinstance(x, float) else x


def sus_output(scored, st, benchmark, fmt):
    if fmt == "json":
        d = {"participants": [{"participant": w, "sus": susmod.score(a)} for w, a in scored],
             "study": dict(st, benchmark=benchmark,
                           verdict=susmod.benchmark_verdict(st["mean"], benchmark)
                           if st["n"] else None)}
        return json.dumps(d, indent=2) + "\n"
    if fmt == "csv":
        rows = [["participant", w, "", susmod.score(a), "", "", "", "", ""] for w, a in scored]
        rows.append(["study", "", st["n"]] + [_cell(st[k]) for k in ("mean", "sd", "low", "high")]
                    + [benchmark, susmod.benchmark_verdict(st["mean"], benchmark) if st["n"] else ""])
        return _csv(["type", "id", "n", "mean", "sd", "ci_low", "ci_high", "benchmark", "verdict"],
                    [[_cell(c) for c in r] for r in rows])
    lines = ["%s  SUS %s" % (w, f1(susmod.score(a))) for w, a in scored]
    lines.append(sus_study_line(st, benchmark))
    return "\n".join(lines) + "\n"


def tasks_output(rows, fmt):
    if fmt == "json":
        return json.dumps(rows, indent=2) + "\n"
    if fmt == "csv":
        keys = ["task", "x", "n", "rate", "rate_low", "rate_high", "geo", "geo_low",
                "geo_high", "median", "n_time"]
        return _csv(keys, [[_cell(r[k]) for k in keys] for r in rows])
    return "".join(task_line(r) + "\n" for r in rows)


def findings_text(findings):
    return "".join("%s %s: %s\n" % (f.id, f.severity, f.message) for f in findings)


def markdown(title, scored, st, benchmark, trows, findings):
    L = ["# " + title, "", "## Summary", ""]
    if st["n"]:
        ci = "n/a" if st["low"] is None else "%s..%s" % (f1(st["low"]), f1(st["high"]))
        L.append("- SUS mean %s (95%% CI %s), n %d. Benchmark %s: %s."
                 % (f1(st["mean"]), ci, st["n"], f1(benchmark),
                    susmod.benchmark_verdict(st["mean"], benchmark)))
        if susmod.ci_includes(st, benchmark):
            L.append("- The 95% CI includes the benchmark, so the data do not separate the mean from it.")
    else:
        L.append("- No scored SUS sheets.")
    best, worst = best_worst(trows)
    if best:
        L.append("- Best task by success: %s (%d/%d, %s)." % (best["task"], best["x"], best["n"], pct(best["rate"])))
        L.append("- Worst task by success: %s (%d/%d, %s)." % (worst["task"], worst["x"], worst["n"], pct(worst["rate"])))
    L += ["", "## SUS", "", "| Participant | SUS |", "|---|---|"]
    L += ["| %s | %s |" % (w, f1(susmod.score(a))) for w, a in scored]
    L.append("")
    if st["n"]:
        ci = "n/a" if st["low"] is None else "%s..%s" % (f1(st["low"]), f1(st["high"]))
        L += ["Study (n %d):" % st["n"], "", "```",
              "mean %s  sd %s  95%% CI %s" % (f1(st["mean"]), f1(st["sd"]), ci), "```"]
    L += ["", "## Tasks", "", "```"] + [task_line(t) for t in trows] + ["```", "", "## Data checks", ""]
    L += ["- %s %s: %s" % (f.id, f.severity, f.message) for f in findings] or ["- No findings."]
    L += ["", "## Method", "",
          "- SUS (Brooke 1996): odd items = response - 1; even items = 5 - response; score = 2.5 x sum, range 0 to 100. Sheets with a blank item are not scored.",
          "- Study SUS: mean, sample SD (n - 1), 95% CI = mean +/- t(0.975, n-1) x SD / sqrt(n). The t value comes from a table (df 1..30; 1.960 above 30).",
          "- Task success: point estimate x/n; 95% adjusted-Wald interval, p_adj = (x + z^2/2) / (n + z^2), z = 1.96, clipped to 0..1.",
          "- Task time: geometric mean = exp(mean of ln times); 95% CI = exp(m +/- t(0.975, k-1) x s / sqrt(k)) on the log times; median also shown.",
          "- Times use successful attempts only. Outliers are reported, not removed.",
          "- This report scores data. It does not make a usability engineering file compliant.", ""]
    return "\n".join(L)
