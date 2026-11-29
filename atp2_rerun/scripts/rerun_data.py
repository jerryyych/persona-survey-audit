"""Read ATP2 run configuration and CSV/JSONL data, and load cached tokenizers.

Paths are rooted at the rerun workspace or its read-only upstream checkout.
Tokenizer loading is offline. Request building populates and verifies the cache.
"""

import hashlib
import json
from datetime import UTC, datetime
from functools import cache
from pathlib import Path

from check_provenance import PERSONA_SEPARATOR, read_rows

ROOT = Path(__file__).resolve().parents[1]


def load_config():
    return json.loads((ROOT / "scripts/run_config.json").read_text(encoding="utf-8"))


def dataset_path(config, dataset="atp2"):
    return ROOT / config["upstream"]["path"] / "datasets" / dataset / "data/human_test.csv"


def human_rows(config, dataset="atp2"):
    return read_rows(dataset_path(config, dataset))


def read_jsonl(path):
    with path.open(encoding="utf-8") as source:
        for line in source:
            yield json.loads(line)


def json_line(record):
    return json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"


def succeeded(record):
    status = record.get("status_code")
    return status is not None and 200 <= status < 300 and not record.get("error")


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def utc_now():
    return datetime.now(UTC).isoformat()


def tokenizer_path(repo, revision):
    return ROOT / ".hf_cache" / repo / revision


@cache
def tokenizer(repo, revision):
    from transformers import AutoTokenizer

    return AutoTokenizer.from_pretrained(tokenizer_path(repo, revision), local_files_only=True)


def config_tokenizer(spec):
    return tokenizer(spec["tokenizer_repo"], spec["tokenizer_revision"])
