from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

RESULT_FIELDS = [
    "timestamp",
    "status",
    "algorithm_name",
    "input_size",
    "execution_time_ms",
    "comparisons",
    "swaps",
    "recursion_depth_max",
    "dataset_file",
    "dataset_seed",
    "repetition",
    "anomalies",
    "trace_id",
    "span_id",
    "error_type",
    "error_message",
]


def write_results(results: list[dict], output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)

    csv_path = output_dir / "experiments.csv"
    json_path = output_dir / "experiments.json"
    summary_path = output_dir / "summary.json"

    rows = [_serialize_row(result) for result in results]

    with csv_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=RESULT_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(rows, file, indent=2, ensure_ascii=False)

    summary = build_summary(results)
    with summary_path.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2, ensure_ascii=False)

    return {
        "csv": csv_path,
        "json": json_path,
        "summary": summary_path,
    }


def build_summary(results: list[dict]) -> dict[str, dict]:
    grouped_results: dict[str, list[dict]] = defaultdict(list)
    for result in results:
        grouped_results[result["algorithm_name"]].append(result)

    summary: dict[str, dict] = {}
    for algorithm_name, algorithm_results in grouped_results.items():
        successful_results = [
            item for item in algorithm_results if item["status"] == "success"
        ]
        execution_times = [item["execution_time_ms"] for item in successful_results]

        summary[algorithm_name] = {
            "executions": len(algorithm_results),
            "successful_executions": len(successful_results),
            "failed_executions": len(algorithm_results) - len(successful_results),
            "average_execution_time_ms": round(mean(execution_times), 6)
            if execution_times
            else None,
            "max_execution_time_ms": round(max(execution_times), 6)
            if execution_times
            else None,
            "min_execution_time_ms": round(min(execution_times), 6)
            if execution_times
            else None,
        }

    return summary


def _serialize_row(result: dict) -> dict:
    row = {}
    for field in RESULT_FIELDS:
        value = result.get(field)
        if field == "anomalies":
            row[field] = "; ".join(value) if value else ""
        else:
            row[field] = value
    return row
