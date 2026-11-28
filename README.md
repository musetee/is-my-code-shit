# is-my-code-shit

**English** | [中文](README_cn.md)

A fast, blunt, read-only repository health check for spotting **AI-generated bloat** (God files, scope creep, multi-language glue, firefighting debt, prompt obesity) and **reinvented wheels**.

Vendor-neutral: works in **Claude Code**, **Antigravity**, **Codex**, and **Devin** — any agent that reads `SKILL.md` and can run `python3`.

- **Default (`roast`)** — 10-second blunt architecture & wheel-reinvention roast via `skills/is-my-code-shit/scripts/xray.py` (works on local paths *and* remote GitHub URLs via `gh api`, no clone needed).
- **`wheels` mode** (`wheels.md`) — on-demand numerical/behavioural equivalence check against established libraries on seeded synthetic inputs with explicit `rtol`/`atol` tolerances.

> Do not run on repositories containing patient data, secrets, or restricted data: inspected excerpts go to your LLM.

## Why this exists

Coding agents dropped the marginal cost of writing code to zero — without dropping the cost of reading or maintaining it. Left unchecked, agents fall into a predictable loop: **defensive over-engineering** (handling imagined edge cases), **bureaucratic abstraction** (multi-mode frameworks and 30 KB rule walls), **reinvented wheels** (training rewards self-contained implementations over checking stdlib/deps), and **over-testing** that welds bad architecture in place.

`is-my-code-shit` is the 10-second counter-weight: run it with a **different model** than the one that wrote the code, and let it cut.

## Quick Start

### Standalone X-ray (no AI needed)

```bash
python3 skills/is-my-code-shit/scripts/xray.py /path/to/local/repo
python3 skills/is-my-code-shit/scripts/xray.py https://github.com/owner/repo
```

### Claude Code

```bash
git clone https://github.com/musetee/is-my-code-shit.git ~/is-my-code-shit
claude plugin marketplace add ~/is-my-code-shit
claude plugin install is-my-code-shit@is-my-code-shit
```

Usage:
```text
/is-my-code-shit <local path or GitHub URL>
/is-my-code-shit wheels <local path> [modules or functions]
```

### Antigravity / Codex / Devin

Copy or symlink `skills/is-my-code-shit` into your agent's skills directory (for example `~/.gemini/config/skills/`, `~/.codex/skills/`, or `~/.config/devin/skills/`):

```bash
ln -s ~/is-my-code-shit/skills/is-my-code-shit ~/.gemini/config/skills/is-my-code-shit
```

## License

MIT. See [LICENSE](LICENSE).
