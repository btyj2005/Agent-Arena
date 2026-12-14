"""Numeric aggregates with explicit exclusions and denominators."""
import csv
from io import StringIO


def comparison_rows(results: list[dict], mode: str) -> list[dict]:
    rows = []
    for pair in results:
        if pair["mode"] != mode:
            continue
        for agent in pair["agents"]:
            rows.append({
                "pair_id": pair["id"], "mode": mode, "started_utc": pair["started_utc"],
                "layout": pair["layout"], "difficulty": pair["difficulty"], "seed": pair["seed"],
                "model": pair["model"]["model"] if pair["model"] else None,
                "endpoint": pair["model"]["endpoint"] if pair["model"] else None,
                "temperature": pair["model"]["temperature"] if pair["model"] else None,
                "max_tokens": pair["model"]["max_tokens"] if pair["model"] else None,
                "timeout": pair["model"]["timeout"] if pair["model"] else None,
                **pair["limits"],
                **{key: value for key, value in agent.items() if key != "trace"},
            })
    return rows


def success_summary(rows: list[dict]) -> dict:
    finished = [row for row in rows if row["outcome"] in {"success", "game_failure", "limit"}]
    successes = sum(row["outcome"] == "success" for row in finished)
    return {
        "pairs": len({row["pair_id"] for row in rows}),
        "completed_missions": len(finished),
        "successes": successes,
        "success_rate": successes / len(finished) if finished else None,
        "api_failures": sum(row["outcome"] == "api_failure" for row in rows),
        "interrupted": sum(row["outcome"] == "interrupted" for row in rows),
    }


def as_csv(rows: list[dict]) -> str:
    if not rows:
        return ""
    stream = StringIO()
    sink = csv.DictWriter(stream, fieldnames=list(rows[0]))
    sink.writeheader()
    sink.writerows(rows)
    return stream.getvalue()
