# is-my-code-shit

[English](README.md) | **中文**

**最直白、最直接、最不绕弯子地锐评你的代码是不是大粪。**

专为 AI 编程时代打造的自包含只读体检技能，用来治两种最常见的 AI 工程病：

* **默认模式（10 秒毒舌锐评）**：直接看这仓库是不是屎山——巨无霸文件、测试税、多语言胶水、范围失控、AI 救火债、Prompt 散文肥胖症，顺手揪出疑似自造轮子。支持**本地仓库**和 **GitHub URL**（走 `gh api`，连 clone 都不用）。
* **`wheels` 模式（`wheels.md`，去轮子对拍）**：真抓到原始人钻木取火造轮子、准备换掉现成库时，在隔离临时环境里拿固定种子合成数据 + 明确容差（`rtol`/`atol`）跑对拍，确认等价再替换。
* **`scripts/xray.py`**：纯 Python 标准库，零安装、1–3 秒吐出仓库硬数据 JSON。

**跨 AI 通用**：**Claude Code、Antigravity、Codex、Devin** 全支持——甚至可以拿 Claude 写完代码，再换别的模型跑一遍 `is-my-code-shit` 交叉毒舌，绝不护短。

> 注意：不要对包含病人数据、密钥或涉密内容的仓库运行，抽读的代码片段会发给当前使用的 LLM。

---

## 快速上手

### 1. 终端直接跑 X 光（不依赖任何 AI）

```bash
python3 skills/is-my-code-shit/scripts/xray.py /path/to/local/repo
python3 skills/is-my-code-shit/scripts/xray.py https://github.com/owner/repo
```

### 2. Claude Code

```bash
git clone https://github.com/musetee/is-my-code-shit.git ~/is-my-code-shit
claude plugin marketplace add ~/is-my-code-shit
claude plugin install is-my-code-shit@is-my-code-shit
```

使用：
```text
/is-my-code-shit <本地路径或 GitHub URL>
/is-my-code-shit wheels <本地路径> [模块或函数]
```

### 3. Antigravity / Codex / Devin

把 `skills/is-my-code-shit` 软链或复制到对应客户端的 skills 目录即可（如 `~/.gemini/config/skills/`、`~/.codex/skills/`、`~/.config/devin/skills/`）：

```bash
ln -s ~/is-my-code-shit/skills/is-my-code-shit ~/.gemini/config/skills/is-my-code-shit
```

或者直接告诉任意 AI：「用 `is-my-code-shit` 锐评 `<本地路径或 GitHub URL>`」。

## 许可

MIT，见 [LICENSE](LICENSE)。
