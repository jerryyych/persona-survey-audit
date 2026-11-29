"""Run selected ATP2 requests and append final results under raw/<config>/.

Reads run_config.json, request JSONL, and the pilot's GO decision. A dry run
counts and prices the selection offline. An explicit loopback URL uses the
local mock without reading credentials. Successful request IDs are resumable.
"""

import argparse
import asyncio
from collections import deque
from decimal import Decimal, InvalidOperation
import ipaddress
import json
import os
import random
import time
from urllib.parse import urlsplit

from filelock import FileLock
import httpx

from estimate_cost import token_cost
from rerun_data import (
    ROOT, config_tokenizer, json_line, load_config, read_jsonl, sha256_text, succeeded, utc_now,
)

FATAL = {401: "401: bad API key", 402: "402: out of credits", 403: "403: gated-model access or account authorization denied"}
BOS_ADJUSTMENTS = ("none", "strip", "prepend")


def select_requests(config, configs, conditions, respondents=None, max_samples=None):
    for name in configs:
        spec = config["configs"][name]
        for req in read_jsonl(ROOT / "requests" / f"{name}.jsonl"):
            if req["condition"] not in conditions:
                continue
            if respondents is not None and req["row_index"] >= respondents:
                continue
            if max_samples is not None and req["sample_idx"] >= max_samples:
                continue
            if req["model"] != spec["model"] or req["params"] != spec["params"]:
                raise ValueError(f"Rebuild requests after changing {name}'s model or decoding parameters")
            yield req


def api_key(env_name):
    key = os.environ.get(env_name, "").strip()
    env_path = ROOT / ".env"
    if not key and env_path.is_file():
        for line in env_path.read_text(encoding="utf-8-sig").splitlines():
            name, sep, value = line.strip().removeprefix("export ").partition("=")
            if sep and name.strip() == env_name:
                key = value.strip().strip("\"'")
                break
    if not key:
        raise ValueError(f"Set {env_name} in the environment or workspace .env")
    return key


def make_client(config, override):
    provider = config["provider"]
    official = provider["base_url"].rstrip("/")
    base = (override or official).rstrip("/")
    headers = {}
    if base == official:
        headers["Authorization"] = f"Bearer {api_key(provider['api_key_env'])}"
    else:
        url = urlsplit(base)
        host = url.hostname or ""
        loopback = host == "localhost"
        if not loopback:
            try:
                loopback = ipaddress.ip_address(host).is_loopback
            except ValueError:
                pass
        if not loopback or url.scheme not in {"http", "https"} or url.username or url.query or url.fragment:
            raise ValueError("--base-url must refer to a local loopback mock")
        if not base.endswith("/v1"):
            base += "/v1"
    return httpx.AsyncClient(base_url=base + "/", headers=headers, trust_env=False,
                             timeout=config["runner"]["timeout_s"])


def configured_bos_adjust(spec):
    adjustment = spec["bos_adjust"]
    if adjustment is not None and adjustment not in BOS_ADJUSTMENTS:
        raise ValueError(f"Invalid bos_adjust for {spec['model']}: {adjustment!r}")
    if adjustment in ("strip", "prepend") and not config_tokenizer(spec).bos_token:
        raise ValueError(f"{spec['model']} has no BOS token; use bos_adjust='none'")
    return adjustment


def prompt_variant(req, spec, bos_adjust):
    prompt = req["prompt"]
    if bos_adjust == "none":
        return prompt
    bos = config_tokenizer(spec).bos_token
    if not bos or bos_adjust not in BOS_ADJUSTMENTS:
        raise ValueError(f"Cannot apply bos_adjust={bos_adjust!r} to {spec['model']}")
    return prompt.removeprefix(bos) if bos_adjust == "strip" else bos + prompt


def payload(req, spec, transport, bos_adjust):
    data = {"model": spec["model"], **req["params"]}
    if transport == "completions":
        prompt = prompt_variant(req, spec, bos_adjust)
        return "completions", {**data, "prompt": prompt, "stream": False}, sha256_text(prompt)
    messages = req["messages"]
    return "chat/completions", {**data, "messages": messages}, sha256_text(json_line(messages).removesuffix("\n"))


def priced_usage(config, model, usage):
    cost = usage.get("cost")
    if cost is not None:
        amount = Decimal(str(cost))
        if not amount.is_finite() or amount < 0:
            raise ValueError("Invalid usage.cost")
        return amount
    return token_cost(config["pricing_usd_per_token"], model, int(usage["prompt_tokens"]), int(usage["completion_tokens"]))


def estimated_cost(config, req, max_tokens=False):
    output = (req["params"]["max_tokens"] if max_tokens else
              min(req["params"]["max_tokens"], config["estimates"]["expected_completion_tokens"]))
    return token_cost(config["pricing_usd_per_token"], req["model"], req["tokens_with_special"], output)


async def execute(client, config, req, transport, bos_adjust, stopped):
    spec = config["configs"][req["config"]]
    endpoint, body, sent_hash = payload(req, spec, transport, bos_adjust)
    started_at, started_clock = utc_now(), time.monotonic()
    limits = config["runner"]
    for attempt in range(1, limits["max_attempts"] + 1):
        status, error, decoded = None, None, {}
        try:
            response = await client.post(endpoint, json=body)
            status = response.status_code
            retry = status == 429 or status >= 500
            if status in FATAL:
                stopped.set()
                error = FATAL[status]
            elif not response.is_success:
                error = f"HTTP {status}"
            else:
                try:
                    result = response.json()
                    choice = result["choices"][0]
                    text = choice["text"] if transport == "completions" else choice["message"]["content"]
                    if not isinstance(text, str):
                        raise ValueError("Missing response text")
                    usage = result["usage"]
                    cost = priced_usage(config, spec["model"], usage)
                    decoded = {"text": text, "finish_reason": choice.get("finish_reason"),
                               "usage": usage, "cost_usd": float(cost), "server_model": result.get("model"),
                               "response_id": result.get("id")}
                except (KeyError, IndexError, TypeError, AttributeError, ValueError, InvalidOperation):
                    error = "Invalid success response or token usage"
        except httpx.RequestError as exc:
            retry = isinstance(exc, (httpx.TimeoutException, httpx.NetworkError, httpx.RemoteProtocolError))
            error = type(exc).__name__
        if not retry or attempt == limits["max_attempts"] or stopped.is_set():
            break
        delay = limits["backoff_s"] * 2 ** (attempt - 1) * random.uniform(0.5, 1.5)
        try:
            await asyncio.wait_for(stopped.wait(), timeout=delay)
            break
        except TimeoutError:
            pass
    return {
        **{key: req[key] for key in ("request_id", "config", "condition", "respondent_id", "sample_idx")},
        "transport": transport, "prompt_sha256": req["prompt_sha256"], "sent_prompt_sha256": sent_hash,
        "params": req["params"], "status_code": status,
        **{key: decoded.get(key) for key in ("text", "finish_reason", "usage", "cost_usd", "server_model", "response_id")},
        "error": error, "attempts": attempt, "started_at": started_at, "ended_at": utc_now(),
        "latency_s": round(time.monotonic() - started_clock, 6),
    }


def append_result(raw_root, record):
    path = raw_root / record["config"] / f"{record['condition']}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab", buffering=0) as output:
        output.write(json_line(record).encode("utf-8"))


def prior_successes(config, raw_root):
    ids, cost = set(), Decimal(0)
    for path in sorted(raw_root.glob("*/*.jsonl")):
        for record in read_jsonl(path):
            if succeeded(record):
                ids.add(record["request_id"])
                model = config["configs"][record["config"]]["model"]
                cost += priced_usage(config, model, record["usage"])
    return ids, cost


async def dispatch(client, config, requests, raw_root, transport, adjustments, concurrency, *, budget=None, resume=False):
    prior, running = prior_successes(config, raw_root) if resume else (set(), Decimal(0))
    waiting = deque(req for req in requests if req["request_id"] not in prior)
    skipped = len(requests) - len(waiting)
    pending, finished = {}, []
    inflight = Decimal(0)
    failures = 0
    fatal = None
    stopped = asyncio.Event()
    start = time.monotonic()
    period = config["runner"]["progress_s"]
    next_progress = start + period
    while waiting or pending:
        while waiting and len(pending) < concurrency and not stopped.is_set():
            request = waiting[0]
            reserve = estimated_cost(config, request, max_tokens=True) if budget is not None else Decimal(0)
            if budget is not None and running + inflight + reserve >= budget:
                break
            waiting.popleft()
            task = asyncio.create_task(execute(client, config, request, transport, adjustments[request["config"]], stopped))
            pending[task] = reserve
            inflight += reserve
        if not pending:
            break
        done, _ = await asyncio.wait(pending, timeout=max(0, next_progress - time.monotonic()),
                                     return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            inflight -= pending.pop(task)
            record = task.result()
            append_result(raw_root, record)
            finished.append(record)
            if succeeded(record):
                model = config["configs"][record["config"]]["model"]
                running += priced_usage(config, model, record["usage"])
            else:
                failures += 1
                if record["status_code"] in FATAL and fatal is None:
                    fatal = record["error"]
        now = time.monotonic()
        if now >= next_progress:
            remaining = len(waiting) + len(pending)
            eta = f"{remaining * (now - start) / len(finished):.0f}s" if finished else "unknown"
            print(f"{skipped + len(finished):,}/{len(requests):,} done, {failures:,} failures, ${running:.6f}, ETA {eta}", flush=True)
            next_progress = now + period
    return {
        "records": finished, "failures": failures, "skipped": skipped, "remaining": len(waiting),
        "cost_usd": running, "fatal": fatal, "budget_stop": bool(waiting) and fatal is None,
    }


def load_pilot_decision():
    path = ROOT / "checks/pilot_decisions.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def piloted_configs(config, decision):
    """Configs covered by the pilot decision; older decisions without "configs" covered all."""
    return list(decision.get("configs", config["configs"]))


def bos_decisions(config, force, transport, base_url, selected):
    decision = load_pilot_decision()
    if not force:
        if decision.get("go") is not True:
            raise ValueError("Pilot GO required. Run scripts/pilot.py first or pass --force to bypass the pilot.")
        if decision.get("local_mock", False) != bool(base_url and base_url.rstrip("/") != config["provider"]["base_url"].rstrip("/")):
            raise ValueError("Run the pilot against the same provider or local mock before continuing")
        if decision.get("transport") != transport:
            raise ValueError("Selected transport differs from the pilot. Use --force for an explicit override.")
        uncovered = [name for name in selected if name not in piloted_configs(config, decision)]
        if uncovered:
            raise ValueError(f"The pilot GO does not cover {', '.join(uncovered)} (piloted: "
                             f"{', '.join(piloted_configs(config, decision))}). Re-run scripts/pilot.py --configs "
                             "with these configs, or leave them out of --configs.")
    adjustments = {}
    for name in selected:
        spec = config["configs"][name]
        configured = configured_bos_adjust(spec)
        confirmed = decision.get("bos_adjust", {}).get(name)
        if not force and (confirmed not in BOS_ADJUSTMENTS or configured not in (None, confirmed)):
            raise ValueError(f"Run the pilot to confirm the BOS adjustment for {name}")
        adjustments[name] = configured or (confirmed if confirmed in BOS_ADJUSTMENTS else "none")
    return adjustments


def positive_int(value):
    result = int(value)
    if result < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return result


def main():
    config = load_config()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--configs", choices=tuple(config["configs"]), nargs="+",
                        help="Configs to run (default: the configs covered by the pilot decision, or all configs "
                             "for --dry-run and --force)")
    parser.add_argument("--conditions", choices=config["conditions"], nargs="+", default=config["conditions"])
    parser.add_argument("--respondents", type=positive_int)
    parser.add_argument("--max-samples", type=positive_int)
    parser.add_argument("--concurrency", type=positive_int, default=config["runner"]["concurrency"])
    parser.add_argument("--budget-usd", type=Decimal, default=Decimal(str(config["budget_usd"])))
    parser.add_argument("--transport", choices=("completions", "chat"), default="completions")
    parser.add_argument("--base-url")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if not args.budget_usd.is_finite() or args.budget_usd <= 0:
        parser.error("--budget-usd must be a positive finite USD amount")
    if args.configs:
        selected = list(dict.fromkeys(args.configs))
    elif args.dry_run or args.force:
        selected = list(config["configs"])
    else:
        selected = piloted_configs(config, load_pilot_decision())
    print(f"Configs: {', '.join(selected)}")
    try:
        if not args.dry_run:
            adjustments = bos_decisions(config, args.force, args.transport, args.base_url, selected)
        requests = list(select_requests(config, selected, args.conditions, args.respondents, args.max_samples))
        if args.dry_run:
            cost = sum(estimated_cost(config, req) for req in requests)
            print(f"Dry run: {len(requests):,} requests, expected ${cost:.6f} using offline token prices.")
            return 0

        async def run():
            raw_root = ROOT / "raw"
            raw_root.mkdir(exist_ok=True)
            with FileLock(raw_root / ".run.lock", timeout=0):
                async with make_client(config, args.base_url) as client:
                    return await dispatch(client, config, requests, raw_root, args.transport, adjustments,
                                          args.concurrency, budget=args.budget_usd, resume=True)

        result = asyncio.run(run())
    except ValueError as exc:
        parser.exit(2, f"{exc}\n")
    print(f"{len(result['records']):,} new results, {result['skipped']:,} skipped, "
          f"{result['failures']:,} failures, {result['remaining']:,} unscheduled, ${result['cost_usd']:.6f} cumulative.")
    if result["fatal"]:
        print(f"Stopped: {result['fatal']}. Resolve the issue and rerun the same selection to resume.")
    if result["budget_stop"]:
        print("Budget stop. Increase --budget-usd and rerun the same selection to resume.")
    return int(bool(result["failures"] or result["remaining"] or result["fatal"]))


if __name__ == "__main__":
    raise SystemExit(main())
