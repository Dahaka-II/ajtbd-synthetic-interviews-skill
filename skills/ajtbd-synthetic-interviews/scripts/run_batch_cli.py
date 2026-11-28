#!/usr/bin/env python3
"""Resumable parallel batch runner for isolated synthetic AJTBD interviews via headless model CLIs."""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from validate_interviews import validate_report


def build_command(cmd_template: str, prompt_text: str, prompt_file: Path) -> list[str]:
    tokens = shlex.split(cmd_template)
    resolved: list[str] = []
    for tok in tokens:
        if tok == "{prompt_text}":
            resolved.append(prompt_text)
        elif "{prompt_text}" in tok:
            resolved.append(tok.replace("{prompt_text}", prompt_text))
        elif "{prompt_file}" in tok:
            resolved.append(tok.replace("{prompt_file}", str(prompt_file)))
        else:
            resolved.append(tok)
    return resolved


def run_one(
    run_dir: Path,
    profile: dict,
    cmd_template: str,
    use_stdin: bool,
    timeout: int,
    max_retries: int,
    min_bytes: int,
    min_mermaid: int,
) -> tuple[str, bool, str, int, float]:
    pid = profile["id"]
    room_dir = run_dir / profile["folder"]
    prompt_file = room_dir / "prompt.md"
    result_file = room_dir / "interview_result.md"

    ok, _, meta = validate_report(result_file, min_bytes=min_bytes, min_mermaid=min_mermaid)
    if ok:
        return pid, True, "Already valid", meta["bytes"], 0.0

    if not prompt_file.exists():
        return pid, False, f"Missing prompt file: {prompt_file}", 0, 0.0

    prompt_text = prompt_file.read_text(encoding="utf-8")
    cmd = build_command(cmd_template, prompt_text, prompt_file)

    last_err = "Unknown failure"
    for attempt in range(1, max_retries + 1):
        t0 = time.time()
        try:
            proc = subprocess.run(
                cmd,
                input=prompt_text if use_stdin else None,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=timeout,
            )
            elapsed = time.time() - t0
            if proc.returncode != 0:
                last_err = f"exit={proc.returncode}: {(proc.stderr or proc.stdout).strip()[:200]}"
                print(f"[{pid}] Attempt {attempt}/{max_retries} failed ({elapsed:.1f}s): {last_err}", flush=True)
                time.sleep(5)
                continue

            tmp_file = room_dir / "interview_result.tmp.md"
            tmp_file.write_text(proc.stdout or "", encoding="utf-8")
            valid, issues, out_meta = validate_report(
                tmp_file,
                min_bytes=min_bytes,
                min_mermaid=min_mermaid,
            )
            if valid:
                tmp_file.replace(result_file)
                return pid, True, f"Valid on attempt {attempt}", out_meta["bytes"], elapsed

            last_err = f"validation failed: {'; '.join(issues)}"
            print(f"[{pid}] Attempt {attempt}/{max_retries} incomplete ({elapsed:.1f}s): {last_err}", flush=True)
            tmp_file.unlink(missing_ok=True)
            time.sleep(5)
        except subprocess.TimeoutExpired:
            last_err = f"timed out after {timeout}s"
            print(f"[{pid}] Attempt {attempt}/{max_retries} {last_err}", flush=True)
            time.sleep(5)
        except OSError as exc:
            return pid, False, f"OS error running command: {exc}", 0, 0.0

    return pid, False, f"Exhausted retries ({last_err})", 0, 0.0


def main() -> None:
    parser = argparse.ArgumentParser(description="Run isolated AJTBD interviews in parallel via headless CLI.")
    parser.add_argument("--run-dir", required=True, help="Versioned run directory (e.g. runs/v1)")
    parser.add_argument(
        "--cmd-template",
        required=True,
        help="Headless CLI template. Use {prompt_text}, {prompt_file}, or pass --stdin.",
    )
    parser.add_argument("--stdin", action="store_true", help="Pass prompt.md contents via stdin")
    parser.add_argument("--workers", type=int, default=8, help="Parallel worker count (default: 8)")
    parser.add_argument("--timeout", type=int, default=420, help="Per-agent timeout in seconds (default: 420)")
    parser.add_argument("--retries", type=int, default=2, help="Attempts per respondent (default: 2)")
    parser.add_argument("--only", help="Comma-separated respondent IDs to run (useful for 1->2 pilot)")
    parser.add_argument("--min-bytes", type=int, default=15000, help="Minimum valid byte size (default: 15000)")
    parser.add_argument("--min-mermaid", type=int, default=3, help="Minimum mermaid blocks (default: 3)")
    args = parser.parse_args()

    if not args.stdin and "{prompt_text}" not in args.cmd_template and "{prompt_file}" not in args.cmd_template:
        print(
            "ERROR: --cmd-template must include {prompt_text} or {prompt_file}, or pass --stdin.",
            file=sys.stderr,
        )
        sys.exit(2)

    run_dir = Path(args.run_dir).resolve()
    profiles_path = run_dir / "profiles.json"
    progress_path = run_dir / "progress.json"

    if not profiles_path.exists():
        print(f"ERROR: profiles.json not found at {profiles_path}", file=sys.stderr)
        sys.exit(2)

    profiles = json.loads(profiles_path.read_text(encoding="utf-8"))
    filter_ids = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    targets = [p for p in profiles if filter_ids is None or p["id"] in filter_ids]
    if not targets:
        print("ERROR: no matching respondents to run.", file=sys.stderr)
        sys.exit(2)

    to_run = []
    already_valid = 0
    for p in targets:
        ok, _, _ = validate_report(
            run_dir / p["folder"] / "interview_result.md",
            min_bytes=args.min_bytes,
            min_mermaid=args.min_mermaid,
        )
        if ok:
            already_valid += 1
        else:
            to_run.append(p)

    total = len(targets)
    print(f"Targets: {total} | Already valid: {already_valid} | Remaining: {len(to_run)}", flush=True)
    if not to_run:
        print("All targeted interviews are already valid.")
        return

    t_start = time.time()
    completed = already_valid
    details: dict[str, dict] = {}
    lock = threading.Lock()

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futures = {
            pool.submit(
                run_one,
                run_dir,
                p,
                args.cmd_template,
                args.stdin,
                args.timeout,
                args.retries,
                args.min_bytes,
                args.min_mermaid,
            ): p["id"]
            for p in to_run
        }
        for fut in as_completed(futures):
            pid, ok, msg, size, dur = fut.result()
            with lock:
                details[pid] = {
                    "success": ok,
                    "msg": msg,
                    "bytes": size,
                    "duration_sec": round(dur, 1),
                }
                if ok:
                    completed += 1
                    print(f"[{completed:03d}/{total:03d}] {pid} OK ({dur:.1f}s, {size}B)", flush=True)
                else:
                    print(f"[FAIL] {pid}: {msg}", flush=True)

                progress_path.write_text(
                    json.dumps(
                        {
                            "total": total,
                            "completed": completed,
                            "remaining": total - completed,
                            "elapsed_sec": round(time.time() - t_start, 1),
                            "details": details,
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                    + "\n",
                    encoding="utf-8",
                )

    elapsed_total = time.time() - t_start
    print(f"Finished in {elapsed_total:.1f}s ({elapsed_total / 60:.1f}m): {completed}/{total} valid.")
    sys.exit(0 if completed == total else 1)


if __name__ == "__main__":
    main()
