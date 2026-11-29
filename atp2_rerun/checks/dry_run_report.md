# Task 05 review fixes and mock dry run

2026-11-25 (America/Toronto). The request rebuild, 37 tests, and all three
loopback dry runs passed. All pilot and runner requests were unauthenticated
loopback traffic. The workspace ACL audit reached a protected pytest cache.

## Request ACLs and file hashes

Reset the ACLs on the `requests/` directory and its eight files. The first
rebuild showed that this Windows interpreter creates a private ACL on
`TemporaryDirectory` even inside the workspace. The builder now stages in a
regular workspace directory created with `Path.mkdir()`, where files
inherit workspace permissions before publication. Staging was removed after
the verified rebuild.

The rebuilt files passed `icacls /verify`. Their ACLs contain only inherited
access rules, including Administrators Full Control, Authenticated Users
Modify, and Users Read/Execute. The sandbox account opened every request file.
An interactive read as Administrator was outside the available session.

The final scan opened all 50 accessible files and checked inheritance on
those files and six subdirectories, excluding `.venv*` and `.hf_cache`.
`.pytest_cache` denied enumeration, ACL reads, `icacls /reset`, and
`takeown` to the sandbox account. Its contents remain unverified.

The builder passed all seven request checks for 32,742 requests. Every
published JSONL matched the original manifest. The manifest file itself
kept the same digest before and after the rebuild.

| File | Before SHA-256 | After SHA-256 |
| --- | --- | --- |
| `llama.jsonl` | `81186668e8485f642a8c19f57ea2c144b42996fcb9a71a085a9c8653017ddaef` | `81186668e8485f642a8c19f57ea2c144b42996fcb9a71a085a9c8653017ddaef` |
| `manifest.json` | `e447078b020f7483b14da35146e432c339262c9217c2111d3fadab7dc556ee63` | `e447078b020f7483b14da35146e432c339262c9217c2111d3fadab7dc556ee63` |
| `messages_demo.jsonl` | `720170a12b8dd0fe59b8590dfe85a0ffc5ee1e00257154b3137ae40b67ec187c` | `720170a12b8dd0fe59b8590dfe85a0ffc5ee1e00257154b3137ae40b67ec187c` |
| `messages_persona_matched.jsonl` | `f67cfa9242d285d74906164fb7bbdaff1c12778e3c057e53ef9a8af876be8dbf` | `f67cfa9242d285d74906164fb7bbdaff1c12778e3c057e53ef9a8af876be8dbf` |
| `messages_persona_released.jsonl` | `575d4647fefcab4c9f63e39871affeeaf82a1c20947fbb70a738b10b31ffd796` | `575d4647fefcab4c9f63e39871affeeaf82a1c20947fbb70a738b10b31ffd796` |
| `mistral_greedy.jsonl` | `3177cbc718ae26c3d9b74dbba284ba704046d6e1d2dd0a345aed07376c99722f` | `3177cbc718ae26c3d9b74dbba284ba704046d6e1d2dd0a345aed07376c99722f` |
| `mistral_t07.jsonl` | `8bf582dd59e2b9adc6cb54eaa3c9e89b7de7acc4be9fdf70c31a2a005c3ab808` | `8bf582dd59e2b9adc6cb54eaa3c9e89b7de7acc4be9fdf70c31a2a005c3ab808` |
| `qwen.jsonl` | `3902a613f0ef74a6388a896a2d26b2f869cdedff81dc3c190cfc78403fae54c4` | `3902a613f0ef74a6388a896a2d26b2f869cdedff81dc3c190cfc78403fae54c4` |

## Pilot and runner results

Qwen selected `none` in all three runs. Llama and the two Mistral configs
used the choices below. Their demo row-0 HF targets were 338 and 349 tokens.
Qwen's target was 323. Each run made seven completion confirmations with
`max_tokens=1`, and all 75 main completion prompt counts matched.

| Mock behavior | Tokenize probes | Tokenize choice for Llama/Mistral | Completion choice for Llama/Mistral | Pilot | Mock pilot cost | Committed before kill | Written on restart |
| --- | ---: | --- | --- | --- | ---: | ---: | ---: |
| Both endpoints add BOS | 3 | `none` | `none` | GO | $0.01419714 | 103 | 917 |
| Neither endpoint adds BOS | 7 | `prepend` | `prepend` | GO | $0.01423470 | 103 | 917 |
| Tokenize adds BOS and completions leaves it to the prompt | 3 | `none` | `prepend` | GO | $0.01423470 | 104 | 916 |

The disagreement run reported that completion usage took precedence. All six
chat diagnostics succeeded in each mode. The pilot retried four requests in
the first mode and one in each other mode. The new confirmations bring the
pilot to 88 generation requests before retries. [Cost estimate](cost_estimate.md)

Each 20-respondent run refused to start before the pilot, then resumed to
1,020 unique successes in 12 raw files. A third invocation skipped all
1,020. All final raw prompt counts and sent prompt SHA-256s matched the
selected variants. A 21-respondent invocation with a $0.0001 cap wrote zero
records and left 51 unscheduled. Prior mock cost was $0.148865 in the first
mode and $0.149060 in the other two.

Each run produced 51 sample CSVs with 20 rows and 41 columns, plus 153
summary rows. Checks covered respondent order, sent personas, raw text joins,
and parser category shares. Scoring the mock Qwen sample-0 matched/demo pair
gave `n=10`, MAEs of 0.7 and 1.9, and a difference of −1.2 in all three runs.

The separate offline estimate counted 32,742 requests at $4.794536 expected.
The test suite passed 19 parser, 14 runner/pilot, and four scoring tests. It
covered `strip` and the NO-GO cases for missing a matching confirmation
and for a main-pilot count mismatch.

Removed the mock raw data, parsed data, decisions, test bytecode, and
temporary verification files. The real pilot report path is clear. The
Task 04 pilot report is kept under its mock title and filename.
[Archived mock pilot report](mock_pilot_report.md)

## Spec conflicts

FIDELITY.md §4 and the Task 04 brief describe a two-variant
`strip_leading_bos` switch. Task 05 supersedes that procedure and retains
the same target sequence, including doubled BOS for Llama and Mistral.
[Fidelity spec](../FIDELITY.md) · [Task 04 brief](../codex_briefs/04_runner_pilot_cost.md)
`/v1/completions` provides a prompt token count. Token IDs for the evidence
comparison come from `/v1/tokenize`.

## Verification commands

The ACL repair and inspection ran in PowerShell from the workspace.

```powershell
icacls 'requests' /reset
icacls 'requests\*' /reset
icacls 'requests' /verify
icacls 'requests\*' /verify
icacls '.pytest_cache'
icacls '.pytest_cache' /reset
takeown /f '.pytest_cache'
```

The recursive audit used `Get-ChildItem -Force`, the Windows
`GetAccessControl()` and `GetAccessRules()` methods, and `File.OpenRead()`.
The before and after digests used `System.Security.Cryptography.SHA256`
over each request file.

Python ran from the existing virtual environment in Bash.

```bash
unset VIRTUAL_ENV
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1
.venv/Scripts/python.exe scripts/build_requests.py
.venv/Scripts/python.exe -m pytest -p no:cacheprovider --basetemp=.venv/pytest-task05
.venv/Scripts/python.exe scripts/run_requests.py --dry-run
```

The dry-run harness launched `scripts/mock_server.py --port 0 --delay-ms 30`
with `--server-adds-bos`, `--no-server-adds-bos`, and
`--no-server-adds-bos --tokenize-adds-bos` in order. Their loopback ports
were 64765, 49824, and 60055. The commands below ran for each URL. The
harness used a Python `runpy.run_path` launcher to identify the real worker
PID and terminated the marked runner after at least 96 results were written.

```bash
.venv/Scripts/python.exe -u scripts/run_requests.py --respondents 20 --base-url "$mock_url"  # pre-pilot gate
.venv/Scripts/python.exe -u scripts/pilot.py --base-url "$mock_url"
.venv/Scripts/python.exe -u scripts/run_requests.py --respondents 20 --base-url "$mock_url"  # interrupted
.venv/Scripts/python.exe -u scripts/run_requests.py --respondents 20 --base-url "$mock_url"  # resumed
.venv/Scripts/python.exe -u scripts/run_requests.py --respondents 20 --base-url "$mock_url"  # idempotence
.venv/Scripts/python.exe -u scripts/run_requests.py --respondents 21 --base-url "$mock_url" --budget-usd 0.0001
.venv/Scripts/python.exe -u scripts/parse_outputs.py
.venv/Scripts/python.exe -u scripts/score.py parsed/qwen/qwen/persona_matched/sample_0.csv parsed/qwen/qwen/demo/sample_0.csv
```
