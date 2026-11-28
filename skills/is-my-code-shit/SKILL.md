---
name: is-my-code-shit
description: Fast, blunt, read-only architecture roast and reinvented-wheel check for any local repository or GitHub URL — exposes bloat, God files, scope creep, multi-language glue, AI firefighting debt, and hand-written wheels in seconds. Works in Claude Code, Antigravity, Codex, and Devin.
argument-hint: [wheels] <local path | GitHub URL | owner/repo> [modules or goal]
disable-model-invocation: true
---

# `is-my-code-shit`

Be honest and sharp. Do not flatter the author. Every criticism must cite concrete numbers, paths, or commits from this run.

Two modes live in this skill:
- **Default (`roast`)**: 10-second blunt architecture, AI-slop, and reinvented-wheel triage (steps below).
- **`wheels` mode** (when the user starts with `wheels` or asks to verify numerical/behavioural equivalence against an established library): read `wheels.md` in this same folder and follow it instead of steps 1–3 below.

**When to delete this skill:** when your coding agent ships a native command that inspects both local and remote repos for architectural bloat, AI tech debt, and reinvented wheels in one pass.

## Boundaries

- **Read-only by default.** Never edit, commit, install packages, or execute the target repository's code (only `wheels.md` runs functions on synthetic inputs in an isolated temp clone).
- **Data safety.** Repository contents go to the active LLM. Refuse if the repo contains patient data, secrets, or restricted A-class data. Never paste private code into web searches.
- **No cheap-model delegation.** Do the judgement yourself with the current strong model. Do not fan out dozens of weak subagents.

## Default Mode: 10-Second Roast

1. **Run the X-ray (1–3 seconds, zero installs).**
   Run `scripts/xray.py` located right inside this skill's folder (next to this `SKILL.md`):
   ```bash
   python3 <this-skill-dir>/scripts/xray.py <target>
   ```
   `<target>` can be a local path, `owner/repo`, or `https://github.com/owner/repo` (remote mode uses `gh api` with no clone).

2. **Targeted spot-read (3–5 files max).**
   From the X-ray JSON, inspect only the highest-signal files to verify suspicions before judging:
   - `README.md` or architecture doc (what it claims to be vs. what it actually is).
   - Dependency manifest (`pyproject.toml`, `package.json`, `go.mod`, etc.) to see what libraries are already installed.
   - 2–4 worst offenders from `largest_code_files`, `bloated_python_functions`, `wheel_magnets`, or `agent_docs` (for remote GitHub repos, read via `gh api repos/<slug>/contents/<path> --jq '.content' | base64 -d | head -n 120`).
   - Only if the target is a Claude Code plugin (`.claude-plugin/plugin.json` exists) and local, optionally run `claude plugin validate <path>`.

3. **Deliver a 1-page blunt roast** (in the user's language) with these 5 sections:
   1. **Verdict (one line):** Healthy / Mild smell / AI-bloated mess / Over-engineered Frankenstein — and whether it is worth using, maintaining, or walking away from.
   2. **Bloat & Architecture Smells (evidence-backed):** Call out God files/packages, excessive test-to-prod tax, multi-language glue, asset/prompt-prose obesity, scope creep (from dirs & open issues), and AI firefighting debt (`firefighting_ratio`, churn hotspots).
   3. **Suspected Reinvented Wheels:** List hand-written modules/functions that look replaceable by the standard library, an already-declared dependency, or a vendor-native agent feature (Claude Code / Codex / Antigravity). Rank by preference: `not needed → change habit → use as is → configure → extend → keep`.
   4. **What's Actually Good + Top 5 Cuts:** Briefly credit anything genuinely well-built (stay fair), then list the 5 highest-leverage deletions, splits, or replacements.
   5. **Next Step (one line):** Ask whether to stop here, run `wheels` mode (`wheels.md`) to benchmark/verify a specific replacement on synthetic data, or fix selected items on a new `ai/` branch PR.

4. **If the user asks to delete or refactor items:**
   - Before deleting any non-trivial file or function, run a quick **counter-check** (search callers, dynamic imports, shell heredocs, registrations, tests, docs) to prove it is truly safe to remove.
   - Make changes only on a new `ai/roast-<YYYYMMDD>` branch (never `main`, never push to public repos without explicit permission) and open a PR for the user to review.
