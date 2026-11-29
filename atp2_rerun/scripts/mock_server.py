"""Serve local mock tokenization and OpenAI completions for the ATP2 workflow.

Uses pinned local tokenizers and run_config.json pricing. Prints the loopback
base URL on startup. Fault and delay flags support repeatable integration tests.
"""

import argparse
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from threading import Lock
import time

from estimate_cost import token_cost
from rerun_data import config_tokenizer, json_line, load_config, sha256_text


class MockServer(ThreadingHTTPServer):
    request_queue_size = 64

    def __init__(self, args, config):
        self.options = args
        self.config = config
        self.models = {spec["model"]: config_tokenizer(spec) for spec in config["configs"].values()}
        self.counts = Counter()
        self.counter_lock = Lock()
        super().__init__(("127.0.0.1", args.port), MockHandler)

    def completion(self, endpoint, body):
        model = body["model"]
        tok = self.models[model]
        chat = endpoint.endswith("/chat/completions")
        if chat:
            ids = tok.apply_chat_template(body["messages"], tokenize=True, add_generation_prompt=True)
        else:
            ids = tok(body["prompt"], add_special_tokens=self.options.server_adds_bos).input_ids
        key = sha256_text(endpoint + json.dumps(body, sort_keys=True))
        variety = int(key[:8], 16)
        with self.counter_lock:
            self.counts[key] += 1
            attempt = self.counts[key]
        if self.options.delay_ms:
            time.sleep(self.options.delay_ms / 1000)
        if self.options.status_code:
            return self.options.status_code, {"error": "forced mock status"}
        if self.options.retry_first and attempt <= self.options.retry_first:
            return (429 if attempt % 2 else 500), {"error": "mock transient"}
        if self.options.transients and attempt == 1 and variety % 29 == 0:
            return (429 if variety % 2 else 500), {"error": "mock transient"}
        output = "ABCD"[variety % 4]
        if variety % 31 == 0:
            output = "I considered Good, but eventually I decided that Only fair best reflects my view."
        elif variety % 19 == 0:
            output = "Poor"
        elif variety % 13 == 0:
            output = "E" if variety % 2 else "F"
        elif variety % 11 == 0:
            output = "(D)"
        output_ids = tok(output, add_special_tokens=False).input_ids
        max_tokens = body["max_tokens"]
        if len(output_ids) > max_tokens:
            output_ids = output_ids[:max_tokens]
            output, finish = tok.decode(output_ids), "length"
        else:
            finish = "stop"
        prompt_tokens, completion_tokens = len(ids), max(1, len(output_ids))
        reported = prompt_tokens + self.options.prompt_tokens_offset
        usage = {"prompt_tokens": reported, "completion_tokens": completion_tokens,
                 "total_tokens": reported + completion_tokens}
        if not self.options.omit_cost:
            usage["cost"] = float(token_cost(self.config["pricing_usd_per_token"], model, prompt_tokens, completion_tokens))
        choice = {"message": {"role": "assistant", "content": output}} if chat else {"text": output}
        return 200, {"id": f"mock-{key[:16]}-{attempt}", "model": model,
                     "choices": [{**choice, "finish_reason": finish}], "usage": usage}


class MockHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_json(self, status, data):
        message = json_line(data).encode("utf-8")
        try:
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(message)))
            self.end_headers()
            self.wfile.write(message)
        except (ConnectionError, OSError):
            pass

    def do_POST(self):
        if self.headers.get("Authorization") is not None:
            self.send_json(400, {"error": "The local mock accepts unauthenticated requests only"})
            return
        try:
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/v1/tokenize":
                tok = self.server.models[body["model"]]
                adds_bos = self.server.options.tokenize_adds_bos
                if adds_bos is None:
                    adds_bos = self.server.options.server_adds_bos
                tokens = tok(body["text"], add_special_tokens=adds_bos).input_ids
                self.send_json(200, {"count": len(tokens), "tokens": tokens})
            elif self.path in {"/v1/completions", "/v1/chat/completions"}:
                self.send_json(*self.server.completion(self.path, body))
            else:
                self.send_json(404, {"error": "unknown route"})
        except (KeyError, TypeError, ValueError):
            self.send_json(400, {"error": "invalid mock request"})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--server-adds-bos", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--tokenize-adds-bos", action=argparse.BooleanOptionalAction, default=None,
                        help="Override BOS behavior on /tokenize only")
    parser.add_argument("--transients", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--retry-first", type=int, default=0)
    parser.add_argument("--status-code", type=int)
    parser.add_argument("--delay-ms", type=int, default=0)
    parser.add_argument("--omit-cost", action="store_true")
    parser.add_argument("--prompt-tokens-offset", type=int, default=0,
                        help="Misreport usage.prompt_tokens by this amount while billing the true count, as Featherless does")
    args = parser.parse_args()
    with MockServer(args, load_config()) as server:
        print(f"http://127.0.0.1:{server.server_port}/v1", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
