"""
Structured telemetry emitter for PHANTOM Snakemake rules.

Appends JSON-lines progress events to `<run_dir>/events.jsonl` so external
orchestrators (e.g., Pharos) can track per-sample rule execution progress.
"""
import sys
import json
import time
from pathlib import Path

def emit_event(status: str, rule: str, sample_id: str, run_dir: str):
    """
    Append an atomic structured progress event to `events.jsonl` in `run_dir`.

    Args:
        status: Lifecycle state (`"start"` or `"complete"`).
        rule: Snakemake rule name mapped to a `(start, end)` progress range.
        sample_id: Phage sample/isolate identifier.
        run_dir: Sample output directory where `events.jsonl` is written.
    """
    events_file = Path(run_dir) / "events.jsonl"
    events_file.parent.mkdir(parents=True, exist_ok=True)

    PROGRESS_MAP = {
        "seqkit": (0.01, 0.05),
        "pharokka": (0.05, 0.30),
        "phynteny": (0.30, 0.48),
        "phold": (0.48, 0.76),
        "defense_finder": (0.76, 0.84),
        "bacphlip": (0.84, 0.89),
        "checkv": (0.89, 0.94),
        "viral_verify": (0.94, 0.97),
        "pharos_bundle": (0.97, 1.00),
        "render_annotation_report": (0.98, 1.00),
    }

    start_p, end_p = PROGRESS_MAP.get(rule, (0.0, 1.0))
    progress = start_p if status == "start" else end_p

    payload = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "sample_id": sample_id,
        "rule": rule,
        "status": status,
        "progress": round(progress, 2),
    }

    with open(events_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(payload) + "\n")

if __name__ == "__main__":
    if len(sys.argv) >= 5:
        emit_event(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
