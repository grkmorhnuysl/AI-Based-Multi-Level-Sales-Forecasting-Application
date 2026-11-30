"""Reconcile archived evidence and score contributions of specific SKUs without fitting."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def contributions(rows, ids, actual, naive, model):
    total = float(actual.sum())
    results = []
    for row in rows:
        index = list(ids).index(row["id"])
        y, n, m = (values[:, index] for values in (actual, naive, model))
        en, em = n - y, m - y
        metrics = {
            "wape_contribution_delta_pp": 100 * float((np.abs(em) - np.abs(en)).sum()) / total,
            "bias_contribution_naive_pp": 100 * float(en.sum()) / total,
            "bias_contribution_model_pp": 100 * float(em.sum()) / total,
            "bias_contribution_delta_pp": 100 * float((em - en).sum()) / total,
            "rmse_naive_usd": float(np.sqrt(np.mean(en ** 2))),
            "rmse_model_usd": float(np.sqrt(np.mean(em ** 2))),
            "delta_sse_usd2": float((em ** 2 - en ** 2).sum()),
            "realized_volume_share_percent": 100 * float(y.sum()) / total,
        }
        if not np.isclose(row["sse_increase_usd2"], metrics["delta_sse_usd2"], rtol=1e-10):
            raise ValueError(f"Disagreement with archived contribution for {row['id']}")
        results.append(row | metrics)
    return results


def verify(root, output):
    audit_dir = root / "artifacts/evaluations/iowa-overfitting-audit"
    sys.path.insert(0, str(audit_dir))
    import audit

    existing = audit.load(audit_dir / "results.json")
    for path, digest in existing["inputs_before_and_after_sha256"].items():
        if audit.digest(root / path) != digest:
            raise ValueError(f"Protected audit input mismatch: {path}")
    vol = audit.load(audit_dir / "product-context.json")
    approved_2025 = audit.HOLD / "iowa-2025-jan-aug.zip"
    panel24 = pd.read_csv(audit.SRC / "training-2024-monthly.csv", dtype={"entity": str})
    gross, receipt, _ = audit.normalized(approved_2025, 2025)
    assert receipt["export_rows"] == 1_627_818
    assert set(gross.month.unique()) == {f"2025-{n:02}" for n in range(1, 9)}
    panel25 = audit.aggregate(gross)
    del gross
    choices = existing["selected"]
    expected = {
        "2024": {"company": 4.76, "region": 10.86, "product": 24.40, "customer": 23.21},
        "2025-01/08": {"company": 5.98, "region": 9.69, "product": 25.06, "customer": 22.27},
    }
    data = {}
    for period, panel in (("2024", panel24), ("2025-01/08", panel25)):
        year = period[:4]
        stored = existing["historical_holdout"][period]
        months = [row["month"] for row in stored["product"]["months"]]
        data[period] = {}
        with np.load(audit.SRC / f"forecasts-{year}.npz", allow_pickle=False) as archive:
            for scope, method in choices.items():
                ids, actual, naive, model = audit.matrices(panel, archive, scope, method, months)
                ref, selected = audit.values(actual, naive), audit.values(actual, model)
                audit.same(ref, stored[scope]["reference"])
                audit.same(selected, stored[scope]["model"])
                assert round(selected["wape_percent"], 2) == expected[period][scope]
                data[period][scope] = {"reference": ref, "model": selected}
                if scope == "product":
                    top = stored["product"]["top_sse_increase_entities"][:3]
                    data[period][scope]["selected_skus"] = contributions(
                        top, ids, actual, naive, model,
                    )
    result = {
        "classification": "read_only_reconciliation_of_consumed_test_results",
        "verified_reference_wape_percent": expected,
        "development": existing["development"],
        "independent_test_historical": data,
        "common_cohort_jan_aug": existing["january_august_common_cohort"],
        "sku_volume_context": vol,
        "scientific_input_sha256": existing["inputs_before_and_after_sha256"],
    }
    with output.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print("Eight published WAPE values matched; all four metrics rejoined by scope and period.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    verify(args.root.resolve(), args.output)
