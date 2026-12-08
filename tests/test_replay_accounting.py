import json
from pathlib import Path

import jsonschema
import pytest
import yaml
from click.testing import CliRunner

from modelswap_replay.cli import load_decision_front_matter, main
from src.sampler.traffic_sampler import load_trace_store
from tests.support import FIXTURE_ROOT, RECORDED_ROOT, ROUTES_PATH


def make_route(tmp_path, minimum, free_incumbent=False):
    route = yaml.safe_load(ROUTES_PATH.read_text(encoding="utf-8"))["routes"][0]
    traces = [trace.model_dump(mode="json") for trace in load_trace_store(FIXTURE_ROOT / route["trace_store"])]
    if free_incumbent:
        for trace in traces:
            trace["incumbent_cost_usd"] = 0
    store = tmp_path / "traces"
    store.mkdir()
    with (store / "traffic.jsonl").open("w", encoding="utf-8") as handle:
        for trace in traces:
            print(json.dumps(trace), file=handle)
    route["trace_store"] = str(store)
    route["sample"]["min_sample_count"] = minimum
    routes_path = tmp_path / "routes.yaml"
    routes_path.write_text(yaml.safe_dump({"routes": [route]}), encoding="utf-8")
    return routes_path, store


def test_reexported_traces_cannot_satisfy_the_minimum_sample(tmp_path):
    routes, store = make_route(tmp_path, minimum=7)
    rows = (store / "traffic.jsonl").read_text(encoding="utf-8")
    (store / "reexport.jsonl").write_text(rows, encoding="utf-8")
    out = tmp_path / "decision.md"
    args = ["replay", "--route", "customer-support", "--release", "fixture-candidate-v1",
            "--routes", str(routes), "--recorded-root", str(RECORDED_ROOT), "--out", str(out)]
    runner = CliRunner()
    result = runner.invoke(main, args)
    assert result.exit_code == 0, result.output
    record = load_decision_front_matter(out)
    assert record["verdict"] == "defer"
    assert record["sample_window"]["request_count"] == record["judge"]["judged_count"] == 6
    assert record["judge"]["candidate_wins"] == 5

    conflicting = json.loads(rows.splitlines()[0])
    conflicting["incumbent_cost_usd"] += 1
    (store / "conflicting.jsonl").write_text(json.dumps(conflicting), encoding="utf-8")
    before = out.read_bytes()
    result = runner.invoke(main, args)
    assert result.exit_code != 0
    assert "conflicting records for trace_id 'trace-cs-001' on route 'customer-support'" in result.output
    assert out.read_bytes() == before


@pytest.mark.parametrize(("candidate_cost", "verdict", "ratio"), [
    (0.0, "swap", 0.0), (0.10, "route-split-at-25%", None),
])
def test_zero_baseline_cost_in_decision_batch_and_curve(tmp_path, candidate_cost, verdict, ratio):
    routes, _ = make_route(tmp_path, minimum=6, free_incumbent=True)
    release = "candidate-effort-medium"
    recorded_root = tmp_path / "responses"
    release_path = recorded_root / release
    release_path.mkdir(parents=True)
    for fixture in (RECORDED_ROOT / "fixture-candidate-v1").glob("trace-cs-*.json"):
        response = json.loads(fixture.read_text(encoding="utf-8"))
        response["cost_usd"] = candidate_cost
        (release_path / fixture.name).write_text(json.dumps(response), encoding="utf-8")
    common = ["--routes", str(routes), "--recorded-root", str(recorded_root)]
    out_dir = tmp_path / "decisions"
    report = tmp_path / "batch.jsonl"
    runner = CliRunner()
    result = runner.invoke(main, ["batch-replay", "--release", release, "--out-dir", str(out_dir),
                                  "--report", str(report), *common])
    assert result.exit_code == 0, result.output
    row = json.loads(report.read_text(encoding="utf-8"))
    assert (row["verdict"], row["cost_delta_ratio"]) == (verdict, ratio)
    decision = out_dir / f"{release}-customer-support.md"
    record = load_decision_front_matter(decision)
    schema_path = Path("schemas/decision-record.schema.json")
    jsonschema.validate(record, json.loads(schema_path.read_text(encoding="utf-8")))
    assert record["deltas"]["cost_per_request_usd"] == candidate_cost
    assert record["deltas"]["cost_ratio"] == ratio
    result = runner.invoke(main, ["show", "--decision", str(decision)])
    expected_display = "+0.000" if ratio == 0 else "n/a (zero-cost incumbent)"
    assert result.exit_code == 0 and expected_display in result.output
    assert expected_display in decision.read_text(encoding="utf-8")

    curve = ["curve", "--route", "customer-support", "--release", "candidate", "--efforts", "medium", *common]
    result = runner.invoke(main, [*curve, "--json"])
    assert result.exit_code == (0 if verdict == "swap" else 1), result.output
    data = json.loads(result.output)
    assert data["cheapest_clearing"] == ("medium" if verdict == "swap" else None)
    assert data["curve"][0]["cost_delta_ratio"] == ratio
    result = runner.invoke(main, curve)
    assert verdict in result.output and ("+0.0%" if ratio == 0 else "n/a") in result.output
