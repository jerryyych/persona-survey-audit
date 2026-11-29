# Task 05: Fixes from Claude's review of Tasks 02–04

Follow [00_common.md](00_common.md). No paid or authenticated calls.

## 1. Unreadable request files (blocker)

Every file in `requests/` is unreadable to the normal `Administrator` account ("Access is denied", including for `icacls /reset` and `takeown`). Ten runner tests fail with `PermissionError` when run outside the sandbox. Cause: `build_requests.py` builds into a `tempfile.TemporaryDirectory()` (sandbox-private system TEMP) and then `Path.replace`s the files into `requests/`. The moved files keep the private ACL instead of inheriting the folder's ACL.

- Change `build_requests.py` so temporary build directories are created **inside `RERUN/`** (e.g. `RERUN/.build_tmp/`, removed afterwards). Apply the same rule to any other script that writes via system TEMP.
- Fix the ACLs on the existing files: run `icacls "requests\*" /reset` (and on the folder itself) from your side, or delete `requests/` and rebuild. If you rebuild, the new file sha256s must equal the current `requests/manifest.json` values. Report both sets.
- Run the same check from your side over every file under `RERUN/` except `.venv*` and `.hf_cache`, and reset any file whose ACL is not inherited from `RERUN/`.

## 2. BOS adjustment must support adding a BOS, not only stripping one

The target is the original HF sequence (`tokenizer(text, add_special_tokens=True)`, i.e. doubled BOS for Llama and Mistral). If the server does **not** add a BOS on `/v1/completions`, stripping cannot reach it. We would need to *prepend* one extra literal BOS string.

- Replace the boolean `strip_leading_bos` with `bos_adjust ∈ {"none", "strip", "prepend"}`, set per config in `run_config.json` (default `null`, meaning decided by the pilot) and in `pilot_decisions.json`. `prepend` adds `tokenizer.bos_token` once at the start of the rendered prompt. `strip` removes one leading literal BOS (only if present). Qwen has no BOS and stays `none`.
- Keep `sent_prompt_sha256` in raw records so the variant actually sent is auditable.

## 3. Pilot decision must not depend only on `/v1/tokenize`

The tokenize endpoint may treat special tokens differently from the completions path.

- Order of evidence: (a) `/v1/tokenize` probe as now, trying `none`, then `strip`, then `prepend`; (b) **always** confirm with the completions path. For each model, send the demo row-0 prompt under each candidate variant with `max_tokens: 1`, and pick the variant whose `usage.prompt_tokens` equals `len(target)`. If (a) and (b) disagree, (b) wins, and the report says so. If no variant matches under (b), the result is NO-GO for that model.
- The main pilot completions then run with the chosen variant, and the existing check (every `prompt_tokens == tokens_with_special`) stays as the final gate.
- Update the mock server so the dry run exercises all three server behaviours: adds BOS, does not add BOS, and tokenize differs from completions. Add tests for each.

## 4. Clean up mock artifacts

`checks/pilot_report.md` is still the **mock** pilot report saying GO, which would mislead the user. Move it to `checks/mock_pilot_report.md` (titled as mock), and make sure there is no `checks/pilot_report.md`, `checks/pilot_decisions.json`, `raw/`, `raw_pilot/` or `parsed/`. Remove `scripts/__pycache__` and `tests/__pycache__`.

## 5. Re-verify

Run the full test suite and the end-to-end mock dry run (all three BOS behaviours) again, then clean up as in Task 04. Update `checks/dry_run_report.md`, the cost estimate (if the pilot request count changed), and PROGRESS.md (log entry). Reply with test counts, ACL check results, sha256 comparison, and any spec conflicts.
