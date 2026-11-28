"""Focused stdlib tests for skills/is-my-code-shit/scripts/xray.py."""

from __future__ import annotations

import ast
import importlib.util
import tempfile
import textwrap
import unittest
from pathlib import Path

XRAY_PATH = Path(__file__).resolve().parent.parent / "skills" / "is-my-code-shit" / "scripts" / "xray.py"
spec = importlib.util.spec_from_file_location("xray", XRAY_PATH)
assert spec and spec.loader
xray = importlib.util.module_from_spec(spec)
spec.loader.exec_module(xray)


class XrayTests(unittest.TestCase):
    def test_get_ext_and_classify_dotfiles(self) -> None:
        self.assertEqual(xray.get_ext(".gitignore"), "")
        self.assertEqual(xray.get_ext(".py"), "")
        self.assertEqual(xray.get_ext(".eslintrc.json"), "json")
        self.assertEqual(xray.get_ext("README.md"), "md")
        self.assertEqual(xray.classify(".gitignore"), "other")
        self.assertEqual(xray.classify(".py"), "other")
        self.assertEqual(xray.classify("src/app.py"), "code")

    def test_is_agent_doc_excludes_skill_scripts(self) -> None:
        self.assertTrue(xray.is_agent_doc("skills/is-my-code-shit/SKILL.md"))
        self.assertTrue(xray.is_agent_doc("skills/is-my-code-shit/wheels.md"))
        self.assertTrue(xray.is_agent_doc(".claude-plugin/plugin.json"))
        self.assertFalse(xray.is_agent_doc("skills/is-my-code-shit/scripts/xray.py"))
        self.assertFalse(xray.is_agent_doc("skills/demo/assets/logo.png"))

    def test_is_wheel_magnet_compound_names(self) -> None:
        for path in ("utils.py", "pkg/math_utils.py", "src/httpClient.ts", "lib/data-loader.js", "eval_metrics.py"):
            self.assertTrue(xray.is_wheel_magnet(path), path)
        for path in ("catalog.py", "studio.py", "tests/math_utils.py", "docs/utils.md"):
            self.assertFalse(xray.is_wheel_magnet(path), path)

    def test_max_nesting_elif_chain_vs_true_nesting(self) -> None:
        flat_elif = textwrap.dedent("""
            def dispatch(x):
                if x == 1:
                    return 1
                elif x == 2:
                    return 2
                elif x == 3:
                    return 3
                elif x == 4:
                    return 4
                elif x == 5:
                    return 5
                return 0
        """)
        else_nested = textwrap.dedent("""
            def nested(a, b):
                if a:
                    return 1
                else:
                    if b:
                        return 2
                return 0
        """)
        fn_flat = ast.parse(flat_elif).body[0]
        fn_nested = ast.parse(else_nested).body[0]
        self.assertEqual(xray._max_nesting(fn_flat), 1)
        self.assertEqual(xray._max_nesting(fn_nested), 2)

    def test_scan_local_line_counts_and_manifests(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "pyproject.toml").write_text("[project]\nname = 'demo'\n", encoding="utf-8")
            (root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
            (root / "a.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
            (root / "b.py").write_text("x = 1\ny = 2", encoding="utf-8")
            (root / "empty.py").write_text("", encoding="utf-8")

            res = xray.scan_local(root, top=10)
            by_path = {item["path"]: item.get("lines", 0) for item in res["largest_code_files"]}
            self.assertEqual(by_path["a.py"], 2)
            self.assertEqual(by_path["b.py"], 2)
            self.assertEqual(by_path["empty.py"], 0)
            self.assertEqual(res["manifests"], ["pyproject.toml"])
            exts = {e["ext"] for e in res["extensions"]}
            self.assertNotIn("gitignore", exts)


if __name__ == "__main__":
    unittest.main()
