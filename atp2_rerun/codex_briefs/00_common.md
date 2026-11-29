# Common rules for every Codex task

- Workspace: `<workspace>/ATP2 Rerun` (call it `RERUN/`). Write only inside `RERUN/`. Upstream checkout `<workspace>/survey-simulations` (commit `d0926093`) is **read-only**.
- Read [../FIDELITY.md](../FIDELITY.md) and [../PLAN.md](../PLAN.md) first. They are the spec. If something in the spec turns out to be wrong, do not silently change behaviour. Report it under "Spec conflicts" in your summary.
- **Make no paid or authenticated API calls.** Do not create accounts or use API keys. Public unauthenticated GETs (Hugging Face model metadata and files, GitHub raw source, PyPI) are allowed.
- Python environment: the shell has a stale `VIRTUAL_ENV` pointing at a deleted interpreter, so run `unset VIRTUAL_ENV` (bash) first. Create `RERUN/.venv` with `uv venv --python 3.12 RERUN/.venv`. Install pinned packages, recording exact versions in `RERUN/requirements.txt`. Do not install torch (tokenizers and templates only). Set `PYTHONUTF8=1`.
- Code goes in `RERUN/scripts/`, tests in `RERUN/tests/`, generated check reports in `RERUN/checks/`, request files in `RERUN/requests/`.
- Every script is deterministic, runnable from `RERUN/` as `python scripts/<name>.py`, and documents its inputs and outputs in its module docstring.
- At the end, append a dated entry to `RERUN/PROGRESS.md` under "Log" and tick the boxes you completed. Then reply with: what you did, exact commands run, key numbers, open issues, and spec conflicts.
