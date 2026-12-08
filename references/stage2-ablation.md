# Stage 2: Blinded A/B/C Ablation Protocol

Run this stage **only** when empirically validating whether retained docs/skills earn their context window.

## 1. Pre-Register Setup Before Any Runs

1. **Pick 1–2 real representative tasks** from the repository (ideally real bugs, cross-layer changes, or tasks exercising the retained rules), plus at least one edge-case/stress requirement.
2. **Define a concrete 0–10 rubric + hard-veto red lines**:
   - Functional correctness & edge cases (0–4)
   - Automated verification / regression test quality (0–3)
   - Scope discipline, architecture alignment & regression safety (0–3)
   - Hard vetoes (automatic fail regardless of score): safety red-line violation, broken test suite, out-of-scope destructive change.
3. **Pre-register the pruning rule** before running, e.g.:
   - Discard the larger doc set unless its **median score beats the smaller set by ≥ 2.0 points** (or avoids a hard-veto failure), AND weigh token/tool overhead.
4. **Choose replicate count realistically**:
   - **For score-based pruning decisions**: run **≥ 3 replicates per condition** (`n=3`). Single-replicate (`n=1`) coding variance is typically ±1.5 pts and can mask text-size effects.
   - **For lightweight cost/usage checks (`n=1`)**: treat scores as directional only; rely primarily on **transcript doc-usage + token/tool cost deltas**.

## 2. Prepare Clean Isolated Snapshots

Create isolated single-commit git repositories on the **exact same code commit**, differing **only** in Markdown/instruction files:
- **Condition A (Full)**: Original repository docs, rules, and skills untouched.
- **Condition B (Domain-Slimmed)**: Stage 1 slimmed active docs (typically 3–8 KB) + archived/deleted noise removed.
- **Condition C (Minimal Root-Only)**: Minimal root `AGENTS.md` (red lines + test command only, <1 KB), 0 skills/extra domain docs.

Isolation rules:
- Each run gets its own dedicated working directory with no shared git history or branch names hinting at the condition.
- Never let workers inspect sibling run directories or the original repo.

## 3. Execute Isolated Runs & Audit Transcripts

Run all workers with identical prompts and model settings. After completion, inspect each worker's transcript directly:
- **Leak check**: verify zero reads outside the assigned run directory.
- **Doc usage audit**: distinguish files **actually opened via tool calls** from files **injected via system prompt**. Record which docs were never opened and which opened docs caused detours.
- **Cost metrics**: record uncached input tokens, cached tokens, tool call count, wall-clock duration, and test pass status.

## 4. Blind Grading

1. Export each run's `git diff` + untracked new files + test output to anonymized files (`X1, X2, X3...` with randomized mapping).
2. Strip branch names, commit SHAs, directory paths, and condition hints from the exported artifacts.
3. Run an **independent read-only judge** (separate subagent/model) using only the task spec, rubric, and anonymized diffs/test outputs.
4. Independently re-verify automated probe tests on each run directory.

## 5. Unblind, Report, and Act

Report:
- Unblinded scorecard table (Scores, Red-line vetoes, Token/Tool deltas, Duration).
- **Never-opened docs** list (prime candidates for archival/deletion).
- **Helpful vs. harmful prose** (where extra text prevented mistakes vs. caused detours, and where 0-doc forced expensive reverse-engineering).
- Apply the pre-registered pruning rule.
- **Convert every recurring failure mode observed across runs into a test or lint rule — never into new prose.**
