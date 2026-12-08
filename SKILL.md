---
name: agent-context-audit
description: >-
  Audit agent-facing unstructured text in a repository (AGENTS.md, CLAUDE.md,
  GEMINI.md, Cursor rules, skills, and docs/*.md), replace enforceable prose
  rules with executable tests/lint/types, archive human-only docs out of active
  agent context, and optionally run a blinded A/B/C ablation study. Use when
  the user asks to audit/clean/slim AGENTS.md, rules, skills, or docs, turn
  markdown rules into code/CI checks, reduce agent token waste, clean up forked
  product docs, or verify which docs actually earn their context window.
---

# Agent Context Audit

Audit repository documentation and agent instructions so enforceable rules live in code/tests and active agent context stays lean, accurate, and high-signal.

## Core Principles (Empirically Validated)

1. **Executable checks beat prose**: Any invariant verifiable by tests, types, or linters drifts if left only in Markdown. Always codify first, verify green, then delete the prose.
2. **Distinguish Delete vs. Archive**: Never destroy valuable human documentation (`CHANGELOG`, hardware manuals, design history, validation logs) just to save agent tokens — move or decouple it from active agent context (`docs/archive/`).
3. **Target 3–8 KB of curated domain context, not 0 KB**: Full bloated docs waste tokens and mislead agents with stale/forked files; stripping all domain context forces agents to reverse-engineer product intent from code and spikes input token usage.
4. **Stage 1 by default; Stage 2 on demand**: Always run **Stage 1** first. Only run **Stage 2 (Blinded A/B/C Ablation)** when the user explicitly requests empirical proof or a bulky retained doc/skill (>4 KB) is genuinely disputed.

## Pre-Flight Safety

- Respect repository red lines (never flash hardware, erase NVS/databases, push/deploy, or modify sibling repos unless explicitly authorized).
- Edit the repository **directly in place on the current branch** by default. Do not create new git branches or scratch copies unless the user explicitly asks (or when running Stage 2 ablation), and leave any unrelated uncommitted changes untouched.
- On macOS repositories synced with iCloud Drive, avoid blind recursive reads/copies over `SF_DATALESS` cloud stubs; the inventory script skips dataless reads safely and flags them.

---

## Stage 1: Inventory → Codify → Slim/Archive (Default)

### Step 1: Inventory Active Agent-Facing Files

Run the zero-dependency inventory helper script [scripts/inventory_docs.py](./scripts/inventory_docs.py) from this skill's directory (typically `~/.agents/skills/agent-context-audit/scripts/inventory_docs.py`):

```bash
python3 <skill_dir>/scripts/inventory_docs.py <repo_root>
```

Record:
- Total active vs. archived file count and byte size.
- Broken relative Markdown links.
- Any `SF_DATALESS` files (if on macOS iCloud).

### Step 2: Code-Verified 4-Way Classification

Cross-check prose claims against real source code, schemas, build files, and tests (delegate broad read-only codebase scanning to a fast `research` subagent if the repo has many docs). Classify every file or major section into one of four buckets:

| Bucket | Criteria | Action |
| :--- | :--- | :--- |
| **A. Delete** | Wrong-product leftovers from forks, contradicted/obsolete rules, dead references, or verbatim restatements of code/types/JSON | Delete after confirming zero live code dependencies |
| **B. Codify → Delete** | Enforceable invariants: cross-file version/constant/capacity SSOT, feature/license gates, schema/i18n coverage, forbidden stale files, zero broken doc links | Implement as contract test / lint / type check **first**, verify it passes, then remove the prose |
| **C. Archive / Decouple** | Human-oriented or historical docs (changelogs, roadmaps, hardware guides, test logs, generated mirrors) | Move to `docs/archive/` (or mark human-only outside active agent auto-load) |
| **D. Keep & Compress** | Irreducible judgment calls, safety red lines, non-obvious product intent, workflow entrypoints, and architectural trade-offs | Keep concise, deduplicated, and consistent with code (**target ~3–8 KB total active agent docs**) |

> **Important**: Cross-checking docs against code frequently uncovers **real code bugs or config drift**. List every verified bug/contradiction explicitly in your report; do not silently rewrite docs to mask a broken implementation unless the user confirms the code is intended behavior.

### Step 3: Codify Mechanical Guards First

1. Add new contract tests, linters, or type checks to the repo's existing fast test suite (prefer zero-extra-dependency checks wired into the primary test runner).
2. High-ROI mechanical guards to look for:
   - **SSOT checks**: version numbers, capacity limits, route prefixes, and enum lists matching across firmware/backend/frontend/config files.
   - **Doc hygiene checks**: zero broken relative Markdown links in active docs; block wrong-product keywords/files in active `docs/`.
   - **Coverage blind spots**: existing tests that silently skip new subdirectories or require unavailable heavy dependencies.
3. Run the test suite and confirm all existing + new checks pass before deleting or rewriting prose.

### Step 4: Slim, Archive, and Fix Contradictions

1. Move Bucket C files to `docs/archive/` (preserving human history).
2. Remove Bucket A files and Bucket B codified prose.
3. Compress root `AGENTS.md` (and remaining Bucket D domain docs) to only:
   - Hard safety red lines
   - Non-obvious product intent & architecture invariants not captured by tests
   - Exact build/test entry commands and pointers to active docs
4. Fix any broken links or cross-document contradictions.

### Step 5: Verify & Report

1. Re-run the full repository test suite and confirm exit code `0`.
2. Re-run `inventory_docs.py <repo_root>` to capture exact After metrics.
3. Deliver a concise audit report containing:
   - **Before / After metrics**: active file count, active bytes (`-X%`), archived bytes, deleted bytes.
   - **Codified guards**: each new automated check and which file enforces it.
   - **Real bugs / doc-vs-code contradictions found** (with exact file/line links).
   - **Retained active docs**: why each remaining file earns its context window.

---

## Stage 2: Blinded A/B/C Ablation (Optional, On-Demand)

Only run Stage 2 if the user explicitly asks to empirically benchmark whether retained docs/skills improve agent output, or when a large retained instruction set (>4 KB) is disputed.

Read [references/stage2-ablation.md](./references/stage2-ablation.md) before starting Stage 2.
