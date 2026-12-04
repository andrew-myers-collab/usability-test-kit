"""Read the SUS and task CSV files. Cells stay raw text; checks judge them."""
import csv

SUS_COLS = ["participant"] + ["q%d" % i for i in range(1, 11)]
TASK_COLS = ["participant", "task", "success", "time_s"]


class DataError(ValueError):
    """The file has a wrong structure (for example a missing column)."""


def _read(path, columns):
    # utf-8-sig drops a BOM from the first header cell
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        names = [(n or "").strip() for n in (reader.fieldnames or [])]
        missing = [c for c in columns if c not in names]
        if missing:
            raise DataError("%s: missing column(s): %s" % (path, ", ".join(missing)))
        reader.fieldnames = names
        rows = []
        for r in reader:
            clean = {}
            for k, v in r.items():
                v = (v or "").strip() if isinstance(v, str) or v is None else v
                clean[k] = v if v != "" else None
            clean["line"] = reader.line_num
            rows.append(clean)
    return rows


def read_sus(path):
    """Return a list of {line, participant, answers[10]}; blank answers are None."""
    out = []
    for r in _read(path, SUS_COLS):
        out.append({
            "line": r["line"],
            "participant": r["participant"] or "",
            "answers": [r["q%d" % i] for i in range(1, 11)],
        })
    return out


def read_tasks(path):
    """Return a list of {line, participant, task, success, time}; raw text or None."""
    out = []
    for r in _read(path, TASK_COLS):
        out.append({
            "line": r["line"],
            "participant": r["participant"] or "",
            "task": r["task"] or "",
            "success": r["success"],
            "time": r["time_s"],
        })
    return out
