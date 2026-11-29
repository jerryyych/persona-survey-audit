"""Probe ATP2 tokenization and pilot completions and chat against one server.

Reads the pinned request set and tokenizer cache. Writes raw_pilot/ and
checks/pilot_decisions.json plus a pilot report in checks/. Use --base-url
for a local mock, whose report is titled and saved as a mock report. Use
--configs to pilot a subset; a GO then covers only those configs, and
run_requests.py refuses the others.
"""

import argparse
import asyncio
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
import json
from statistics import mean

import httpx

from parsers import LETTERS, parse_paper_compat, parse_primary, parse_strict
from rerun_data import ROOT, config_tokenizer, json_line, load_config, succeeded, utc_now
from run_requests import (
    BOS_ADJUSTMENTS, FATAL, configured_bos_adjust, dispatch, estimated_cost, execute,
    make_client, prompt_variant, select_requests,
)


COST_TOLERANCE_TOKENS = Decimal("0.25")


async def probe(client, req, spec, adjustment):
    """Return the server's token count for one prompt variant.

    Featherless' /v1/tokenize takes {"model", "text"} and returns only
    {"count", "model"}; token IDs are not exposed, so the probe compares counts.
    """
    prompt = prompt_variant(req, spec, adjustment)
    try:
        response = await client.post("tokenize", json={"model": spec["model"], "text": prompt})
        if not response.is_success:
            return None, f"HTTP {response.status_code}"
        result = response.json()
        count = result.get("count")  # Featherless shape; the local mock also returns "tokens"
        if count is None and isinstance(result.get("tokens"), list):
            count = len(result["tokens"])
        if type(count) is not int or count < 1:
            return None, "no integer token count"
        return count, None
    except (httpx.RequestError, ValueError, AttributeError) as exc:
        return None, type(exc).__name__


def billed_prompt_tokens(config, model, usage):
    """Return the prompt tokens the provider billed, recovered from usage.cost.

    Featherless' usage.prompt_tokens disagrees with both its /tokenize count and
    its billing dashboard, while usage.cost matches the dashboard exactly. The
    billed count is (cost - completion price x completion tokens) / prompt
    price. It falls back to usage.prompt_tokens only when cost is absent (local
    mock with --omit-cost). It returns None when the implied count is not
    within COST_TOLERANCE_TOKENS of an integer, which means the configured
    prices no longer match the provider's prices.
    """
    usage = usage or {}
    if usage.get("cost") is None:
        count = usage.get("prompt_tokens")
        return count if type(count) is int else None
    try:
        rate = config["pricing_usd_per_token"][model]
        prompt = ((Decimal(str(usage["cost"])) - Decimal(rate["completion"]) * int(usage["completion_tokens"]))
                  / Decimal(rate["prompt"]))
    except (KeyError, TypeError, ValueError, InvalidOperation):
        return None
    nearest = prompt.to_integral_value()
    return int(nearest) if abs(prompt - nearest) <= COST_TOLERANCE_TOKENS else None


async def bos_probes(client, config, requests):
    models, matches = {}, {}
    rows, confirmations, notes = [], [], []
    stopped = asyncio.Event()
    for req in requests:
        models.setdefault(req["model"], req)
    for model, req in models.items():
        spec = config["configs"][req["config"]]
        tok = config_tokenizer(spec)
        target = tok(req["prompt"], add_special_tokens=True).input_ids
        native = tok(req["prompt"], add_special_tokens=False).input_ids
        candidates = BOS_ADJUSTMENTS if tok.bos_token else ("none",)
        tokenizer_choice = None
        for adjustment in candidates:
            count, error = await probe(client, req, spec, adjustment)
            result = ("matches HF pipeline count" if count == len(target) else
                      "matches unaugmented count" if count == len(native) else "different count")
            rows.append((model, adjustment, len(target), len(native), count or "—", error or result))
            if count == len(target):
                tokenizer_choice = adjustment
                break
        confirmation = {**req, "params": {**req["params"], "max_tokens": 1}}
        matches[model] = []
        for adjustment in candidates:
            record = await execute(client, config, confirmation, "completions", adjustment, stopped)
            billed = billed_prompt_tokens(config, model, record["usage"]) if succeeded(record) else None
            confirmations.append({**record, "bos_adjust": adjustment, "target_prompt_tokens": len(target),
                                  "billed_prompt_tokens": billed})
            if record["status_code"] in FATAL:
                return matches, rows, confirmations, notes, record["error"]
            if billed == len(target):
                matches[model].append(adjustment)
        if matches[model] and tokenizer_choice != matches[model][0]:
            evidence = f"`{tokenizer_choice}`" if tokenizer_choice is not None else "no matching variant"
            notes.append(f"{model}. Tokenize found {evidence}. The billed completion count takes precedence and confirms "
                         f"`{matches[model][0]}` as the first matching variant.")
    return matches, rows, confirmations, notes, None


def rate(number, total):
    return f"{number / total:.1%}" if total else "—"


def parse_stats(records):
    ok = [r for r in records if succeeded(r)]
    primary = sum(parse_primary(r["text"]) in LETTERS for r in ok)
    strict = sum(parse_strict(r["text"]) in LETTERS for r in ok)
    paper = [parse_paper_compat(r["text"], r["request_id"]) for r in ok]
    return (len(ok), rate(primary, len(ok)), rate(sum(a in LETTERS for a, _ in paper), len(ok)),
            rate(strict, len(ok)), sum(f for _, f in paper))


def write_report(config, local_mock, decisions, rows, confirmations, notes, requests, completions, chats):
    base = ROOT / "checks"
    status = "GO" if decisions["go"] else "NO-GO"
    title = "Task 05 mock pilot report" if local_mock else "Task 05 pilot report"
    lines = [f"# {title}", "", f"**{status}** · {'Local mock' if local_mock else 'Featherless'} · `{utc_now()}`", ""]
    skipped = [name for name in config["configs"] if name not in decisions["configs"]]
    lines.append(f"- Piloted configs: {', '.join(decisions['configs'])}."
                 + (f" Not piloted, so not covered by this decision: {', '.join(skipped)}." if skipped else ""))
    lines.extend(f"- {reason}" for reason in decisions["reasons"])
    lines.extend(f"- {note}" for note in notes)
    lines += ["", "## Tokenization probes", "",
              "The server's `/tokenize` returns a count only, so this compares counts, not token IDs.", "",
              "| Model | BOS adjustment | HF pipeline target | Local without added special tokens | Server count | Count comparison |",
              "| --- | --- | ---: | ---: | ---: | --- |"]
    for row in rows:
        lines.append(f"| {' | '.join(map(str, row))} |")
    lines += ["", "## Completion BOS confirmation", "",
              "Each candidate used the demo row-0 prompt with `max_tokens=1`. The decision uses the billed prompt count "
              "recovered from `usage.cost`; `usage.prompt_tokens` is shown for reference only because Featherless "
              "reports it inconsistently with its own tokenizer and billing.", "",
              "| Model | BOS adjustment | HF pipeline target | Billed prompt tokens | Reported `prompt_tokens` | Result |",
              "| --- | --- | ---: | ---: | ---: | --- |"]
    for record in confirmations:
        reported = (record["usage"] or {}).get("prompt_tokens", "—")
        billed = record.get("billed_prompt_tokens")
        target = record["target_prompt_tokens"]
        if record["error"]:
            result = record["error"]
        elif billed is None:
            result = "billed count not recoverable (check configured prices)"
        else:
            result = "match" if billed == target else "count differs"
        model = config["configs"][record["config"]]["model"]
        lines.append(f"| {model} | {record['bos_adjust']} | {target} | {billed if billed is not None else '—'} | "
                     f"{reported} | {result} |")
    lines += ["", "| Config | Confirmed BOS adjustment |", "| --- | --- |"]
    for name in config["configs"]:
        piloted = name in decisions["configs"]
        lines.append(f"| {name} | {decisions['bos_adjust'].get(name, '—') if piloted else 'not piloted'} |")
    lines += ["", "## Completion and chat checks", "",
              "Parser rates use successful responses and count A–F. Latency includes retries.", "",
              "| Config | Transport | Success / final | Primary | Paper-compatible | Strict | Paper fallbacks | Finish reasons | Mean latency (s) | Mean USD |",
              "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: | ---: |"]
    for name in decisions["configs"]:
        for transport, records in (("completions", completions), ("chat", chats)):
            subset = [r for r in records if r["config"] == name]
            if not subset:
                continue
            n, primary, paper, strict, fallback = parse_stats(subset)
            finishes = ", ".join(f"{key}={value}" for key, value in Counter(str(r["finish_reason"]) for r in subset).items())
            usd = decisions["measured_cost_per_request"].get(name) if transport == "completions" else (
                mean(r["cost_usd"] for r in subset if succeeded(r)) if n else None)
            cost = f"${usd:.8f}" if usd is not None else "—"
            lines.append(f"| {name} | {transport} | {n}/{len(subset)} | {primary} | {paper} | {strict} | "
                         f"{fallback} | {finishes} | {mean(r['latency_s'] for r in subset):.3f} | {cost} |")
    repeats = defaultdict(dict)
    for record in completions:
        if record["config"] == "mistral_greedy" and succeeded(record):
            repeats[record["condition"], record["respondent_id"]][record["sample_idx"]] = record["text"]
    pairs = [samples for samples in repeats.values() if 0 in samples and 1 in samples]
    equal = sum(pair[0] == pair[1] for pair in pairs)
    parsed_equal = sum(parse_primary(pair[0]) == parse_primary(pair[1]) for pair in pairs
                       if parse_primary(pair[0]) is not None and parse_primary(pair[1]) is not None)
    parsed_pairs = sum(all(parse_primary(pair[i]) is not None for i in (0, 1)) for pair in pairs)
    lines += ["", f"Mistral greedy repeat agreement was {equal}/{len(pairs)} by exact response text and "
              f"{parsed_equal}/{parsed_pairs} among pairs with two primary answers.", "",
              "## Per-request token counts and cost", "",
              "Chat counts provide a template diagnostic. The completion target includes special tokens added by the HF string pipeline.", "",
              "| Request | Transport | Billed prompt tokens | Reported `prompt_tokens` | Local target | Local without added special tokens | USD reported | USD estimated | Attempts |",
              "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for record in [*completions, *chats]:
        req = requests[record["request_id"]]
        billed = (record["usage"] or {}).get("cost")
        usage = record["usage"] or {}
        tokens = billed_prompt_tokens(config, req["model"], usage) if succeeded(record) else None
        estimate = estimated_cost(config, req)
        paid = f"${float(billed):.8f}" if billed is not None else "—"
        request_label = req["request_id"].replace("|", "\\|")
        lines.append(f"| {request_label} | {record['transport']} | {tokens if tokens is not None else '—'} | "
                     f"{usage.get('prompt_tokens', '—')} | "
                     f"{req['tokens_with_special']} | {req['tokens_without_special']} | {paid} | "
                     f"${estimate:.8f} | {record['attempts']} |")
    filename = "mock_pilot_report.md" if local_mock else "pilot_report.md"
    (base / filename).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    temporary = base / "pilot_decisions.tmp"
    temporary.write_text(json.dumps(decisions, indent=2) + "\n", encoding="utf-8", newline="\n")
    temporary.replace(base / "pilot_decisions.json")


async def pilot(config, base_url, selected):
    models = {name: config["configs"][name] for name in selected}
    overrides = {name: configured_bos_adjust(spec) for name, spec in models.items()}
    domain = config["provider"]["base_url"].rstrip("/")
    local_mock = bool(base_url and base_url.rstrip("/") != domain)
    options = config["pilot"]
    subset = list(select_requests(config, models, config["conditions"], options["completion_respondents"], max(options["samples"].values())))
    primary = [req for req in subset if req["sample_idx"] < options["samples"][req["config"]]]
    probe_requests = [req for req in primary if req["condition"] == "demo" and req["row_index"] == req["sample_idx"] == 0]
    raw = ROOT / "raw_pilot"
    concurrency = config["runner"]["concurrency"]
    completions, chats, reasons, adjustments = [], [], [], {}
    async with make_client(config, base_url) as client:
        matches, rows, confirmations, notes, fatal = await bos_probes(client, config, probe_requests)
        raw.mkdir(exist_ok=True)
        (raw / "bos_probes.jsonl").write_text("".join(map(json_line, confirmations)), encoding="utf-8", newline="\n")
        if not fatal:
            for model, variants in matches.items():
                if not variants:
                    reasons.append(f"{model}. No completion probe variant matched the HF pipeline prompt count.")
            for name, spec in models.items():
                variants = matches[spec["model"]]
                if not variants:
                    continue
                override = overrides[name]
                if override is not None and override not in variants:
                    reasons.append(f"{name}. The configured bos_adjust={override!r} failed completion confirmation.")
                    continue
                adjustments[name] = override or variants[0]
            eligible = [req for req in primary if req["config"] in adjustments]
            result = await dispatch(client, config, eligible, raw, "completions", adjustments, concurrency)
            completions, fatal = result["records"], result["fatal"]
        representatives = {req["model"]: req["config"] for req in reversed(probe_requests)}
        chat_requests = [req for req in primary if req["condition"] == "demo" and req["sample_idx"] == 0
                         and req["row_index"] < options["chat_respondents"] and req["config"] == representatives[req["model"]]
                         and req["config"] in adjustments]
        if not fatal:
            result = await dispatch(client, config, chat_requests, raw, "chat", adjustments, concurrency)
            chats, fatal = result["records"], result["fatal"]
    if fatal and fatal not in reasons:
        reasons.append(fatal)
    indexed = {req["request_id"]: req for req in primary}
    measured = {}
    for name in adjustments:
        outcomes = [r for r in completions if r["config"] == name]
        ok = [r for r in outcomes if succeeded(r)]
        expected = sum(req["config"] == name for req in primary)
        if len(ok) != expected:
            reasons.append(f"{name} — only {len(ok)}/{expected} required completions succeeded.")
        billed = [billed_prompt_tokens(config, models[name]["model"], r["usage"]) for r in ok]
        unrecoverable = sum(count is None for count in billed)
        mismatches = sum(count is not None and count != indexed[r["request_id"]]["tokens_with_special"]
                         for r, count in zip(ok, billed))
        if unrecoverable:
            reasons.append(f"{name} — {unrecoverable}/{len(ok)} billed prompt counts could not be recovered from usage.cost; "
                           "check pricing_usd_per_token in run_config.json against the provider's prices.")
        if mismatches:
            reasons.append(f"{name} — {mismatches}/{len(ok)} billed completion prompt counts differ from the original HF pipeline target.")
        if ok:
            measured[name] = mean(r["cost_usd"] for r in ok)
    go = not reasons and len(adjustments) == len(models)
    if go:
        reasons.append("One-token completion probes confirmed a BOS adjustment for every piloted config. All main pilot billed "
                       "prompt counts (from usage.cost) matched the HF pipeline targets.")
    decisions = {"go": go, "configs": list(models), "reasons": reasons, "bos_adjust": adjustments, "transport": "completions",
                 "measured_cost_per_request": measured, "local_mock": local_mock}
    write_report(config, local_mock, decisions, rows, confirmations, notes, indexed, completions, chats)
    print(f"{'GO' if go else 'NO-GO'} for {', '.join(models)}: {len(rows)} tokenize probes, {len(confirmations)} completion probes, "
          f"{len(completions)} main completion results, {len(chats)} chat results.")
    return int(not go)


def main():
    config = load_config()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url")
    parser.add_argument("--configs", choices=tuple(config["configs"]), nargs="+", default=list(config["configs"]),
                        help="Configs to pilot (default: all). The GO decision covers only these.")
    args = parser.parse_args()
    try:
        return asyncio.run(pilot(config, args.base_url, list(dict.fromkeys(args.configs))))
    except ValueError as exc:
        parser.exit(2, f"{exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
