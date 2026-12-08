import copy
import json
from pathlib import Path

import pytest

from app.baselines import future_months
from app.experiment_v2 import (
    digest,
    readiness,
    seal_selection,
    validate_bundle,
    verify_selection,
    write_selection,
)

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = json.loads((ROOT / "docs/contracts/experiment-v2.json").read_bytes())
REGISTRY = json.loads((ROOT / "docs/contracts/seen-periods-v2.json").read_bytes())


@pytest.fixture
def experiment():
    e = copy.deepcopy(CONTRACT["experiments"][0])
    e["data"].update(
        source_id="synthetic-software-test-only",
        canonical_sha256="a" * 64,
        profile_sha256="b" * 64,
        complete_months=future_months("2019-11", 36),
        test_unseen_attestation="Fixture only, not evidence of real accuracy",
    )
    e["windows"] = {
        "train": {"start": "2019-12", "end": "2020-11"},
        "validation": {"start": "2020-12", "end": "2021-11"},
        "test": {"start": "2021-12", "end": "2022-11"},
    }
    e["origins"] = {"validation": ["2020-11"], "test": ["2021-11"]}
    e["cohort"].update(cutoff="2020-11", sha256="c" * 64)
    e["acceptance"].update(
        max_wape_percent=50,
        max_absolute_bias_percent=10,
        segment_max_relative_mae_degradation={"high_volume": 0.1, "sparse": 0.2},
        business_decision="Synthetic fixture thresholds; not approved business policy",
    )
    return e


def seal(e, registry=REGISTRY, parameters=None):
    return seal_selection(
        e,
        registry,
        selected="median_12",
        fitted_parameters=parameters or {},
        validation_sha256="d" * 64,
        provenance={
            "code_commit": "e" * 40,
            "working_tree_sha256": "f" * 64,
            "dependency_lock_sha256": "0" * 64,
        },
    )


def test_committed_draft_cannot_open_test():
    result = validate_bundle(CONTRACT, REGISTRY)
    assert len(result) == 2
    for blockers in result.values():
        assert set(blockers) == {
            "missing_data_identity",
            "missing_cohort_hash",
            "missing_unseen_test_attestation",
            "missing_windows",
        }
    with pytest.raises(ValueError, match="Test blocked"):
        seal(CONTRACT["experiments"][0])


def test_fixed_and_rolling_origins_remain_distinct(experiment):
    assert readiness(experiment, REGISTRY) == []
    experiment.update(mode="rolling_origin", horizon=1, experiment_id="monthly-fixture")
    with pytest.raises(ValueError, match="origins"):
        readiness(experiment, REGISTRY)
    experiment["origins"] = {
        "validation": future_months("2020-10", 12),
        "test": future_months("2021-10", 12),
    }
    assert readiness(experiment, REGISTRY) == []


@pytest.mark.parametrize(
    "field,value",
    [
        ("unit", "units"),
        ("horizon", True),
        ("candidate_budget", 3),
        ("seed", False),
    ],
)
def test_invalid_protocol_is_rejected(experiment, field, value):
    experiment[field] = value
    with pytest.raises(ValueError):
        readiness(experiment, REGISTRY)


@pytest.mark.parametrize("value", [-1, float("nan"), float("inf"), True, "10"])
def test_invalid_thresholds_are_not_accepted(experiment, value):
    experiment["acceptance"]["max_wape_percent"] = value
    with pytest.raises(ValueError, match="threshold"):
        readiness(experiment, REGISTRY)


def test_missing_decision_and_segment_limits_block_seal(experiment):
    experiment["acceptance"]["segment_max_relative_mae_degradation"]["sparse"] = None
    assert "missing_business_thresholds_or_decision" in readiness(experiment, REGISTRY)
    with pytest.raises(ValueError, match="Test blocked"):
        seal(experiment)


def test_overlap_cutoff_and_future_actual_origins_are_rejected(experiment):
    for group, key, value in (
        ("windows", "validation", {"start": "2020-11", "end": "2021-10"}),
        ("cohort", "cutoff", "2021-11"),
        ("origins", "test", ["2021-12"]),
    ):
        invalid = copy.deepcopy(experiment)
        invalid[group][key] = value
        with pytest.raises(ValueError):
            readiness(invalid, REGISTRY)


def test_missing_partial_and_latest_month_checks(experiment):
    experiment["data"]["complete_months"].remove("2022-06")
    experiment["data"]["partial_months"] = ["2022-06"]
    assert "incomplete_month_coverage" in readiness(experiment, REGISTRY)
    experiment["data"]["complete_months"].append("2022-12")
    assert "test_is_not_latest_complete_fiscal_year" in readiness(experiment, REGISTRY)
    with pytest.raises(ValueError, match="Test blocked"):
        seal(experiment)


def test_seen_period_blocks_even_with_a_new_file_hash_and_attestation(experiment):
    registry = {
        "version": "2",
        "periods": [
            {
                "source_id": experiment["data"]["source_id"],
                "start": "2022-01",
                "end": "2022-01",
            }
        ],
    }
    assert "test_period_already_seen" in readiness(experiment, registry)
    experiment["data"]["canonical_sha256"] = "1" * 64
    with pytest.raises(ValueError, match="test_period_already_seen"):
        seal(experiment, registry)


def test_selection_integrity_and_no_overwrite(experiment, tmp_path):
    parameters = {"scale": 0.8, "weights": [0.25, 0.75]}
    selected = seal(experiment, parameters=parameters)
    parameters["weights"][0] = 1
    verify_selection(selected, experiment, REGISTRY)
    path = tmp_path / "selection.json"
    write_selection(path, selected)
    with pytest.raises(FileExistsError):
        write_selection(path, selected)
    assert json.loads(path.read_text()) == selected
    selected["payload"]["fitted_parameters"]["scale"] = 1
    with pytest.raises(ValueError, match="seal has changed"):
        verify_selection(selected, experiment, REGISTRY)


def test_protocol_or_seen_registry_changes_invalidate_selection(experiment):
    selected = seal(experiment)
    changed = copy.deepcopy(experiment)
    changed["acceptance"]["max_wape_percent"] = 99
    with pytest.raises(ValueError, match="Protocol changed"):
        verify_selection(selected, changed, REGISTRY)
    changed_registry = {"version": "2", "periods": []}
    with pytest.raises(ValueError, match="registry changed"):
        verify_selection(selected, experiment, changed_registry)


def test_ids_are_unique_and_digest_is_order_independent(experiment):
    with pytest.raises(ValueError, match="unique"):
        validate_bundle(
            {"version": "2", "status": "draft", "experiments": [experiment, experiment]}, REGISTRY
        )
    assert digest({"a": 1, "b": 2}) == digest({"b": 2, "a": 1})


def test_draft_cannot_be_relabelled_locked():
    changed = copy.deepcopy(CONTRACT)
    changed["status"] = "locked"
    with pytest.raises(ValueError, match="unresolved blockers"):
        validate_bundle(changed, REGISTRY)


def test_project_thresholds_and_missing_business_decision(experiment):
    annual, monthly = CONTRACT["experiments"]
    assert annual["acceptance"]["max_wape_percent"] == 30
    assert monthly["acceptance"]["max_wape_percent"] == 25
    assert annual["acceptance"]["max_absolute_bias_percent"] == 10
    assert monthly["acceptance"]["max_absolute_bias_percent"] == 5
    experiment["acceptance"]["business_decision"] = None
    with pytest.raises(ValueError, match="missing_business_thresholds_or_decision"):
        seal(experiment)
    experiment["acceptance"]["business_decision"] = True
    with pytest.raises(ValueError, match="Invalid business_decision"):
        readiness(experiment, REGISTRY)


@pytest.mark.parametrize("mode", ["fixed_origin", "rolling_origin", "batch", "xgboost"])
def test_sealed_runner_keeps_test_separate_and_consumes_receipt(
    experiment, tmp_path, monkeypatch, mode
):
    import hashlib
    import sys

    from app.sealed_backtest import main

    if mode == "xgboost":
        pytest.importorskip("xgboost")
        from app.pooled_experiment import SEALED_XGBOOST

        experiment.update(
            candidates=["seasonal_naive", "median_12", *SEALED_XGBOOST],
            feature_version="baselines-xgboost-v2.1",
        )
    if mode == "rolling_origin":
        experiment.update(mode=mode, horizon=1, experiment_id="monthly-fixture")
        experiment["origins"] = {
            "validation": future_months("2020-10", 12),
            "test": future_months("2021-10", 12),
        }
    months = experiment["data"]["complete_months"]
    csv = tmp_path / "canonical.csv"
    payload = "sale_date,revenue,country,product_id,customer_id\n" + "".join(
        f"{month}-01,1,GB,item,buyer\n" for month in months
    )
    csv.write_bytes(payload.encode())
    canonical_hash = hashlib.sha256(csv.read_bytes()).hexdigest()
    profile = tmp_path / "profile.json"
    profile.write_text(
        json.dumps(
            {
                "canonical_sha256": canonical_hash,
                "coverage": {"complete_months": months, "partial_months": []},
            }
        )
    )
    experiment["data"].update(
        canonical_sha256=canonical_hash,
        profile_sha256=hashlib.sha256(profile.read_bytes()).hexdigest(),
    )
    experiment["cohort"]["sha256"] = digest(
        {"scope": "product", "cutoff": experiment["cohort"]["cutoff"], "entities": ["item"]}
    )
    plan, registry, provenance = (
        tmp_path / name for name in ("plan.json", "seen.json", "code.json")
    )
    plan.write_text(json.dumps(experiment))
    registry.write_text(json.dumps(REGISTRY))
    provenance.write_text(json.dumps(seal(experiment)["payload"]["provenance"]))
    output = tmp_path / "output"
    args = [str(path) for path in (plan, registry, csv, profile, output, provenance)]
    args += ["--ledger", str(tmp_path / "ledger")]
    if mode == "batch":
        scopes = {"company": "company", "country": "GB", "product": "item", "customer": "buyer"}
        plans = []
        for scope, entity in scopes.items():
            current = copy.deepcopy(experiment)
            current.update(scope=scope, experiment_id=f"fixture-annual-{scope}")
            current["cohort"]["sha256"] = digest(
                {
                    "scope": scope,
                    "cutoff": current["cohort"]["cutoff"],
                    "entities": [entity],
                }
            )
            plan.write_text(json.dumps(current))
            monkeypatch.setattr(
                sys,
                "argv",
                ["sealed_backtest", "select", *args[:4], str(output / scope), *args[5:]],
            )
            main()
            plans.append(current)
        plan.write_text(json.dumps({"experiments": plans}))
        monkeypatch.setattr(sys, "argv", ["sealed_backtest", "test-batch", *args])
        main()
        receipts = [
            json.loads((output / scope / "test-receipt.json").read_text()) for scope in scopes
        ]
        assert len({receipt["batch"] for receipt in receipts}) == 1
        assert len(list((tmp_path / "ledger").glob("*/*.json"))) == 1
        for scope in scopes:
            report = json.loads((output / scope / "test.json").read_text())
            if scope == "company":
                assert "high_volume" not in report["checks"] and report["critical_segments"] == {}
            candidate = report["horizon_comparison"]["7-12"]["seasonal_naive"]["candidate"]
            assert candidate["observations"] == 6
        with pytest.raises(FileExistsError):
            main()
        return
    monkeypatch.setattr(sys, "argv", ["sealed_backtest", "select", *args])
    main()
    assert not (output / "test.json").exists()
    if mode == "xgboost":
        validation = json.loads((output / "validation.json").read_bytes())
        assert set(validation["comparison"]) == set(experiment["candidates"])
    monkeypatch.setattr(sys, "argv", ["sealed_backtest", "test", *args])
    main()
    result = json.loads((output / "test.json").read_bytes())
    assert set(result["comparison"]) == {"seasonal_naive"}
    assert result["promotion"].startswith("blocked")
    assert len(result["largest_errors_by_month"]) == 12
    assert "1" in result["intervals"]
    if mode != "rolling_origin":
        result_7_to_12 = result["horizon_comparison"]["7-12"]["seasonal_naive"]["candidate"]
        assert result_7_to_12["observations"] == 6
        assert result["horizon_comparison"]["1-12"] == result["comparison"]
    result_receipt = json.loads((output / "test-result-receipt.json").read_bytes())
    assert (
        result_receipt["report_sha256"]
        == hashlib.sha256((output / "test.json").read_bytes()).hexdigest()
    )

    with pytest.raises(FileExistsError):
        main()


def test_experimental_refit_roundtrip_rejects_cross_dataset_and_failed_test(experiment, tmp_path):
    import hashlib
    from datetime import date
    from uuid import uuid4

    from app.experimental_artifact import CHECKS, build_artifact, decode_artifact, model_identity
    from app.forecast_jobs import ArtifactError, load_artifact
    from app.forecast_promotion import predict_candidates

    selection = seal(experiment)
    report = {
        "promotion": "blocked_pending_release_review",
        "selection_sha256": selection["sha256"],
        "checks": dict.fromkeys(CHECKS, True),
    }
    months = experiment["data"]["complete_months"]
    training = {month: 10_000 + index for index, month in enumerate(months)}
    artifact = build_artifact(experiment, REGISTRY, selection, report, training)
    identity = model_identity(experiment, selection)
    model = decode_artifact(
        json.dumps(artifact), expected_identity=identity, algorithm="median_12", fit_end=months[-1]
    )
    assert model.forecast(12) == predict_candidates(training, 12)["median_12"]
    filename = f"{uuid4()}.json"
    encoded = json.dumps(artifact).encode()
    (tmp_path / filename).write_bytes(encoded)
    checksum = hashlib.sha256(encoded).hexdigest()
    fit_end = date.fromisoformat(months[-1] + "-01")
    reconstructed = load_artifact(
        tmp_path, filename, checksum, "median_12", fit_end, experimental_identity=identity
    )
    assert reconstructed == model
    with pytest.raises(ArtifactError):
        load_artifact(
            tmp_path, filename, "0" * 64, "median_12", fit_end, experimental_identity=identity
        )
    with pytest.raises(ValueError, match="incompatible"):
        decode_artifact(
            json.dumps(artifact),
            expected_identity={**identity, "dataset_sha256": "0" * 64},
            algorithm="median_12",
            fit_end=months[-1],
        )
    report["checks"]["bias"] = False
    with pytest.raises(ValueError, match="accepted test"):
        build_artifact(experiment, REGISTRY, selection, report, training)


def test_plan_uses_latest_window_and_ledger_rejects_another_mode(experiment, tmp_path):
    from app.model_series import Snapshot
    from app.prepare_experiment_v2 import make_plan
    from app.sealed_backtest import claim_test_period

    months = experiment["data"]["complete_months"]
    cutoff = months[-25]
    series = {month: 10_000 for month in months if month <= cutoff}
    snapshot = Snapshot(frozenset(months), frozenset(), {"product": {"p": series}})
    plan = make_plan(
        experiment,
        snapshot,
        {"canonical_sha256": "a" * 64},
        "b" * 64,
        "synthetic-plan",
        "fixture",
    )
    assert readiness(plan, REGISTRY) == []
    assert plan["windows"]["test"] == {"start": months[-12], "end": months[-1]}
    assert plan["cohort"]["cutoff"] == cutoff
    claim_test_period(tmp_path, plan, "a" * 64)
    with pytest.raises(FileExistsError, match="overlaps"):
        claim_test_period(tmp_path, {**plan, "experiment_id": "monthly"}, "b" * 64)


def test_fiscal_plan_keeps_december_origin_when_newer_months_exist(experiment):
    from app.model_series import Snapshot
    from app.prepare_experiment_v2 import make_plan

    complete = [*experiment["data"]["complete_months"], "2022-12", "2023-01"]
    snapshot = Snapshot(
        frozenset(complete), frozenset(), {"product": {"p": dict.fromkeys(complete[:12], 10_000)}}
    )
    plan = make_plan(
        experiment,
        snapshot,
        {"canonical_sha256": "a" * 64},
        "b" * 64,
        "synthetic-aligned",
        "fixture",
    )
    assert plan["windows"]["test"] == {"start": "2021-12", "end": "2022-11"}
    assert readiness(plan, REGISTRY) == []


def test_sealed_xgboost_scores_same_rows_without_using_scoring_sales(experiment):
    pytest.importorskip("xgboost")
    from app.model_series import Snapshot
    from app.pooled_experiment import SEALED_XGBOOST
    from app.sealed_backtest import _rows, verify_candidate_support

    methods = ("seasonal_naive", *SEALED_XGBOOST)
    experiment.update(candidates=list(methods), feature_version="baselines-xgboost-v2.1")
    verify_candidate_support(experiment)
    months = experiment["data"]["complete_months"]
    history = {month: (index + 1) * 10_000 for index, month in enumerate(months)}
    changed = {
        month: (amount if month <= "2020-11" else amount * 10) for month, amount in history.items()
    }

    def predictions(values):
        snapshot = Snapshot(frozenset(months), frozenset(), {"product": {"p": values}})
        return _rows(snapshot, {"entities": ["p"]}, experiment, "validation", methods)

    first, second = predictions(history), predictions(changed)
    for method in methods:
        assert len(first[method]) == len(second[method]) == 12
        assert [row.prediction for row in first[method]] == [
            row.prediction for row in second[method]
        ]
        assert [row.actual for row in first[method]] != [row.actual for row in second[method]]


def test_refit_bundle_writes_verified_models_once(experiment, tmp_path):
    import hashlib
    from datetime import date

    from app.experimental_artifact import CHECKS, model_identity
    from app.forecast_jobs import load_artifact
    from app.model_series import Snapshot
    from app.refit_experiment_v2 import refit_bundle

    experiment["cohort"]["sha256"] = digest(
        {"entities": ["p"], "scope": "product", "cutoff": experiment["cohort"]["cutoff"]}
    )
    locked = seal(experiment)
    report = {
        "promotion": "blocked_pending_release_review",
        "selection_sha256": locked["sha256"],
        "checks": dict.fromkeys(CHECKS, True),
    }
    months = experiment["data"]["complete_months"]
    snapshot = Snapshot(
        frozenset(months),
        frozenset(),
        {
            "product": {"p": dict.fromkeys(months, 10_000), "new": {months[-1]: 20_000}},
        },
    )
    output = tmp_path / "bundle"
    refit_bundle(experiment, REGISTRY, locked, report, snapshot, output)
    manifest = json.loads((output / "manifest.json").read_bytes())
    assert list(manifest["models"]) == ["p"]
    model = manifest["models"]["p"]
    assert model["sha256"] == hashlib.sha256((output / model["file"]).read_bytes()).hexdigest()
    decoded = load_artifact(
        output,
        model["file"],
        model["sha256"],
        manifest["algorithm"],
        date.fromisoformat(months[-1] + "-01"),
        experimental_identity=model_identity(experiment, locked),
    )
    assert decoded.forecast(12) == [10_000] * 12
    with pytest.raises(FileExistsError):
        refit_bundle(experiment, REGISTRY, locked, report, snapshot, output)
