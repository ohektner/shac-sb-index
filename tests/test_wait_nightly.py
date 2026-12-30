"""Which nightly run the leans export waits for."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "databricks" / "scripts"))
from wait_nightly import verdict  # noqa: E402


def a_run(start, life="TERMINATED", result="SUCCESS"):
    return {"start_time": start, "state": {"life_cycle_state": life, "result_state": result}}


def test_runs_from_before_the_upload_do_not_count():
    assert verdict([], 100) == "none"
    assert verdict([a_run(99)], 100) == "none"
    assert verdict([a_run(50, result="FAILED"), a_run(100)], 100) == "ok"


def test_running_and_failed():
    assert verdict([a_run(120, life="RUNNING", result=None)], 100) == "running"
    assert verdict([a_run(120, result="FAILED")], 100) == "failed"
    assert verdict([a_run(120, life="SKIPPED", result=None)], 100) == "failed"
