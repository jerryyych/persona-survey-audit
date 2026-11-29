"""Exercise the ATP2 runner and token probes against a loopback mock only."""

import argparse
import asyncio
from decimal import Decimal
import json
from threading import Thread

import pytest

from mock_server import MockServer
from parse_outputs import EXTRA_FIELDS, parse_outputs
import pilot
from rerun_data import ROOT, config_tokenizer, human_rows, load_config, read_jsonl, read_rows, sha256_text
from run_requests import dispatch, estimated_cost, make_client, prompt_variant, select_requests


@pytest.fixture
def mock():
    config = load_config()
    config["runner"]["backoff_s"] = 0.001
    active = []

    def start(**settings):
        options = {"port": 0, "server_adds_bos": True, "tokenize_adds_bos": None, "transients": False, "retry_first": 0,
                   "status_code": None, "delay_ms": 0, "omit_cost": False, "prompt_tokens_offset": 0} | settings
        server = MockServer(argparse.Namespace(**options), config)
        thread = Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True)
        thread.start()
        active.append((server, thread))
        return config, server, f"http://127.0.0.1:{server.server_port}/v1"

    yield start
    for server, thread in active:
        server.shutdown()
        server.server_close()
        thread.join()


def select(config, names=("qwen",), condition="demo", n=2):
    return list(select_requests(config, names, [condition], respondents=n, max_samples=1))


def run(config, base, items, raw, **options):
    async def batch():
        async with make_client(config, base) as client:
            adjustment = options.pop("bos_adjust", "none")
            adjustments = {name: adjustment for name in {r["config"] for r in items}}
            return await dispatch(client, config, items, raw, "completions", adjustments,
                                  options.pop("concurrency", 1), resume=True, **options)

    return asyncio.run(batch())


def test_retry_resume_and_token_price_fallback(mock, tmp_path, monkeypatch):
    config, server, base = mock(retry_first=2, omit_cost=True)
    monkeypatch.setenv(config["provider"]["api_key_env"], "mock-must-not-receive-this")
    items = select(config)
    first = run(config, base, items, tmp_path)
    assert first["failures"] == first["remaining"] == 0
    assert [r["attempts"] for r in first["records"]] == [3, 3]
    assert all("cost" not in r["usage"] and r["cost_usd"] > 0 for r in first["records"])
    second = run(config, base, items, tmp_path)
    assert second["skipped"] == 2 and not second["records"]
    assert second["cost_usd"] == first["cost_usd"]
    assert sum(server.counts.values()) == 6
    assert len(list(read_jsonl(tmp_path / "qwen/demo.jsonl"))) == 2


def test_failed_record_is_parsed_and_retried(mock, tmp_path):
    config, server, base = mock(status_code=400)
    items = select(config, condition="persona_matched", n=1)
    raw, parsed = tmp_path / "raw", tmp_path / "parsed"
    failed = run(config, base, items, raw)
    assert failed["failures"] == 1 and failed["records"][0]["attempts"] == 1
    path = parsed / "qwen/qwen/persona_matched/sample_0.csv"
    assert parse_outputs(config, raw, parsed) == 1
    row = read_rows(path)[0]
    assert tuple(row) == tuple(human_rows(config)[0]) + EXTRA_FIELDS
    assert row["answer"] == "" and row["error"] == "HTTP 400"
    messages = next(read_jsonl(ROOT / "requests/messages_persona_matched.jsonl"))
    assert row["persona_description"] == messages["messages"][0]["content"].split("Additional profile information:\n", 1)[1]
    server.options.status_code = None
    recovered = run(config, base, items, raw)
    assert recovered["skipped"] == recovered["failures"] == 0
    assert parse_outputs(config, raw, parsed) == 1 and read_rows(path)[0]["error"] == ""
    assert len(list(read_jsonl(raw / "qwen/persona_matched.jsonl"))) == 2


def test_budget_counts_other_configs_and_reserves_inflight(mock, tmp_path):
    config, server, base = mock(delay_ms=10)
    pilot_item = select(config, n=1)
    prior = run(config, base, pilot_item, tmp_path)
    items = select(config, names=("llama",))
    cap = prior["cost_usd"] + sum(estimated_cost(config, req, max_tokens=True) for req in items)
    opts = dict(budget=cap, concurrency=2)
    result = run(config, base, items, tmp_path, **opts)
    assert result["remaining"] == 0 and len(result["records"]) == 2
    blocked_item = select(config, names=("mistral_greedy",), n=1)
    cap = result["cost_usd"] + estimated_cost(config, blocked_item[0], max_tokens=True)
    stopped = run(config, base, blocked_item, tmp_path, budget=cap)
    assert stopped["budget_stop"] and stopped["remaining"] == 1
    assert stopped["cost_usd"] == result["cost_usd"] and sum(server.counts.values()) == 3
    resumed = run(config, base, blocked_item, tmp_path, budget=Decimal("1"))
    assert not resumed["budget_stop"] and len(resumed["records"]) == 1


def test_bos_strip_changes_sent_text_and_server_token_count(mock, tmp_path):
    config, _, base = mock()
    req = select(config, names=("llama",), n=1)[0]
    spec = config["configs"]["llama"]
    with_bos = run(config, base, [req], tmp_path / "with")["records"][0]
    stripped = run(config, base, [req], tmp_path / "without", bos_adjust="strip")["records"][0]
    assert with_bos["prompt_sha256"] == stripped["prompt_sha256"] == with_bos["sent_prompt_sha256"]
    bos = config_tokenizer(spec).bos_token
    assert stripped["sent_prompt_sha256"] == sha256_text(req["prompt"][len(bos):])
    assert stripped["sent_prompt_sha256"] != req["prompt_sha256"]
    assert with_bos["usage"]["prompt_tokens"] == req["tokens_with_special"]
    assert stripped["usage"]["prompt_tokens"] == req["tokens_without_special"]
    assert prompt_variant({"prompt": bos * 2 + "text"}, spec, "strip") == bos + "text"
    assert prompt_variant({"prompt": "text"}, spec, "strip") == "text"


@pytest.mark.parametrize(
    "server_adds_bos,tokenize_adds_bos,adjustment,probe_count",
    [(True, None, "none", 3), (False, None, "prepend", 7), (False, True, "prepend", 3)],
    ids=["adds-bos", "no-bos", "tokenize-disagrees"],
)
def test_pilot_confirms_each_bos_candidate(mock, tmp_path, monkeypatch,
                                          server_adds_bos, tokenize_adds_bos, adjustment, probe_count):
    config, server, base = mock(server_adds_bos=server_adds_bos, tokenize_adds_bos=tokenize_adds_bos,
                                prompt_tokens_offset=10)
    monkeypatch.setattr(pilot, "ROOT", tmp_path)
    (tmp_path / "checks").mkdir()

    assert asyncio.run(pilot.pilot(config, base, config["configs"])) == 0
    decisions = json.loads((tmp_path / "checks/pilot_decisions.json").read_text(encoding="utf-8"))
    assert decisions["go"]
    assert decisions["bos_adjust"] == {name: ("none" if name == "qwen" else adjustment) for name in config["configs"]}
    raw = tmp_path / "raw_pilot"
    probes = list(read_jsonl(raw / "bos_probes.jsonl"))
    expected_candidates = {"qwen": ["none"], "llama": ["none", "strip", "prepend"],
                           "mistral_greedy": ["none", "strip", "prepend"]}
    for name, candidates in expected_candidates.items():
        subset = [r for r in probes if r["config"] == name]
        req = select(config, names=(name,), n=1)[0]
        assert [r["bos_adjust"] for r in subset] == candidates
        assert all(r["params"]["max_tokens"] == r["usage"]["completion_tokens"] == 1 for r in subset)
        assert all(r["request_id"] == req["request_id"] and r["condition"] == "demo" for r in subset)
        assert all(r["target_prompt_tokens"] == req["tokens_with_special"] for r in subset)
        winner = next(r for r in subset if r["bos_adjust"] == decisions["bos_adjust"][name])
        assert winner["billed_prompt_tokens"] == req["tokens_with_special"]
        assert winner["usage"]["prompt_tokens"] == req["tokens_with_special"] + 10
        bos = config_tokenizer(config["configs"][name]).bos_token
        text = bos + req["prompt"] if winner["bos_adjust"] == "prepend" else req["prompt"]
        assert winner["sent_prompt_sha256"] == sha256_text(text)
    records = [record for path in raw.glob("*/*.jsonl") for record in read_jsonl(path)]
    assert len(probes) == 7 and len(records) == 81 and sum(server.counts.values()) == 88
    assert sum(r["transport"] == "completions" for r in records) == 75
    report = (tmp_path / "checks/mock_pilot_report.md").read_text(encoding="utf-8")
    assert ("The billed completion count takes precedence" in report) == (tokenize_adds_bos is not None)
    tokenize_table = report.split("## Tokenization probes")[1].split("## Completion BOS confirmation")[0]
    assert len([line for line in tokenize_table.splitlines() if line.startswith("| ")]) == probe_count + 2
    assert not (tmp_path / "checks/pilot_report.md").exists()


@pytest.mark.parametrize("wrong_probe", [True, False], ids=["no-matching-variant", "main-count-mismatch"])
def test_pilot_counts_force_no_go_even_if_tokenize_matches(mock, tmp_path, monkeypatch, wrong_probe):
    config, server, base = mock()
    monkeypatch.setattr(pilot, "ROOT", tmp_path)
    (tmp_path / "checks").mkdir()
    completion = server.completion
    llama = config["configs"]["llama"]["model"]

    def wrong_count(endpoint, body):
        status, result = completion(endpoint, body)
        is_probe = body["max_tokens"] == 1
        if endpoint == "/v1/completions" and body["model"] == llama and is_probe == wrong_probe:
            rate = Decimal(config["pricing_usd_per_token"][llama]["prompt"])
            result["usage"]["cost"] += float(10 * rate)
        return status, result

    monkeypatch.setattr(server, "completion", wrong_count)
    assert asyncio.run(pilot.pilot(config, base, config["configs"])) == 1
    decisions = json.loads((tmp_path / "checks/pilot_decisions.json").read_text(encoding="utf-8"))
    assert decisions["go"] is False
    assert ("llama" not in decisions["bos_adjust"]) == wrong_probe
    expected = "No completion probe variant" if wrong_probe else "15/15 billed completion prompt counts differ"
    assert any(expected in reason for reason in decisions["reasons"])


@pytest.mark.parametrize("code,reason", [(401, "bad API key"), (402, "out of credits"), (403, "gated-model")])
def test_fatal_status_stops_entire_batch(mock, tmp_path, code, reason):
    config, server, base = mock(status_code=code)
    result = run(config, base, select(config), tmp_path)
    assert reason in result["fatal"] and result["remaining"] == 1
    assert result["failures"] == 1 and result["records"][0]["attempts"] == 1
    assert sum(server.counts.values()) == 1


def test_exhausts_six_retry_attempts(mock, tmp_path):
    config, server, base = mock(status_code=500)
    result = run(config, base, select(config, n=1), tmp_path)
    assert result["failures"] == 1 and result["records"][0]["attempts"] == 6
    assert sum(server.counts.values()) == 6


def test_timeout_retries(mock, tmp_path):
    config, _, base = mock(delay_ms=100)
    config["runner"]["timeout_s"] = 0.02
    result = run(config, base, select(config, n=1), tmp_path)
    assert result["failures"] == 1 and result["records"][0]["attempts"] == 6
    assert result["records"][0]["error"].endswith("Timeout")
