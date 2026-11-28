#!/usr/bin/env python3
"""Scaffold isolated respondent rooms (profile.json + compiled prompt.md) for a run directory."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REQUIRED_BRIEF_KEYS = ("product_name", "product_offer")
REQUIRED_PROFILE_KEYS = ("id", "category", "folder", "public_profile", "private_scenario")
REQUIRED_PUBLIC_KEYS = ("name", "age", "occupation", "city")
UNRESOLVED_PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")


def fail(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def load_json(path: Path, label: str) -> object:
    if not path.exists():
        fail(f"{label} not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"Invalid JSON in {label} ({path}): {exc}")


def validate_inputs(brief: object, profiles: object) -> tuple[dict, list[dict]]:
    if not isinstance(brief, dict):
        fail("brief.json must be a JSON object.")
    missing_brief = [k for k in REQUIRED_BRIEF_KEYS if not str(brief.get(k, "")).strip()]
    if missing_brief:
        fail(f"brief.json missing required non-empty fields: {', '.join(missing_brief)}")

    if not isinstance(profiles, list) or not profiles:
        fail("profiles.json must be a non-empty JSON array.")

    seen_ids: set[str] = set()
    seen_folders: set[str] = set()
    for idx, profile in enumerate(profiles):
        if not isinstance(profile, dict):
            fail(f"Profile at index {idx} is not a JSON object.")
        missing = [k for k in REQUIRED_PROFILE_KEYS if k not in profile]
        if missing:
            fail(f"Profile index {idx} missing keys: {', '.join(missing)}")

        pid = str(profile["id"]).strip()
        folder = str(profile["folder"]).strip()
        if not pid or not folder:
            fail(f"Profile index {idx} has empty id or folder.")
        if "/" in folder or "\\" in folder or folder in (".", ".."):
            fail(f"Profile {pid} has unsafe folder name: {folder!r}")
        if pid in seen_ids:
            fail(f"Duplicate respondent id: {pid}")
        if folder in seen_folders:
            fail(f"Duplicate folder name: {folder}")
        seen_ids.add(pid)
        seen_folders.add(folder)

        pub = profile["public_profile"]
        if not isinstance(pub, dict):
            fail(f"Profile {pid}: public_profile must be a JSON object.")
        missing_pub = [k for k in REQUIRED_PUBLIC_KEYS if k not in pub]
        if missing_pub:
            fail(f"Profile {pid}: public_profile missing keys: {', '.join(missing_pub)}")

        if not isinstance(profile["private_scenario"], dict):
            fail(f"Profile {pid}: private_scenario must be a JSON object.")

    return brief, profiles


def render_prompt(template: str, brief: dict, profile: dict) -> str:
    pub = profile["public_profile"]
    unknown = str(brief.get("unknown_conditions", "")).strip() or (
        "Дополнительные условия не заданы. Все неуказанные характеристики продукта остаются неизвестными."
    )
    replacements = {
        "{{PRODUCT_NAME}}": str(brief["product_name"]).strip(),
        "{{PRODUCT_OFFER}}": str(brief["product_offer"]).strip(),
        "{{UNKNOWN_CONDITIONS}}": unknown,
        "{{PROFILE_JSON}}": json.dumps(profile, ensure_ascii=False, indent=2),
        "{{RESP_ID}}": str(profile["id"]),
        "{{NAME}}": str(pub["name"]),
        "{{AGE}}": str(pub["age"]),
        "{{OCCUPATION}}": str(pub["occupation"]),
        "{{CITY}}": str(pub["city"]),
        "{{CATEGORY}}": str(profile["category"]),
    }
    rendered = template
    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, value)

    leftovers = sorted(set(UNRESOLVED_PLACEHOLDER_RE.findall(rendered)))
    if leftovers:
        fail(f"Unresolved placeholders after rendering {profile['id']}: {', '.join(leftovers)}")
    return rendered


def main() -> None:
    default_template = Path(__file__).resolve().parent.parent / "references" / "subagent-master-prompt.md"
    parser = argparse.ArgumentParser(description="Scaffold isolated AJTBD respondent rooms.")
    parser.add_argument("--run-dir", required=True, help="Versioned run directory (e.g. runs/v1)")
    parser.add_argument("--brief", help="Path to brief.json (default: <run-dir>/brief.json)")
    parser.add_argument("--profiles", help="Path to profiles.json (default: <run-dir>/profiles.json)")
    parser.add_argument("--template", default=str(default_template), help="Path to master prompt template")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing prompt.md and profile.json")
    args = parser.parse_args()

    run_dir = Path(args.run_dir).resolve()
    brief_path = Path(args.brief).resolve() if args.brief else run_dir / "brief.json"
    profiles_path = Path(args.profiles).resolve() if args.profiles else run_dir / "profiles.json"
    template_path = Path(args.template).resolve()

    if not template_path.exists():
        fail(f"Master prompt template not found: {template_path}")

    brief, profiles = validate_inputs(
        load_json(brief_path, "brief.json"),
        load_json(profiles_path, "profiles.json"),
    )
    template_text = template_path.read_text(encoding="utf-8")

    run_dir.mkdir(parents=True, exist_ok=True)
    created = 0
    skipped = 0

    for profile in profiles:
        room_dir = run_dir / profile["folder"]
        room_dir.mkdir(parents=True, exist_ok=True)
        prof_file = room_dir / "profile.json"
        prompt_file = room_dir / "prompt.md"

        if prof_file.exists() and prompt_file.exists() and not args.overwrite:
            skipped += 1
            continue

        prof_file.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        prompt_file.write_text(render_prompt(template_text, brief, profile), encoding="utf-8")
        created += 1

    print(
        f"Scaffolded {len(profiles)} rooms in {run_dir} "
        f"(written: {created}, skipped existing: {skipped})."
    )


if __name__ == "__main__":
    main()
