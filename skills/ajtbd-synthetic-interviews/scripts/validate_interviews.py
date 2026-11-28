#!/usr/bin/env python3
"""Deterministic structural validator for synthetic AJTBD v3.3 interview reports."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_SECTIONS = tuple(f"8.{i}" for i in range(1, 9))
SECTION_PATTERNS = {
    sec: re.compile(rf"^#{{1,4}}\s*{re.escape(sec)}\b", re.MULTILINE)
    for sec in REQUIRED_SECTIONS
}
MERMAID_RE = re.compile(r"```mermaid\b", re.IGNORECASE)
DIALOGUE_Q_RE = re.compile(r"\bQ0?1\b")
DIALOGUE_A_RE = re.compile(r"\bA0?1\b")
BLOCK_ZH_RE = re.compile(r"Блок\s*Ж\b", re.IGNORECASE)


def validate_report(
    report_path: Path,
    min_bytes: int = 15000,
    min_mermaid: int = 3,
) -> tuple[bool, list[str], dict]:
    """Validate a single interview_result.md file against the 8.1-8.8 contract."""
    issues: list[str] = []
    meta = {
        "exists": report_path.exists(),
        "bytes": 0,
        "missing_sections": [],
        "mermaid_blocks": 0,
        "has_dialogue": False,
        "has_block_zh": False,
    }

    if not report_path.exists():
        return False, ["missing interview_result.md"], meta

    raw = report_path.read_bytes()
    meta["bytes"] = len(raw)
    if len(raw) < min_bytes:
        issues.append(f"size {len(raw)}B < {min_bytes}B")

    text = raw.decode("utf-8", errors="replace")

    missing_sections = [sec for sec, pat in SECTION_PATTERNS.items() if not pat.search(text)]
    meta["missing_sections"] = missing_sections
    if missing_sections:
        issues.append(f"missing sections: {', '.join(missing_sections)}")

    mermaid_count = len(MERMAID_RE.findall(text))
    meta["mermaid_blocks"] = mermaid_count
    if mermaid_count < min_mermaid:
        issues.append(f"mermaid blocks {mermaid_count} < {min_mermaid}")

    has_dialogue = bool(DIALOGUE_Q_RE.search(text) and DIALOGUE_A_RE.search(text))
    meta["has_dialogue"] = has_dialogue
    if not has_dialogue:
        issues.append("missing Q01/A01 dialogue markers")

    has_block_zh = bool(BLOCK_ZH_RE.search(text))
    meta["has_block_zh"] = has_block_zh
    if not has_block_zh:
        issues.append("missing Block Ж (offer test section)")

    return len(issues) == 0, issues, meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate synthetic AJTBD interview reports.")
    parser.add_argument("--run-dir", required=True, help="Versioned run directory containing profiles.json")
    parser.add_argument("--profiles", help="Path to profiles.json (default: <run-dir>/profiles.json)")
    parser.add_argument("--only", help="Comma-separated respondent IDs to check (e.g. R001,R002,R003)")
    parser.add_argument("--min-bytes", type=int, default=15000, help="Minimum byte size per report (default: 15000)")
    parser.add_argument("--min-mermaid", type=int, default=3, help="Minimum mermaid blocks per report (default: 3)")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON summary")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    profiles_path = Path(args.profiles).resolve() if args.profiles else run_dir / "profiles.json"

    if not profiles_path.exists():
        print(f"ERROR: profiles.json not found at {profiles_path}", file=sys.stderr)
        sys.exit(2)

    profiles = json.loads(profiles_path.read_text(encoding="utf-8"))
    expected_folders = {p["folder"] for p in profiles}

    stale_folders = sorted(
        d.name
        for d in run_dir.iterdir()
        if d.is_dir() and re.match(r"^R\d+", d.name) and d.name not in expected_folders
    )

    filter_ids = (
        {x.strip() for x in args.only.split(",") if x.strip()}
        if args.only
        else None
    )
    target_profiles = [p for p in profiles if filter_ids is None or p["id"] in filter_ids]
    if filter_ids is not None and not target_profiles:
        print(f"ERROR: none of --only IDs matched profiles.json: {sorted(filter_ids)}", file=sys.stderr)
        sys.exit(2)

    passed = 0
    failed_items = []
    sizes = []

    for profile in target_profiles:
        report_path = run_dir / profile["folder"] / "interview_result.md"
        ok, issues, meta = validate_report(
            report_path,
            min_bytes=args.min_bytes,
            min_mermaid=args.min_mermaid,
        )
        if ok:
            passed += 1
            sizes.append(meta["bytes"])
        else:
            failed_items.append({
                "id": profile["id"],
                "folder": profile["folder"],
                "issues": issues,
                "meta": meta,
            })

    summary = {
        "run_dir": str(run_dir),
        "checked": len(target_profiles),
        "passed": passed,
        "failed": len(failed_items),
        "avg_bytes": round(sum(sizes) / len(sizes)) if sizes else 0,
        "stale_folders": stale_folders,
        "failures": failed_items,
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"Validation summary for {run_dir}: {passed}/{len(target_profiles)} PASSED (avg {summary['avg_bytes']} bytes)")
        if stale_folders:
            print(
                f"WARNING: {len(stale_folders)} stale R* folder(s) not in profiles.json: "
                f"{', '.join(stale_folders[:10])}" + (" ..." if len(stale_folders) > 10 else "")
            )
        for item in failed_items:
            print(f"  [FAIL] {item['id']} ({item['folder']}): {'; '.join(item['issues'])}")

    sys.exit(0 if not failed_items else 1)


if __name__ == "__main__":
    main()
