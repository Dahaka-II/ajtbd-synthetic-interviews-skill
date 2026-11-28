# Runtime Setup (Pre-flight)

Run these checks before starting Step 2. If a required dependency is missing, stop and inform the user.

## 1. Check Python and `uv`

```bash
command -v uv >/dev/null 2>&1 && uv --version || echo "MISSING: uv"
python3 --version || echo "MISSING: python3"
```

- **Required:** `uv` (or Python 3.11+ standard library — all bundled scripts use stdlib only and require zero third-party packages).
- If `uv` is absent, install it (`https://docs.astral.sh/uv/`) or invoke scripts with `python3` if the user's environment allows it.

## 2. Detect available isolated subagent runner

Check which isolation runner is active in your workspace:

1. **Native subagent tool** (e.g., `invoke_subagent` / Claude Code `Agent` tool): verify it is enabled in this session. Spawn one subagent per `room` with instructions to read ONLY `runs/<run_id>/<folder>/prompt.md` and write ONLY `runs/<run_id>/<folder>/interview_result.md`.
2. **Thread orchestrator CLI** (e.g., `bb`):
   ```bash
   command -v bb >/dev/null 2>&1 && bb status
   ```
   Use child threads (`bb thread spawn --parent-self ...`) in controlled batches.
3. **Headless model CLI** (for `scripts/run_batch_cli.py`):
   ```bash
   for bin in agy claude codex; do
     command -v "$bin" >/dev/null 2>&1 && echo "AVAILABLE: $(command -v "$bin")"
   done
   ```

## 3. Smoke-test the chosen CLI before piloting

Run a 1-second smoke test before launching Step 4:

- **Antigravity CLI (`agy`):**
  ```bash
  agy --model gemini-3.8-flash-low --print "Reply with one word: OK"
  ```
  Batch template: `--cmd-template 'agy --model gemini-3.8-flash-medium --print {prompt_text}'`

- **Claude Code CLI (`claude`):**
  ```bash
  echo "Reply with one word: OK" | claude -p -
  ```
  Batch template (with `--stdin`): `--stdin --cmd-template 'claude -p -'`

- **Codex CLI (`codex`):**
  ```bash
  echo "Reply with one word: OK" | codex exec -
  ```
  Batch template (with `--stdin`): `--stdin --cmd-template 'codex exec -'`

## 4. Directory convention

Keep every iteration isolated in its own `run directory`:

```text
runs/
├── v1/
│   ├── brief.json
│   ├── profiles.json
│   ├── progress.json
│   ├── R001_bought/
│   │   ├── profile.json
│   │   ├── prompt.md
│   │   └── interview_result.md
│   └── ...
└── v2/   # created only if quotas or cohorts change
```
