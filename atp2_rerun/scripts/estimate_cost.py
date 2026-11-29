"""Price the request files using unauthenticated Featherless model GETs.

Writes checks/cost_estimate.md using the local HF pipeline input token counts.
The runner also imports the offline token-price calculation from this module.
"""

from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from decimal import Decimal
import math

import httpx

from rerun_data import ROOT, load_config, read_jsonl, utc_now


def token_cost(prices, model, prompt_tokens, completion_tokens):
    rate = prices[model]
    return Decimal(rate["prompt"]) * prompt_tokens + Decimal(rate["completion"]) * completion_tokens


def live_prices(config):
    base = config["provider"]["base_url"].rstrip("/")
    models = list(dict.fromkeys(spec["model"] for spec in config["configs"].values()))
    with httpx.Client(trust_env=False, timeout=25) as client, ThreadPoolExecutor() as pool:
        def fetch(model):
            response = client.get(f"{base}/models/{model}")
            response.raise_for_status()
            pricing = response.json()["pricing"]
            return model, {key: str(Decimal(str(pricing[key]))) for key in ("prompt", "completion")}

        return dict(pool.map(fetch, models))


def estimate(config, prices):
    options = config["estimates"]
    expected = options["expected_completion_tokens"]
    tail = Decimal(options["pessimistic_ceiling_share"])
    by_condition, by_config = {}, {}
    for name, spec in config["configs"].items():
        counts, tokens = Counter(), Counter()
        for req in read_jsonl(ROOT / "requests" / f"{name}.jsonl"):
            counts[req["condition"]] += 1
            tokens[req["condition"]] += req["tokens_with_special"]
        by_condition[name] = [(condition, counts[condition], tokens[condition]) for condition in config["conditions"]]
        n, inputs = counts.total(), tokens.total()
        ceiling = spec["params"]["max_tokens"]
        tail_n = math.ceil(n * tail)
        outputs = (n * expected, (n - tail_n) * expected + tail_n * ceiling, n * ceiling)
        costs = tuple(token_cost(prices, spec["model"], inputs, output) for output in outputs)
        by_config[name] = (n, inputs, *outputs, *costs)
    return by_condition, by_config


def main():
    config = load_config()
    prices = live_prices(config)
    fetched_at = utc_now()
    breakdown, totals = estimate(config, prices)
    overall = tuple(map(sum, zip(*totals.values())))
    options = config["estimates"]
    increment = Decimal(options["top_up_increment_usd"])
    top_up = increment * math.ceil(overall[-2] * Decimal(options["top_up_multiplier"]) / increment)
    cap = Decimal(str(config["budget_usd"]))
    lines = [
        "# Task 04 Featherless cost estimate", "",
        f"Public, unauthenticated model prices fetched at `{fetched_at}`. Prices are USD per million tokens in the first table.",
        "Prompt counts use `tokens_with_special` from every request, including both co-primary Mistral configurations.", "",
        "| Model | Prompt $/M | Completion $/M |", "| --- | ---: | ---: |",
    ]
    for model, rates in prices.items():
        url = f"{config['provider']['base_url']}/models/{model}"
        lines.append(f"| [{model}]({url}) | {Decimal(rates['prompt']) * 1_000_000:.2f} | {Decimal(rates['completion']) * 1_000_000:.2f} |")
    lines += [
        "", "| Config | Requests | Input tokens | Expected output tokens | Pessimistic output tokens | Ceiling output tokens | Expected USD | Pessimistic USD | Ceiling USD |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, row in [*totals.items(), ("**Total**", overall)]:
        integers = " | ".join(f"{value:,}" for value in row[:5])
        costs = " | ".join(f"${value:.4f}" for value in row[5:])
        lines.append(f"| {name} | {integers} | {costs} |")
    lines += [
        "", f"Expected uses {options['expected_completion_tokens']} completion tokens per response. "
        f"Pessimistic assigns the full cap to {Decimal(options['pessimistic_ceiling_share']):.0%} of responses "
        "(rounded up within each config) and the expected length to the rest. The absolute ceiling uses the cap for every response.",
        "", f"Recommend a **${top_up:.0f} top-up** and the configured **${cap:.2f} full-run budget cap**. "
        f"The top-up rounds {options['top_up_multiplier']} times the pessimistic estimate up to the next ${increment:.0f} multiple.",
        "", "## Input tokens by condition", "", "| Config | Condition | Requests | Input tokens |",
        "| --- | --- | ---: | ---: |",
    ]
    for name, rows in breakdown.items():
        for condition, n, tokens in rows:
            lines.append(f"| {name} | {condition} | {n:,} | {tokens:,} |")
    configured = config["pricing_usd_per_token"]
    if any(Decimal(rate) != Decimal(configured[model][key])
           for model, rates in prices.items() for key, rate in rates.items()):
        lines += ["", "Live prices differ from the runner's offline price table in `scripts/run_config.json`."]
    (ROOT / "checks/cost_estimate.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"{overall[0]:,} requests. Expected ${overall[-3]:.4f}; pessimistic ${overall[-2]:.4f}; ceiling ${overall[-1]:.4f}.")


if __name__ == "__main__":
    main()
