#!/usr/bin/env python3
"""Tests for folding a restarted run's postProcessing into its first run's files (#322)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


TOOLS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS_DIR))
import mergeRestartPostProcessing as merge  # noqa: E402

HEADER = "# Region : cellZone solidBed\n# Time\taverage(lambda)\n"


class MergeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.post = Path(self.temp_dir.name) / "postProcessing"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def write(self, relative: str, rows: str) -> Path:
        path = self.post / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(HEADER + rows)
        return path

    def test_appends_later_rows_and_drops_the_restart_dir(self) -> None:
        first = self.write("lambdaAverage/0/volFieldValue.dat", "0.0002\t1.1\n0.001\t1.5\n")
        self.write("lambdaAverage/0.001/volFieldValue.dat", "0.001\t1.5\n0.0012\t1.6\n0.002\t2.0\n")
        merge.main(["merge", str(self.post)])
        self.assertEqual(first.read_text(), HEADER + "0.0002\t1.1\n0.001\t1.5\n0.0012\t1.6\n0.002\t2.0\n")
        self.assertFalse((self.post / "lambdaAverage/0.001").exists())

    def test_rows_past_the_restart_of_a_killed_run_give_way(self) -> None:
        first = self.write("lambdaAverage/0/volFieldValue.dat", "0.001\t1.5\n0.0012\t9.9\n")
        self.write("lambdaAverage/0.001/volFieldValue.dat", "0.0012\t1.6\n0.002\t2.0\n")
        merge.main(["merge", str(self.post)])
        self.assertEqual(first.read_text(), HEADER + "0.001\t1.5\n0.0012\t1.6\n0.002\t2.0\n")

    def test_single_run_is_unchanged(self) -> None:
        first = self.write("lambdaAverage/0/volFieldValue.dat", "0.0002\t1.1\n")
        merge.main(["merge", str(self.post)])
        self.assertEqual(first.read_text(), HEADER + "0.0002\t1.1\n")

    def test_restart_file_without_first_run_counterpart_stops(self) -> None:
        self.write("lambdaAverage/0/volFieldValue.dat", "0.0002\t1.1\n")
        self.write("lambdaAverage/0.001/other.dat", "0.0012\t1.6\n")
        with self.assertRaises(SystemExit):
            merge.main(["merge", str(self.post)])


if __name__ == "__main__":
    unittest.main()
