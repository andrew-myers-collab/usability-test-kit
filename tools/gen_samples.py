"""Write the synthetic sample files. Standard library only, no random data."""
import csv
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "samples")
IDS = ["DEMO-P%02d" % i for i in range(1, 9)]
SUS = [
    "4,2,4,2,4,2,4,2,4,2", "5,1,5,1,5,1,5,1,5,1", "3,3,3,3,3,3,3,3,3,3",
    "4,1,4,2,5,2,4,1,4,2", "4,2,3,2,4,3,4,2,3,2", "5,2,4,1,4,1,5,2,4,1",
    "3,3,3,2,3,3,4,2,3,3", "4,2,4,1,4,2,5,2,4,2",
]
# per task: (success, time) for P01..P08
TASKS = {
    "T1": [(1, 60), (1, 75), (1, 80), (1, 90), (1, 100), (1, 120), (1, 150), (0, 240)],
    "T2": [(1, 40), (1, 45), (1, 50), (1, 55), (1, 60), (1, 65), (0, 120), (1, 70)],
    "T3": [(1, 90), (0, 200), (1, 110), (1, 100), (0, 210), (1, 95), (1, 120), (1, 105)],
    "T4": [(0, 300), (1, 180), (0, 280), (1, 200), (0, 310), (1, 220), (0, 290), (0, 305)],
}


def write(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def sus_rows():
    return [[p] + s.split(",") for p, s in zip(IDS, SUS)]


def task_rows():
    return [[p, t, s, tm] for t, vals in TASKS.items() for p, (s, tm) in zip(IDS, vals)]


def main():
    sh = ["participant"] + ["q%d" % i for i in range(1, 11)]
    th = ["participant", "task", "success", "time_s"]
    write(os.path.join(ROOT, "sus.csv"), sh, sus_rows())
    write(os.path.join(ROOT, "tasks.csv"), th, task_rows())
    # planted defects
    srows = sus_rows()
    srows[3][1] = "6"                      # SUS001
    srows[4][4] = ""                       # SUS002 (blank q4)
    srows.append(list(srows[1]))           # SUS003 (duplicate DEMO-P02)
    write(os.path.join(ROOT, "defects", "sus.csv"), sh, srows)
    trows = [r for r in task_rows() if r[1] in ("T1", "T2")]
    trows[3][2] = "Y"                      # TSK001
    trows[4][3] = "-5"                     # TSK002
    trows[6][3] = "2000"                   # TSK011
    trows.append(["DEMO-P01", "T2", "1", "42"])   # TSK003
    trows.append(["DEMO-P99", "T1", "1", "80"])   # TSK010
    write(os.path.join(ROOT, "defects", "tasks.csv"), th, trows)


if __name__ == "__main__":
    main()
