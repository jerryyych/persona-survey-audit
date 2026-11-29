"""Build ATP2 messages, request JSONL, manifest, and byte-level check report.

Inputs are the configured upstream CSVs and Task 01 tokenizer blob inventory.
Missing tokenizer files are fetched with public GETs into .hf_cache/. All
request files are built twice in workspace staging directories before publication.
"""

from collections import Counter
from copy import deepcopy
import ast
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
from shutil import rmtree
from statistics import mean
import subprocess
from uuid import uuid4

from huggingface_hub import hf_hub_url
from huggingface_hub.file_download import http_get
from huggingface_hub.utils import build_hf_headers

from rerun_data import (
    PERSONA_SEPARATOR, ROOT, config_tokenizer, human_rows, json_line, load_config,
    read_jsonl, sha256_text, tokenizer_path, utc_now,
)

TOKENIZER_FILES = ("tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "tokenizer.model")
EXPECTED_ROWS = 642
EXPECTED_REQUESTS = 32_742


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(config):
    evidence = json.loads((ROOT / "checks/provenance_results.json").read_text(encoding="utf-8"))
    upstream = config["upstream"]
    path = (ROOT / upstream["path"]).resolve()
    head = subprocess.check_output(
        ["git", "-c", f"safe.directory={path.as_posix()}", "-C", str(path), "rev-parse", "HEAD"],
        text=True,
    ).strip()
    require(head == upstream["commit"] == evidence["upstream_commit"], "Upstream revision mismatch")
    official = {item["repo"]: item for item in evidence["checks"]["C1"]["models"].values()}
    mirror = evidence["checks"]["C2"]["exact_mirror"]
    records = {}
    for name, spec in config["configs"].items():
        repo, revision = spec["tokenizer_repo"], spec["tokenizer_revision"]
        model = official[spec["model"]]
        files = {key: model["files"][key]["git_blob_oid"] for key in TOKENIZER_FILES
                 if model["files"].get(key, {}).get("present")}
        if repo == model["repo"]:
            require(revision == model["revision"], f"Unaudited revision for {name}")
        else:
            require(repo == mirror["repo"] and revision == mirror["sha"]
                    and all(mirror["matches"].get(key) == oid for key, oid in files.items()),
                    f"Unaudited mirror for {name}")
        lfs_files = config["tokenizer_lfs_files"].get(revision, {})
        files.update({key: item["git_blob_oid"] for key, item in lfs_files.items()})
        records[name] = {"repo": repo, "revision": revision, "git_blob_oids": files, "lfs_files": lfs_files}
    return records


def download_tokenizers(records):
    for record in records.values():
        repo, revision, files = record["repo"], record["revision"], record["git_blob_oids"]
        folder = tokenizer_path(repo, revision)
        folder.mkdir(parents=True, exist_ok=True)
        for name, oid in files.items():
            path = folder / name
            lfs = record["lfs_files"].get(name)
            if not path.exists():
                temp = path.with_suffix(path.suffix + ".part")
                try:
                    with temp.open("wb") as target:
                        http_get(hf_hub_url(repo, name, revision=revision), target,
                                 headers=build_hf_headers(token=False))
                    verify_blob(temp, oid, lfs)
                    temp.replace(path)
                finally:
                    temp.unlink(missing_ok=True)
            verify_blob(path, oid, lfs)
        for name in set(TOKENIZER_FILES) - files.keys():
            require(not (folder / name).exists(), f"Unexpected unaudited tokenizer file: {folder / name}")


def verify_blob(path, expected, lfs):
    content = path.read_bytes()
    if lfs:
        require(len(content) == lfs["size"] and hashlib.sha256(content).hexdigest() == lfs["lfs_sha256"],
                f"Git LFS content mismatch: {path}")
        content = (f"version https://git-lfs.github.com/spec/v1\n"
                   f"oid sha256:{lfs['lfs_sha256']}\nsize {lfs['size']}").encode("ascii")
    git_header = f"blob {len(content)}\0".encode("ascii")
    require(hashlib.sha1(git_header + content).hexdigest() == expected, f"Git blob OID mismatch: {path}")


def build_messages(config):
    atp1, atp2 = human_rows(config, "atp1"), human_rows(config)
    personas = {row["id"]: row["persona_description"] for row in atp1}
    require(len(personas) == len(atp1), "Duplicate ATP1 IDs")
    records = {condition: [] for condition in config["conditions"]}
    persona_descriptions = [row["persona_description"] for row in atp2]
    for i, row in enumerate(atp2):
        demo = ast.literal_eval(row["prompt"])
        matched, released = deepcopy(demo), deepcopy(demo)
        matched[0]["content"] += PERSONA_SEPARATOR + personas[row["id"]]
        released[0]["content"] += f"\n\nAdditional profile information:\n{persona_descriptions[i]}"
        for condition, prompt, source_id in (
            ("demo", demo, None), ("persona_matched", matched, row["id"]),
            ("persona_released", released, atp1[i]["id"]),
        ):
            records[condition].append({
                "respondent_id": int(row["id"]), "row_index": i, "condition": condition,
                "messages": prompt, "persona_source_id": int(source_id) if source_id is not None else None,
            })
    return records


def sha256_file(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def write_requests(config, tokens, folder, created_at):
    messages = build_messages(config)
    for condition, records in messages.items():
        (folder / f"messages_{condition}.jsonl").write_text(
            "".join(map(json_line, records)), encoding="utf-8", newline="\n",
        )
    counts = {}
    for name, spec in config["configs"].items():
        tok = config_tokenizer(spec)
        counts[name] = Counter()
        with (folder / f"{name}.jsonl").open("w", encoding="utf-8", newline="\n") as output:
            for condition, records in messages.items():
                for row in records:
                    prompt = tok.apply_chat_template(row["messages"], tokenize=False, add_generation_prompt=True)
                    with_special = tok(prompt, add_special_tokens=True).input_ids
                    without_special = tok(prompt, add_special_tokens=False).input_ids
                    prefix = f"{name}|{condition}|{row['respondent_id']}"
                    for sample in range(spec["samples"]):
                        output.write(json_line({
                            "request_id": f"{prefix}|s{sample}", "config": name, "model": spec["model"],
                            "condition": condition, "respondent_id": row["respondent_id"],
                            "row_index": row["row_index"], "sample_idx": sample, "prompt": prompt,
                            "messages": row["messages"], "params": spec["params"],
                            "prompt_sha256": sha256_text(prompt), "tokens_with_special": len(with_special),
                            "tokens_without_special": len(without_special), "first_token_ids": with_special[:5],
                        }))
                        counts[name][condition] += 1
    pins = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
    packages = {line.split("==")[0]: version(line.split("==")[0]) for line in pins if "==" in line}
    manifest = {
        "created_at": created_at, "upstream_commit": config["upstream"]["commit"],
        "tokenizers": tokens, "package_versions": packages, "counts": counts,
        "total_requests": sum(sum(entry.values()) for entry in counts.values()),
        "sha256": {path.name: sha256_file(path) for path in sorted(folder.glob("*.jsonl"))},
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")


def check_messages(config, folder):
    atp1, atp2 = human_rows(config, "atp1"), human_rows(config)
    by_id = {row["id"]: row["persona_description"] for row in atp1}
    records = {c: list(read_jsonl(folder / f"messages_{c}.jsonl")) for c in config["conditions"]}
    require(all(len(rows) == len(atp2) == EXPECTED_ROWS for rows in records.values()), "Message row count differs")
    for i, row in enumerate(atp2):
        # Only execute an expression after confirming that it is a supported literal.
        expr = ast.parse(row["prompt"], mode="eval")
        ast.literal_eval(expr)
        released_demo = eval(compile(expr, "<ATP2 prompt literal>", "eval"), {"__builtins__": {}})
        expected = {
            "demo": (None, released_demo[0]["content"]),
            "persona_matched": (int(row["id"]), released_demo[0]["content"] + PERSONA_SEPARATOR + by_id[row["id"]]),
            "persona_released": (int(atp1[i]["id"]), released_demo[0]["content"] + PERSONA_SEPARATOR + row["persona_description"]),
        }
        require(row["persona_description"] == atp1[i]["persona_description"], f"Positional source changed at row {i}")
        for condition, (source_id, system) in expected.items():
            record = records[condition][i]
            prompt = [{**released_demo[0], "content": system}, released_demo[1]]
            require(record == {"condition": condition, "row_index": i, "respondent_id": int(row["id"]),
                               "messages": prompt, "persona_source_id": source_id},
                    f"Message check failed: {condition}, row {i}")
    return records


def check_requests(config, folder, messages):
    request_ids = set()
    stats, examples = [], {}
    for name, spec in config["configs"].items():
        tok = config_tokenizer(spec)
        requests = iter(read_jsonl(folder / f"{name}.jsonl"))
        for condition, records in messages.items():
            require(len({row["respondent_id"] for row in records}) == EXPECTED_ROWS, "Duplicate respondents")
            counts = []
            for row in records:
                rendered = tok.apply_chat_template(row["messages"], tokenize=False, add_generation_prompt=True)
                examples.setdefault(name, rendered)
                for sample in range(spec["samples"]):
                    req = next(requests)
                    request_id = f"{name}|{condition}|{row['respondent_id']}|s{sample}"
                    require(req["request_id"] == request_id and request_id not in request_ids, f"Invalid or duplicate {request_id}")
                    request_ids.add(request_id)
                    require(req["condition"] == condition and req["sample_idx"] == sample and req["config"] == name
                            and req["respondent_id"] == row["respondent_id"] and req["row_index"] == row["row_index"]
                            and req["model"] == spec["model"] and req["params"] == spec["params"]
                            and req["messages"] == row["messages"] and req["prompt"] == rendered
                            and req["prompt_sha256"] == sha256_text(rendered), f"Request round-trip failed: {request_id}")
                    counts.append(req["tokens_with_special"])
            maximum = max(counts)
            window = spec.get("context_window")
            require(window is None or maximum + spec["params"]["max_tokens"] <= window, f"Context exceeded: {name}/{condition}")
            stats.append(f"| {name} | {condition} | {len(counts):,} | {mean(counts):.2f} | {maximum} |")
        require(next(requests, None) is None, f"Extra requests in {name}")
    require(len(request_ids) == EXPECTED_REQUESTS, f"Expected {EXPECTED_REQUESTS:,} unique requests")
    return stats, examples


def main():
    config = load_config()
    tokens = inventory(config)
    download_tokenizers(tokens)
    destination = ROOT / "requests"
    old_manifest = destination / "manifest.json"
    created_at = utc_now()
    # Windows preserves ACLs on rename, and tempfile's 0700 directory can
    # have a private ACL even under ROOT. Use ordinary inherited permissions.
    staging = ROOT / f".build_tmp-{uuid4().hex}"
    staging.mkdir()
    try:
        first, second = staging / "first", staging / "second"
        first.mkdir()
        second.mkdir()
        write_requests(config, tokens, first, created_at)
        manifest = first / "manifest.json"
        current = json.loads(manifest.read_text(encoding="utf-8"))
        if old_manifest.exists():
            previous = json.loads(old_manifest.read_text(encoding="utf-8"))
            if {**current, "created_at": previous["created_at"]} == previous:
                created_at = previous["created_at"]
                manifest.write_bytes(old_manifest.read_bytes())
        checks = check_messages(config, first)
        stats, examples = check_requests(config, first, checks)
        write_requests(config, tokens, second, created_at)
        require({p.name: sha256_file(p) for p in first.iterdir()} ==
                {p.name: sha256_file(p) for p in second.iterdir()}, "Fresh-build hash mismatch")
        destination.mkdir(exist_ok=True)
        for path in first.iterdir():
            path.replace(destination / path.name)
    finally:
        rmtree(staging)
    lines = [
        "# Task 02 request build checks", "", "Pinned tokenizer Git blob OIDs verified against Task 01. "
        "Mistral's required `tokenizer.model` is verified against the pinned HF Git LFS pointer OID and "
        "content SHA-256 from Task 01's raw repository tree. C1 inventories the ordinary tokenizer blobs.", "",
        "1. **PASS** — All 642 demo messages equal the released `eval` results.",
        "2. **PASS** — All matched personas join by ID. User messages are identical across arms.",
        "3. **PASS** — Released system text matches the original row-positional operation byte for byte.",
        "4. **PASS** — 642 unique respondents per config and condition, with the expected samples and 32,742 unique requests.",
        "5. **PASS** — All rendered prompts round-trip and their UTF-8 SHA-256 hashes match.",
        "6. **PASS** — Every Mistral input plus 1,024 tokens fits within 4,096 tokens.",
        "7. **PASS** — Two fresh builds have identical file SHA-256 hashes, with one shared manifest creation timestamp.", "",
        "| Config | Condition | Requests | Mean input tokens | Max input tokens |",
        "| --- | --- | ---: | ---: | ---: |", *stats,
    ]
    for name, rendered in examples.items():
        lines.extend(["", f"## {name} first demo render", "", "```text", rendered, "```"])
    (ROOT / "checks/request_build_checks.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"PASS 7/7 checks. Built {EXPECTED_REQUESTS:,} requests.")


if __name__ == "__main__":
    main()
