import os
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES = os.path.join(ROOT, "samples")
SUS_HEAD = "participant,q1,q2,q3,q4,q5,q6,q7,q8,q9,q10\n"
TASK_HEAD = "participant,task,success,time_s\n"


def write_tmp(text, encoding="utf-8"):
    """Write text to a temp file and return its path."""
    fd, path = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(fd, "w", encoding=encoding, newline="") as f:
        f.write(text)
    return path
