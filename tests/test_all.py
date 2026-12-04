import io
import json
import os
import unittest
from contextlib import redirect_stderr, redirect_stdout

from tests.helpers import SAMPLES, SUS_HEAD, TASK_HEAD, write_tmp
from usability_test_kit import checks, report, stats, sus, tasks
from usability_test_kit.cli import main
from usability_test_kit.io import DataError, read_sus, read_tasks

S = lambda n: os.path.join(SAMPLES, n)
D = lambda n: os.path.join(SAMPLES, "defects", n)
REF = [75.0, 100.0, 50.0, 82.5, 67.5, 87.5, 57.5, 80.0]
T1 = [(1, 60), (1, 75), (1, 80), (1, 90), (1, 100), (1, 120), (1, 150), (0, 240)]


def rows(pairs, task="T1"):
    return [{"participant": "P%d" % i, "task": task, "success": s, "time": t}
            for i, (s, t) in enumerate(pairs)]


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = main(list(argv))
    return rc, out.getvalue(), err.getvalue()


class IoTests(unittest.TestCase):
    def test_read_sus(self):
        r = read_sus(S("sus.csv"))
        self.assertEqual(len(r), 8)
        self.assertEqual(r[0]["answers"], list("4242424242"))

    def test_read_tasks(self):
        r = read_tasks(S("tasks.csv"))
        self.assertEqual(len(r), 32)
        self.assertEqual((r[0]["task"], r[0]["success"], r[0]["time"]), ("T1", "1", "60"))

    def test_missing_column(self):
        p = write_tmp("participant,task,success\nA,T1,1\n")
        with self.assertRaises(DataError):
            read_tasks(p)

    def test_blank_is_none(self):
        p = write_tmp(SUS_HEAD + "A,4,,4,2,4,2,4,2,4,2\n")
        self.assertIsNone(read_sus(p)[0]["answers"][1])

    def test_non_numeric_time_kept_raw(self):
        p = write_tmp(TASK_HEAD + "A,T1,1,abc\n")
        self.assertEqual(read_tasks(p)[0]["time"], "abc")

    def test_bom_header(self):
        p = write_tmp("\ufeff" + SUS_HEAD + "A,4,2,4,2,4,2,4,2,4,2\n", encoding="utf-8")
        self.assertEqual(read_sus(p)[0]["participant"], "A")


class SusTests(unittest.TestCase):
    def test_odd_items(self):
        self.assertEqual([sus.contribution(i, 5) for i in (1, 3, 5, 7, 9)], [4] * 5)

    def test_even_items(self):
        self.assertEqual([sus.contribution(i, 5) for i in (2, 4, 6, 8, 10)], [0] * 5)

    def test_all_three(self):
        self.assertEqual(sus.score([3] * 10), 50.0)

    def test_best(self):
        self.assertEqual(sus.score([5, 1] * 5), 100.0)

    def test_worst(self):
        self.assertEqual(sus.score([1, 5] * 5), 0.0)

    def test_reference_scores_and_study(self):
        _, f = None, None
        scored, _ = checks.check_sus(read_sus(S("sus.csv")))
        scores = [sus.score(a) for _, a in scored]
        self.assertEqual(scores, REF)
        st = sus.study(scores)
        self.assertEqual(("%.1f" % st["mean"], "%.1f" % st["sd"], "%.1f" % st["low"],
                          "%.1f" % st["high"]), ("75.0", "16.3", "61.4", "88.6"))

    def test_n1_is_na(self):
        st = sus.study([70.0])
        self.assertIsNone(st["sd"])
        self.assertIn("sd n/a  95% CI n/a", report.sus_study_line(st, 68.0))

    def test_blank_sheet_left_out(self):
        p = write_tmp(SUS_HEAD + "A,4,2,4,,4,2,4,2,4,2\nB,4,2,4,2,4,2,4,2,4,2\n")
        scored, _ = checks.check_sus(read_sus(p))
        self.assertEqual([w for w, _ in scored], ["B"])

    def test_benchmark_wording(self):
        self.assertEqual(sus.benchmark_verdict(75, 68), "mean above")
        self.assertEqual(sus.benchmark_verdict(60, 68), "mean below")
        self.assertEqual(sus.benchmark_verdict(68, 68), "CI includes benchmark")


class StatsTests(unittest.TestCase):
    def test_t_table(self):
        self.assertEqual((stats.t_crit(1), stats.t_crit(7), stats.t_crit(30)), (12.706, 2.365, 2.042))

    def test_t_beyond_30(self):
        self.assertEqual(stats.t_crit(31), 1.960)

    def test_t_bad_df(self):
        with self.assertRaises(ValueError):
            stats.t_crit(0)

    def test_wald_7_of_8(self):
        lo, hi = stats.adjusted_wald(7, 8)
        self.assertEqual(("%.1f" % (100 * lo), "%.1f" % (100 * hi)), ("50.8", "99.9"))

    def test_wald_zero_clipped(self):
        self.assertEqual(stats.adjusted_wald(0, 5)[0], 0.0)

    def test_wald_all_clipped(self):
        self.assertEqual(stats.adjusted_wald(5, 5)[1], 1.0)

    def test_geo_single(self):
        g = stats.geo_stats([50.0])
        self.assertAlmostEqual(g["geo"], 50.0)
        self.assertIsNone(g["low"])


class TaskTests(unittest.TestCase):
    def test_t1_geo_ci(self):
        t = tasks.summarize(rows(T1))[0]
        self.assertEqual(["%.1f" % x for x in (t["geo"], t["geo_low"], t["geo_high"])],
                         ["92.6", "69.8", "122.8"])

    def test_median(self):
        self.assertEqual(tasks.summarize(rows(T1))[0]["median"], 90.0)

    def test_times_all(self):
        t = tasks.summarize(rows(T1), "all")[0]
        self.assertEqual(t["n_time"], 8)

    def test_k1(self):
        t = tasks.summarize(rows([(1, 60), (0, 100)]))[0]
        self.assertEqual((t["n_time"], t["geo_low"]), (1, None))

    def test_k0(self):
        t = tasks.summarize(rows([(1, None), (0, 100)]))[0]
        self.assertEqual((t["geo"], t["geo_low"], t["median"], t["n_time"]), (None, None, None, 0))

    def test_rate_is_x_over_n(self):
        t = tasks.summarize(rows(T1))[0]
        self.assertEqual(t["rate"], 0.875)
        self.assertIn("87.5%", report.task_line(t))


class CheckTests(unittest.TestCase):
    def ids(self, findings):
        return {f.id for f in findings}

    def test_sus001(self):
        _, f = checks.check_sus(read_sus(write_tmp(SUS_HEAD + "A,6,2,4,2,4,2,4,2,4,2\n")))
        self.assertIn("SUS001", self.ids(f))

    def test_sus002(self):
        _, f = checks.check_sus(read_sus(write_tmp(SUS_HEAD + "A,,2,4,2,4,2,4,2,4,2\n")))
        self.assertIn("SUS002", self.ids(f))

    def test_sus003(self):
        line = "A,4,2,4,2,4,2,4,2,4,2\n"
        _, f = checks.check_sus(read_sus(write_tmp(SUS_HEAD + line + line)))
        self.assertIn("SUS003", self.ids(f))

    def test_sus010(self):
        _, f = checks.check_sus(read_sus(S("sus.csv")))
        self.assertEqual([x.id for x in f], ["SUS010"])

    def test_tsk001(self):
        _, f = checks.check_tasks(read_tasks(write_tmp(TASK_HEAD + "A,T1,Y,5\n")))
        self.assertIn("TSK001", self.ids(f))

    def test_tsk003(self):
        _, f = checks.check_tasks(read_tasks(write_tmp(TASK_HEAD + "A,T1,1,5\nA,T1,0,6\n")))
        self.assertIn("TSK003", self.ids(f))

    def test_tsk010(self):
        s = read_sus(write_tmp(SUS_HEAD + "A,4,2,4,2,4,2,4,2,4,2\n"))
        t = read_tasks(write_tmp(TASK_HEAD + "B,T1,1,5\n"))
        self.assertEqual([f.id for f in checks.check_cross(s, t)], ["TSK010", "TSK010"])

    def test_tsk002_and_011(self):
        v, f = checks.check_tasks(read_tasks(write_tmp(TASK_HEAD + "A,T1,1,-5\n")))
        self.assertEqual((v, f[0].id), ([], "TSK002"))
        out = checks.check_outliers(rows([(1, 60)] * 7 + [(1, 2000)]))
        self.assertEqual([f.id for f in out], ["TSK011"])


class CliTests(unittest.TestCase):
    def test_exit0_samples(self):
        rc, out, _ = run("report", "--sus", S("sus.csv"), "--tasks", S("tasks.csv"))
        self.assertEqual(rc, 0)
        self.assertIn("mean 75.0  sd 16.3  95% CI 61.4..88.6", out)
        self.assertIn("T1  success 7/8 87.5%  95% CI 50.8%..99.9%  time geo 92.6 s  "
                      "95% CI 69.8..122.8  median 90.0  n_time 7", out)

    def test_exit1_defects_lists_all(self):
        rc, out, _ = run("check", "--sus", D("sus.csv"), "--tasks", D("tasks.csv"))
        self.assertEqual(rc, 1)
        for i in ("SUS001", "SUS002", "SUS003", "TSK001", "TSK002", "TSK003", "TSK010", "TSK011"):
            self.assertIn(i, out)

    def test_exit2_missing_file(self):
        self.assertEqual(run("score", "--sus", S("nope.csv"))[0], 2)

    def test_exit2_usage(self):
        self.assertEqual(run("score")[0], 2)

    def test_score_text_and_csv_header(self):
        rc, out, _ = run("score", "--sus", S("sus.csv"))
        self.assertEqual(rc, 0)
        self.assertIn("SUS  n 8  mean 75.0  sd 16.3  95% CI 61.4..88.6  benchmark 68.0 (mean above)", out)
        _, out, _ = run("score", "--sus", S("sus.csv"), "--format", "csv")
        self.assertEqual(out.splitlines()[0], "type,id,n,mean,sd,ci_low,ci_high,benchmark,verdict")

    def test_score_json_and_tasks_formats(self):
        _, out, _ = run("score", "--sus", S("sus.csv"), "--format", "json")
        self.assertEqual(len(json.loads(out)["participants"]), 8)
        _, out, _ = run("tasks", "--tasks", S("tasks.csv"), "--format", "json")
        self.assertEqual(len(json.loads(out)), 4)
        _, out, _ = run("tasks", "--tasks", S("tasks.csv"), "--times", "all", "--format", "csv")
        self.assertTrue(out.startswith("task,x,n,"))

    def test_markdown_headings(self):
        _, out, _ = run("report", "--sus", S("sus.csv"), "--tasks", S("tasks.csv"))
        for h in ("Summary", "SUS", "Tasks", "Data checks", "Method"):
            self.assertIn("\n## %s\n" % h, out)

    def test_defect_report_still_prints(self):
        rc, out, _ = run("report", "--sus", D("sus.csv"), "--tasks", D("tasks.csv"))
        self.assertEqual(rc, 1)
        self.assertIn("## Method", out)

    def test_out_file(self):
        p = write_tmp("")
        rc, out, _ = run("score", "--sus", S("sus.csv"), "--out", p)
        self.assertEqual((rc, out), (0, ""))
        with open(p, encoding="utf-8") as f:
            self.assertIn("DEMO-P01  SUS 75.0", f.read())


if __name__ == "__main__":
    unittest.main()
