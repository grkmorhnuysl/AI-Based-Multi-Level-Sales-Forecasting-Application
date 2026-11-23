import argparse
import json
from pathlib import Path

from app.forecast_monitoring import SavedPoint, monitor


def saved_run_points(run):
    if run["status"] != "Completed" or run["target"] != "revenue" or not run["points"]:
        raise ValueError("Expected a completed revenue forecast API response")
    entity = run["entity_id"] or "company"
    return (
        [
            SavedPoint(entity, point["target_month"][:7], float(point["value"]))
            for point in run["points"]
        ],
        {
            "run_id": run["id"],
            "origin": run["fit_end"][:7],
            "scope": run["scope"],
            "unit": run["currency"],
        },
    )


def main():
    parser = argparse.ArgumentParser(description="Write a versioned forecast monitoring report.")
    parser.add_argument("input", type=Path, help="Local JSON with saved points and snapshot fields")
    parser.add_argument("output", type=Path, help="New report file")
    parser.add_argument("--saved-run", type=Path, help="Completed forecast API JSON export")
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8-sig"))
    if args.saved_run:
        points, identity = saved_run_points(json.loads(args.saved_run.read_bytes()))
        if data.keys() & (identity.keys() | {"points"}):
            parser.error("Saved forecast identity and points must come from the API export")
        data.update(identity)
    else:
        points = [SavedPoint(**point) for point in data.pop("points")]
    result = monitor(points, **data)
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
