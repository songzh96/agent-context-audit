#!/usr/bin/env python3
"""Fast, zero-dependency inventory for agent-facing docs, rules, and skills.

Safely handles macOS iCloud SF_DATALESS files without triggering cloud downloads.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
from pathlib import Path

SF_DATALESS = 0x40000000

SKIP_DIRS = {
    ".git",
    "node_modules",
    "build",
    "dist",
    "out",
    ".next",
    ".nuxt",
    ".cache",
    "target",
    "vendor",
    "managed_components",
    "__pycache__",
    ".venv",
    "venv",
    ".pytest_cache",
    ".mypy_cache",
    ".tox",
    "coverage",
}

SPECIAL_ROOT_NAMES = {
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "COPILOT.md",
    "CONTRIBUTING.md",
    "README.md",
    "CHANGELOG.md",
}

LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
ARCHIVE_MARKERS = {"archive", "archived", "legacy", "deprecated", "old"}


def is_dataless(path: Path) -> bool:
    try:
        st = os.lstat(path)
    except OSError:
        return False
    flags = getattr(st, "st_flags", 0)
    return bool(flags & SF_DATALESS)


def is_agent_or_doc_file(rel: Path) -> bool:
    parts = rel.parts
    name = rel.name
    lower_name = name.lower()

    if name in SPECIAL_ROOT_NAMES or name == "SKILL.md":
        return True
    if lower_name.endswith(".mdc"):
        return True
    if any(p in {".agents", ".agent", ".cursor", ".claude", ".gemini", ".github"} for p in parts):
        return lower_name.endswith((".md", ".mdc", ".txt"))
    if lower_name.endswith(".md"):
        return True
    return False


def is_archived(rel: Path) -> bool:
    return any(p.lower() in ARCHIVE_MARKERS for p in rel.parts[:-1])


def find_broken_links(file_path: Path, repo_root: Path, text: str) -> list[str]:
    broken: list[str] = []
    # Strip fenced code blocks before scanning links
    cleaned_lines: list[str] = []
    in_fence = False
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if not in_fence:
            cleaned_lines.append(line)
    cleaned = "\n".join(cleaned_lines)

    for raw_target in LINK_RE.findall(cleaned):
        target = raw_target.strip()
        if not target or target.startswith(("#", "http://", "https://", "mailto:", "tel:", "data:", "file://", "conversation://")):
            continue
        # Remove optional title or angle brackets and fragment/query
        if target.startswith("<") and ">" in target:
            target = target[1 : target.index(">")]
        else:
            target = target.split()[0]
        target_no_frag = target.split("#", 1)[0].split("?", 1)[0]
        if not target_no_frag:
            continue
        candidate = (file_path.parent / target_no_frag).resolve()
        try:
            candidate.relative_to(repo_root.resolve())
        except ValueError:
            # Relative link escaping repo root
            if not candidate.exists():
                broken.append(target)
            continue
        if not candidate.exists():
            broken.append(target)
    return broken


def scan_repo(repo_root: Path) -> dict:
    repo_root = repo_root.resolve()
    records = []

    for dirpath, dirnames, filenames in os.walk(repo_root):
        dirnames[:] = sorted(
            d for d in dirnames
            if d not in SKIP_DIRS and not d.startswith("node_modules ")
        )
        cur_dir = Path(dirpath)
        for fname in sorted(filenames):
            fpath = cur_dir / fname
            rel = fpath.relative_to(repo_root)
            if not is_agent_or_doc_file(rel):
                continue

            try:
                st = os.lstat(fpath)
            except OSError as exc:
                records.append({
                    "path": rel.as_posix(),
                    "bytes": 0,
                    "lines": 0,
                    "archived": is_archived(rel),
                    "dataless": False,
                    "error": str(exc),
                    "broken_links": [],
                })
                continue

            if stat.S_ISLNK(st.st_mode):
                try:
                    st = os.stat(fpath)
                except OSError:
                    records.append({
                        "path": rel.as_posix(),
                        "bytes": 0,
                        "lines": 0,
                        "archived": is_archived(rel),
                        "dataless": False,
                        "error": "broken symlink",
                        "broken_links": [],
                    })
                    continue

            dataless = bool(getattr(st, "st_flags", 0) & SF_DATALESS)
            size = st.st_size
            lines = 0
            broken_links: list[str] = []
            err = None

            if not dataless:
                try:
                    content = fpath.read_text(encoding="utf-8", errors="replace")
                    lines = content.count("\n") + (1 if content and not content.endswith("\n") else 0)
                    broken_links = find_broken_links(fpath, repo_root, content)
                except OSError as exc:
                    err = str(exc)

            rec = {
                "path": rel.as_posix(),
                "bytes": size,
                "lines": lines,
                "archived": is_archived(rel),
                "dataless": dataless,
                "broken_links": broken_links,
            }
            if err:
                rec["error"] = err
            records.append(rec)

    active = [r for r in records if not r["archived"]]
    archived = [r for r in records if r["archived"]]

    return {
        "repo": str(repo_root),
        "summary": {
            "total_files": len(records),
            "total_bytes": sum(r["bytes"] for r in records),
            "active_files": len(active),
            "active_bytes": sum(r["bytes"] for r in active),
            "archived_files": len(archived),
            "archived_bytes": sum(r["bytes"] for r in archived),
            "dataless_files": sum(1 for r in records if r["dataless"]),
            "active_broken_links": sum(len(r["broken_links"]) for r in active),
        },
        "files": sorted(records, key=lambda r: (r["archived"], -r["bytes"], r["path"])),
    }


def print_markdown(report: dict) -> None:
    s = report["summary"]
    print(f"# Agent Context Inventory: `{report['repo']}`\n")
    print(
        f"- **Active**: {s['active_files']} files, {s['active_bytes']:,} B "
        f"({s['active_bytes'] / 1024:.1f} KB)"
    )
    print(
        f"- **Archived**: {s['archived_files']} files, {s['archived_bytes']:,} B "
        f"({s['archived_bytes'] / 1024:.1f} KB)"
    )
    print(f"- **Active broken links**: {s['active_broken_links']}")
    if s["dataless_files"]:
        print(f"- **WARNING (`SF_DATALESS` iCloud stubs skipped)**: {s['dataless_files']} files")
    print()
    print("| Scope | File | Bytes | Lines | Broken Links | Notes |")
    print("| :--- | :--- | ---: | ---: | ---: | :--- |")
    for r in report["files"]:
        scope = "archived" if r["archived"] else "active"
        notes = []
        if r["dataless"]:
            notes.append("SF_DATALESS")
        if r.get("error"):
            notes.append(f"ERR: {r['error']}")
        if r["broken_links"]:
            sample = ", ".join(r["broken_links"][:3])
            if len(r["broken_links"]) > 3:
                sample += f" (+{len(r['broken_links']) - 3})"
            notes.append(f"links: {sample}")
        print(
            f"| {scope} | `{r['path']}` | {r['bytes']:,} | {r['lines']} | "
            f"{len(r['broken_links'])} | {'; '.join(notes)} |"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Inventory agent-facing docs and rules.")
    parser.add_argument("repo", nargs="?", default=".", help="Repository root path")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    args = parser.parse_args()

    repo = Path(args.repo)
    if not repo.exists() or not repo.is_dir():
        print(f"Error: directory not found: {repo}", file=sys.stderr)
        return 2

    report = scan_repo(repo)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_markdown(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
