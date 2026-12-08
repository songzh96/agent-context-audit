# agent-context-audit

An AI coding agent skill for auditing unstructured agent-facing text (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, Cursor rules, skills, and `docs/*.md`), converting enforceable prose rules into automated tests/linters/types, archiving human-only docs out of active agent context, and optionally running a blinded A/B/C ablation study.

面向 AI 编程智能体的全局 Skill：用于审计仓库中的 `AGENTS.md`、规则、技能与 Markdown 文档，将可执行规则固化为测试/Lint/类型检查，把人类阅读与历史文档归档出活跃上下文，并支持按需运行盲法 A/B/C 消融评估。

## Why This Skill?

- **Executable checks beat prose**: Rules left only in Markdown inevitably drift from code. Codify invariants (version/capacity SSOT, zero broken links, forbidden stale docs, i18n/schema coverage) into tests **first**, then remove redundant prose.
- **Delete vs. Archive**: Separates obsolete/forked wrong-product noise (delete) from valuable human history like `CHANGELOG.md` or hardware manuals (archive to `docs/archive/`).
- **Target ~3–8 KB curated domain context, not 0 KB**: Keeps safety red lines and non-obvious product intent lean while preventing the heavy token penalty of zero-context reverse engineering.
- **Two-stage design**: Runs fast, high-ROI **Stage 1 (Inventory → Codify → Slim/Archive)** by default; loads **Stage 2 (Blinded A/B/C Ablation)** from `references/stage2-ablation.md` only when explicitly requested.

## Installation / 安装方式

### Option 1: One-command install via `skills` CLI (Recommended)

Works with Antigravity, Codex, Claude Code, Cursor, and other compatible agents:

```bash
npx skills add songzh96/agent-context-audit
```

### Option 2: Direct `git clone`

```bash
# Global install for Antigravity / .agents standard
git clone https://github.com/songzh96/agent-context-audit.git ~/.agents/skills/agent-context-audit

# Optional symlink for OpenAI Codex CLI
ln -sfn ~/.agents/skills/agent-context-audit ~/.codex/skills/agent-context-audit

# Or install into a single project
git clone https://github.com/songzh96/agent-context-audit.git .agents/skills/agent-context-audit
```

## Usage / 使用方法

In any project conversation, simply ask your agent:

- **Default Stage 1 audit (edits directly on current branch)**:
  - *"Use `agent-context-audit` to audit and slim this repository's `AGENTS.md` and docs."*
  - *“用 `agent-context-audit` 审计并优化当前项目的文档和 `AGENTS.md`，把可强制执行的规则转成测试。”*
- **Read-only inspection**:
  - *“用 `agent-context-audit` 先盘点并给四分类报告，暂不修改文件。”*
- **Optional Stage 2 blinded ablation**:
  - *“用 `agent-context-audit` 跑阶段二盲法消融评估，验证剩余文档是否值得保留。”*

### Standalone Inventory Script

You can also run the zero-dependency Python 3 inventory script directly (safely skips macOS iCloud `SF_DATALESS` stubs):

```bash
python3 scripts/inventory_docs.py /path/to/your/repo
python3 scripts/inventory_docs.py /path/to/your/repo --json
```

## Repository Structure

```text
agent-context-audit/
├── SKILL.md                          # Main skill workflow (Stage 1 default)
├── references/
│   └── stage2-ablation.md            # On-demand Stage 2 blinded A/B/C protocol
├── scripts/
│   └── inventory_docs.py             # Zero-dependency doc & broken-link scanner
├── README.md
└── LICENSE
```

## License

[MIT](./LICENSE)
