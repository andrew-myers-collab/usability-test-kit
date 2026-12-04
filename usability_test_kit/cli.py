"""Command line: score, tasks, report, check."""
import argparse
import sys

from . import checks, report, sus as susmod, tasks as tasksmod
from .io import DataError, read_sus, read_tasks


def _emit(text, out):
    if out:
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    else:
        sys.stdout.write(text)


def _load_sus(path):
    rows = read_sus(path)
    scored, findings = checks.check_sus(rows)
    return rows, scored, findings


def _load_tasks(path, times="success"):
    rows = read_tasks(path)
    valid, findings = checks.check_tasks(rows)
    findings += checks.check_outliers(valid)
    return rows, valid, findings


def _parser():
    p = argparse.ArgumentParser(prog="usability_test_kit",
                                description="Score SUS sheets and task logs.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("score", help="score SUS sheets")
    s.add_argument("--sus", required=True)
    s.add_argument("--benchmark", type=float, default=68.0)
    s.add_argument("--format", choices=["text", "csv", "json"], default="text")
    s.add_argument("--out")
    t = sub.add_parser("tasks", help="summarize task success and time")
    t.add_argument("--tasks", required=True)
    t.add_argument("--times", choices=["success", "all"], default="success")
    t.add_argument("--format", choices=["text", "csv", "json"], default="text")
    t.add_argument("--out")
    r = sub.add_parser("report", help="write a Markdown report")
    r.add_argument("--sus", required=True)
    r.add_argument("--tasks", required=True)
    r.add_argument("--title", default="Usability test report")
    r.add_argument("--benchmark", type=float, default=68.0)
    r.add_argument("--out")
    c = sub.add_parser("check", help="list data findings")
    c.add_argument("--sus", required=True)
    c.add_argument("--tasks")
    return p


def _run(a):
    if a.cmd == "score":
        _, scored, findings = _load_sus(a.sus)
        st = susmod.study([susmod.score(x) for _, x in scored])
        _emit(report.sus_output(scored, st, a.benchmark, a.format), a.out)
    elif a.cmd == "tasks":
        _, valid, findings = _load_tasks(a.tasks)
        _emit(report.tasks_output(tasksmod.summarize(valid, a.times), a.format), a.out)
    elif a.cmd == "report":
        srows, scored, f1 = _load_sus(a.sus)
        trows, valid, f2 = _load_tasks(a.tasks)
        findings = f1 + f2 + checks.check_cross(srows, trows)
        st = susmod.study([susmod.score(x) for _, x in scored])
        text = report.markdown(a.title, scored, st, a.benchmark,
                               tasksmod.summarize(valid), findings)
        _emit(text, a.out)
    else:
        srows, _, findings = _load_sus(a.sus)
        if a.tasks:
            trows, _, f2 = _load_tasks(a.tasks)
            findings = findings + f2 + checks.check_cross(srows, trows)
        sys.stdout.write(report.findings_text(findings))
        return 1 if checks.has_errors(findings) else 0
    if a.cmd != "report":
        sys.stderr.write(report.findings_text(findings))
    return 1 if checks.has_errors(findings) else 0


def main(argv=None):
    try:
        args = _parser().parse_args(argv)
    except SystemExit as e:
        return 2 if e.code else 0
    try:
        return _run(args)
    except (OSError, DataError) as e:
        sys.stderr.write("error: %s\n" % e)
        return 2
