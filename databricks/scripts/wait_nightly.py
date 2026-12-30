"""Wait for the `shac nightly` run that follows a data upload (the leans-export workflow).

New raw files start the nightly job by themselves, a few minutes after they land. The
export should read the tables after that run, not before it.

    python databricks/scripts/wait_nightly.py --since 2026-12-30T12:05:00Z

    exit 0  a run that started at or after --since finished and succeeded, or none started
            in time (the upload may have had nothing new; the tables are then up to date)
    exit 1  that run failed, or was still going at the time limit

Standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync_raw import run  # noqa: E402

JOB_NAME = "shac nightly"


def verdict(runs: list[dict], since_ms: int) -> str:
    """'none', 'running', 'ok' or 'failed' for the first run that started after the upload."""
    later = sorted((r for r in runs if r["start_time"] >= since_ms), key=lambda r: r["start_time"])
    if not later:
        return "none"
    state = later[0]["state"]
    if state.get("life_cycle_state") not in ("TERMINATED", "SKIPPED", "INTERNAL_ERROR"):
        return "running"
    return "ok" if state.get("result_state") == "SUCCESS" else "failed"


def recent_runs(job_id: str) -> list[dict]:
    out = json.loads(
        run("jobs", "list-runs", "--job-id", job_id, "--limit", "10", "--output", "json") or "[]"
    )
    return out if isinstance(out, list) else out.get("runs", [])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--since", required=True, help="when the upload finished (UTC, ISO)")
    parser.add_argument("--start-minutes", type=float, default=25, help="wait this long to start")
    parser.add_argument("--max-minutes", type=float, default=50, help="and this long in all")
    args = parser.parse_args(argv)
    since_ms = int(datetime.fromisoformat(args.since.replace("Z", "+00:00")).timestamp() * 1000)
    jobs = json.loads(run("jobs", "list", "--name", JOB_NAME, "--output", "json") or "[]")
    if not jobs:
        print(f"no job named {JOB_NAME}")
        return 1
    began = time.monotonic()
    while True:
        state = verdict(recent_runs(str(jobs[0]["job_id"])), since_ms)
        waited = (time.monotonic() - began) / 60
        print(f"{waited:.0f} min: {state}", flush=True)
        if state in ("ok", "failed"):
            return 0 if state == "ok" else 1
        if state == "none" and waited >= args.start_minutes:
            print("No run started; exporting what is there.")
            return 0
        if waited >= args.max_minutes:
            return 1
        time.sleep(30)


if __name__ == "__main__":
    sys.exit(main())
