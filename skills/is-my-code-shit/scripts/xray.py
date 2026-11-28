#!/usr/bin/env python3
"""Zero-dependency repository X-ray scanner for is-my-code-shit.

Works on both local paths (via git/filesystem) and GitHub repos (via `gh api`, no clone).
Outputs compact JSON for any LLM to roast architecture bloat, AI tech debt, and reinvented wheels.
"""

from __future__ import annotations

import argparse
import ast
import collections
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CODE_EXTS = {
    "py", "go", "ts", "tsx", "js", "jsx", "mjs", "cjs", "rs", "java", "kt",
    "c", "h", "cc", "cpp", "hpp", "cs", "rb", "php", "swift", "sh", "bash",
    "zsh", "ps1", "lua", "r", "scala", "zig",
}
DOC_EXTS = {"md", "rst", "txt", "adoc"}
ASSET_EXTS = {
    "png", "jpg", "jpeg", "gif", "webp", "svg", "ico", "mp4", "webm", "mov",
    "mp3", "wav", "ogg", "woff", "woff2", "ttf", "otf", "pdf", "zip", "tar",
    "gz", "whl", "exe", "dll", "so", "dylib",
}
SKIP_DIRS = {
    ".git", "node_modules", ".venv", "venv", "__pycache__", ".mypy_cache",
    ".pytest_cache", ".ruff_cache", "dist", "build", "target", ".next",
}
WHEEL_STEMS = {
    "util", "utils", "helper", "helpers", "common", "misc", "metric", "metrics",
    "stat", "stats", "cache", "http", "client", "parser", "loader", "queue",
    "retry", "logger", "log", "compat", "io", "math", "eval", "validate",
}
FIRE_RE = re.compile(
    r"\b(fix|fixes|fixed|hotfix|revert|hack|workaround|patch|hardcode|typo)\b|修复|补丁|硬编码|回滚|热修|兜底",
    re.IGNORECASE,
)
GH_URL_RE = re.compile(r"^(?:https?://github\.com/)?([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?$")


def is_test_path(path: str) -> bool:
    low = path.lower()
    parts = low.split("/")
    name = parts[-1]
    return (
        any(p in ("test", "tests", "__tests__", "spec", "specs") for p in parts[:-1])
        or name.startswith("test_")
        or name.endswith(("_test.go", "_test.py", ".test.ts", ".test.tsx", ".test.js", ".test.mjs", ".spec.ts", ".spec.tsx", ".spec.js"))
    )


def get_ext(name: str) -> str:
    if "." not in name or (name.startswith(".") and "." not in name[1:]):
        return ""
    return name.rsplit(".", 1)[-1].lower()


def classify(path: str) -> str:
    ext = get_ext(path.rsplit("/", 1)[-1])
    if ext in CODE_EXTS:
        return "test" if is_test_path(path) else "code"
    if ext in DOC_EXTS:
        return "doc"
    if ext in ASSET_EXTS:
        return "asset"
    return "other"


def is_agent_doc(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    if name in ("AGENTS.md", "CLAUDE.md", "SKILL.md", "plugin.json", "marketplace.json"):
        return True
    return "/skills/" in f"/{path}" and classify(path) == "doc"


def is_wheel_magnet(path: str) -> bool:
    if classify(path) != "code":
        return False
    name = path.rsplit("/", 1)[-1]
    stem = name.rsplit(".", 1)[0]
    tokens = re.split(r"[^a-z0-9]+", re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", stem).lower())
    return any(t in WHEEL_STEMS for t in tokens if t)


def run_cmd(cmd: list[str], cwd: Path | None = None) -> str | None:
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True)
        return r.stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def gh_json(endpoint: str):
    out = run_cmd(["gh", "api", endpoint])
    return json.loads(out) if out else None


def scan_python_ast(root: Path, rel_paths: list[str], top: int) -> list[dict]:
    bloated = []
    for rel in rel_paths:
        if not rel.endswith(".py") or is_test_path(rel):
            continue
        p = root / rel
        try:
            src = p.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(src, filename=rel)
        except (OSError, SyntaxError):
            continue
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                end = getattr(node, "end_lineno", None)
                if end is None:
                    continue
                length = end - node.lineno + 1
                depth = _max_nesting(node)
                if length >= 80 or depth >= 5:
                    bloated.append({
                        "file": rel,
                        "func": node.name,
                        "line": node.lineno,
                        "lines": length,
                        "max_depth": depth,
                    })
    bloated.sort(key=lambda x: (-x["lines"], -x["max_depth"]))
    return bloated[:top]


def _max_nesting(node: ast.AST, cur: int = 0) -> int:
    best = cur
    elif_child = (
        node.orelse[0]
        if isinstance(node, ast.If)
        and len(node.orelse) == 1
        and isinstance(node.orelse[0], ast.If)
        and getattr(node.orelse[0], "col_offset", -1) == getattr(node, "col_offset", -2)
        else None
    )
    for child in ast.iter_child_nodes(node):
        if child is elif_child:
            inc = 0
        elif isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)):
            inc = 1
        else:
            inc = 0
        best = max(best, _max_nesting(child, cur + inc))
    return best


def find_manifests(root: Path) -> list[str]:
    return [
        name
        for name in ("pyproject.toml", "package.json", "go.mod", "Cargo.toml", "requirements.txt")
        if (root / name).is_file()
    ]


def summarize_entries(entries: list[dict], top: int) -> dict:
    by_kind = collections.defaultdict(lambda: [0, 0, 0])  # files, bytes, lines
    by_top = collections.defaultdict(lambda: [0, 0])
    by_code_sub = collections.defaultdict(lambda: [0, 0])
    by_ext = collections.defaultdict(lambda: [0, 0])
    biggest_code = []
    wheel_magnets = []
    agent_docs = []

    for e in entries:
        path = e["path"]
        sz = e["bytes"]
        lines = e.get("lines", 0)
        kind = classify(path)
        by_kind[kind][0] += 1
        by_kind[kind][1] += sz
        by_kind[kind][2] += lines

        parts = path.split("/")
        top_dir = parts[0] if len(parts) > 1 else "(root)"
        by_top[top_dir][0] += 1
        by_top[top_dir][1] += sz

        ext = get_ext(parts[-1]) or "(none)"
        by_ext[ext][0] += 1
        by_ext[ext][1] += sz

        if kind in ("code", "test"):
            sub = "/".join(parts[:2]) if len(parts) >= 2 else "(root)"
            by_code_sub[sub][0] += 1
            by_code_sub[sub][1] += sz
            item = {"path": path, "kb": round(sz / 1024, 1), "kind": kind}
            if lines:
                item["lines"] = lines
            biggest_code.append(item)

        if is_wheel_magnet(path):
            wheel_magnets.append({"path": path, "kb": round(sz / 1024, 1), "lines": lines or None})
        if is_agent_doc(path):
            agent_docs.append({"path": path, "kb": round(sz / 1024, 1), "lines": lines or None})

    biggest_code.sort(key=lambda x: (-x.get("lines", 0), -x["kb"]))
    wheel_magnets.sort(key=lambda x: -x["kb"])
    agent_docs.sort(key=lambda x: -x["kb"])

    prod_b = by_kind["code"][1]
    test_b = by_kind["test"][1]
    return {
        "totals": {
            k: {"files": v[0], "mb": round(v[1] / 1048576, 2), "lines": v[2] or None}
            for k, v in sorted(by_kind.items())
        },
        "test_to_prod_ratio": round(test_b / prod_b, 2) if prod_b else None,
        "top_dirs": [
            {"dir": k, "files": v[0], "mb": round(v[1] / 1048576, 2)}
            for k, v in sorted(by_top.items(), key=lambda x: -x[1][1])[:12]
        ],
        "code_subdirs": [
            {"dir": k, "files": v[0], "kb": round(v[1] / 1024, 1)}
            for k, v in sorted(by_code_sub.items(), key=lambda x: -x[1][1])[:15]
        ],
        "extensions": [
            {"ext": k, "files": v[0], "mb": round(v[1] / 1048576, 2)}
            for k, v in sorted(by_ext.items(), key=lambda x: -x[1][1])[:12]
        ],
        "largest_code_files": biggest_code[:top],
        "wheel_magnets": wheel_magnets[:top],
        "agent_docs": agent_docs[:15] if agent_docs else [],
    }


def scan_local(root: Path, top: int) -> dict:
    root = root.resolve()
    is_git = run_cmd(["git", "rev-parse", "--is-inside-work-tree"], cwd=root)
    rel_paths: list[str] = []
    if is_git and is_git.strip() == "true":
        out = run_cmd(["git", "ls-files", "--cached", "--others", "--exclude-standard"], cwd=root) or ""
        rel_paths = [line for line in out.splitlines() if line]
    else:
        for dp, dns, fns in os.walk(root):
            dns[:] = [d for d in dns if d not in SKIP_DIRS]
            for fn in fns:
                rel_paths.append(Path(dp, fn).relative_to(root).as_posix())

    entries = []
    for rel in rel_paths:
        p = root / rel
        if not p.is_file():
            continue
        try:
            sz = p.stat().st_size
        except OSError:
            continue
        lines = 0
        if classify(rel) in ("code", "test", "doc") and sz <= 2 * 1024 * 1024:
            try:
                with p.open("rb") as f:
                    raw = f.read()
                lines = raw.count(b"\n") + (1 if raw and not raw.endswith(b"\n") else 0)
            except OSError:
                pass
        entries.append({"path": rel, "bytes": sz, "lines": lines})

    res = {
        "mode": "local",
        "target": str(root),
        **summarize_entries(entries, top),
        "bloated_python_functions": scan_python_ast(root, rel_paths, top),
        "manifests": find_manifests(root),
    }

    if is_git and is_git.strip() == "true":
        head = (run_cmd(["git", "log", "-1", "--format=%h %ad", "--date=short"], cwd=root) or "").strip()
        total_commits = int((run_cmd(["git", "rev-list", "--count", "HEAD"], cwd=root) or "0").strip() or 0)
        first_date = (run_cmd(["git", "log", "--reverse", "--format=%ad", "--date=short"], cwd=root) or "").splitlines()[:1]
        c30 = int((run_cmd(["git", "rev-list", "--count", "--since=30.days", "HEAD"], cwd=root) or "0").strip() or 0)
        c90 = int((run_cmd(["git", "rev-list", "--count", "--since=90.days", "HEAD"], cwd=root) or "0").strip() or 0)
        recent = (run_cmd(["git", "log", "-n", "100", "--format=%s"], cwd=root) or "").splitlines()
        fire_hits = sum(1 for s in recent if FIRE_RE.search(s))
        churn_raw = (run_cmd(["git", "log", "--since=90.days", "--name-only", "--format="], cwd=root) or "").splitlines()
        churn = collections.Counter(x for x in churn_raw if x).most_common(12)
        authors_raw = (run_cmd(["git", "shortlog", "-sn", "HEAD"], cwd=root) or "").splitlines()[:8]
        res["git"] = {
            "head": head,
            "first_commit_date": first_date[0] if first_date else None,
            "total_commits": total_commits,
            "commits_30d": c30,
            "commits_90d": c90,
            "firefighting_ratio_last_100": round(fire_hits / len(recent), 2) if recent else None,
            "recent_commits": recent[:15],
            "top_churn_90d": [{"path": p, "touches": n} for p, n in churn],
            "top_authors": [a.strip() for a in authors_raw],
        }
    return res


def scan_github(slug: str, top: int) -> dict:
    meta = gh_json(f"repos/{slug}")
    if not meta:
        sys.exit(f"error: failed to fetch GitHub repo '{slug}' via `gh api` (check gh auth and repo name)")
    branch = meta["default_branch"]
    langs = gh_json(f"repos/{slug}/languages") or {}
    tree = gh_json(f"repos/{slug}/git/trees/{branch}?recursive=1") or {}
    commits = gh_json(f"repos/{slug}/commits?per_page=30") or []
    contribs = gh_json(f"repos/{slug}/contributors?per_page=10") or []
    issues = gh_json(f"repos/{slug}/issues?state=open&per_page=50") or []

    entries = [
        {"path": item["path"], "bytes": item.get("size", 0), "lines": 0}
        for item in tree.get("tree", [])
        if item.get("type") == "blob"
    ]
    created = meta.get("created_at", "")[:10]
    age_days = None
    if created:
        age_days = max(1, (dt.date.today() - dt.date.fromisoformat(created)).days)
    subjects = [c["commit"]["message"].splitlines()[0] for c in commits]
    fire_hits = sum(1 for s in subjects if FIRE_RE.search(s))

    return {
        "mode": "github",
        "target": slug,
        "meta": {
            "description": meta.get("description"),
            "private": meta.get("private"),
            "stars": meta.get("stargazers_count"),
            "forks": meta.get("forks_count"),
            "open_issues": meta.get("open_issues_count"),
            "repo_size_mb": round(meta.get("size", 0) / 1024, 1),
            "created_at": created,
            "age_days": age_days,
            "pushed_at": meta.get("pushed_at", "")[:10],
            "license": (meta.get("license") or {}).get("spdx_id"),
            "tree_truncated": bool(tree.get("truncated")),
        },
        "languages_kb": {k: round(v / 1024, 1) for k, v in langs.items()},
        **summarize_entries(entries, top),
        "git": {
            "firefighting_ratio_last_30": round(fire_hits / len(subjects), 2) if subjects else None,
            "recent_commits": subjects[:15],
            "top_authors": [f"{c['login']}: {c['contributions']}" for c in contribs if isinstance(c, dict) and "login" in c],
        },
        "open_issues": [f"#{i['number']} {i['title']}" for i in issues if isinstance(i, dict) and "pull_request" not in i][:12],
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Zero-dependency repository X-ray for is-my-code-shit")
    ap.add_argument("target", help="Local path, GitHub URL, or owner/repo")
    ap.add_argument("--top", type=int, default=15, help="Max items per ranked list (default: 15)")
    args = ap.parse_args()

    p = Path(args.target).expanduser()
    if p.exists():
        data = scan_local(p, args.top)
    else:
        m = GH_URL_RE.match(args.target.strip())
        if not m:
            sys.exit(f"error: '{args.target}' is neither an existing path nor a GitHub repo/URL")
        data = scan_github(m.group(1), args.top)

    try:
        json.dump(data, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    except BrokenPipeError:
        pass


if __name__ == "__main__":
    main()
