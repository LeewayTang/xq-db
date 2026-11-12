# 通用分章（daizhige）实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让殆知阁文本按 `卷X` / `第X回` / `○篇名` 等显式标记自动分章，把 15,635 个“单章节”版本拆成可检索的章节。

**Architecture:** 在 `parse_daizhige_text` 中加入候选标题识别与延迟验收：先缓冲候选标题后的正文，正文达到最小长度才落为章节；`卷`/`◇` 始终成立，`○`/`◎`/`第X回` 需正文佐证。章节带 `level`，渲染层输出 `##`/`###`。语料本体不变，重跑规范化、审核与增量索引即可。

**Tech Stack:** Python 3.11、SQLite/FTS5、pytest、ruff

**Spec:** `docs/superpowers/specs/2026-11-10-xianqin-corpus-harness-design.md`

## Global Constraints

- 原始层只读；规范化层一作品一 Markdown；索引层可重建。
- `data/` 永不进 git；语料只进私有 Release。
- 真伪与质量正交；规则 Q 不被 LLM 升级。
- 每次任务结束：`python3 -m pytest -q` + `python3 -m ruff check src tests`，并提交。
- 提交信息结尾：`Co-Authored-By: Claude Code <noreply@anthropic.com>`。

## Review Focus

- 目录页：连续标题、条目后无正文时，不得为每条目录建章节（应保留为正文）。
- 正文中的 `○` 列表项：长句、带句读的行不得当成章节标题。
- `第X节` 误判：`第十四节骨下两旁…` 这类无分隔符的正文不得切章。
- 只有卷标题、没有子标题的书：仍按卷切分，空卷章节允许存在但不进 FTS。
- 极小章节：正文不足 12 个字的 `○`/`第X回` 候选不成立，回退为正文。

---

### Task 1: 通用标题识别与多级章节解析

**Files:**
- Modify: `src/xqdb/normalize/parse.py`
- Test: `tests/test_parse.py`

**Interfaces:**
- Consumes: `ParsedSection(title, level, lines)`, `ParsedWork(title, front_matter, sections)`
- Produces: `parse_daizhige_text(text, fallback_title) -> ParsedWork`，章节 `level` 为 1（卷/无卷时的顶层）或 2（卷下的篇/回）

- [ ] **Step 1: 写失败测试**，覆盖：卷+篇两级、目录条目回退正文、`第X回` 分隔符、`○` 长句/句读排除、仅卷切分。

- [ ] **Step 2: 运行测试确认失败**：`python3 -m pytest tests/test_parse.py -q`，期望新用例失败（标题未识别）。

- [ ] **Step 3: 实现**：新增 `_classify_heading(line)` 与 `MIN_BODY_CHARS=12`；重写 `parse_daizhige_text` 为“候选标题 + 缓冲正文 + 延迟验收”，保留原有 `◇` 行为、空行折叠与 front matter 语义。

- [ ] **Step 4: 跑测试确认通过**：`python3 -m pytest tests/test_parse.py -q`。

- [ ] **Step 5: 提交**：`feat: split daizhige texts on 卷/回/○ headings`

### Task 2: 规范化 Markdown 输出章节层级

**Files:**
- Modify: `src/xqdb/normalize/pipeline.py`
- Test: `tests/test_normalize.py`

**Interfaces:**
- Consumes: `ParsedSection.level`
- Produces: `_render_body` 对 level 1 输出 `## `，level 2 输出 `### `

- [ ] **Step 1: 写失败测试**：临时 raw 文件含 `卷一` + `○甲篇` + 正文，断言输出同时含 `## 卷一` 与 `### 甲篇`。

- [ ] **Step 2: 运行确认失败**：`python3 -m pytest tests/test_normalize.py -q`。

- [ ] **Step 3: 实现** `_render_body` 按 `section.level` 选择 `##`/`###`。

- [ ] **Step 4: 运行确认通过**，并跑全量 `python3 -m pytest -q` + `ruff check src tests`。

- [ ] **Step 5: 提交**：`feat: render nested section levels in normalized markdown`

### Task 3: 重跑语料流水线

**Files:**
- 无代码改动；产物在 `data/`（不进 git）
- 证据：命令输出写入 `.superpowers/sdd/2026-11-12-xqdb-general-headings/rerun.log`

- [ ] **Step 1: 记录基线**：`xqdb stats`，保存到日志。

- [ ] **Step 2: 重跑规范化**：`xqdb normalize --force-annotated`（后台运行，日志落盘）。预期 `normalized ≈ 15694`、`failed 0`。

- [ ] **Step 3: 重新审核**：`xqdb review --batch daizhige` 与 `--batch wikisource`，确认无批量 Q 冻结。

- [ ] **Step 4: 增量重建索引**：`xqdb index`，记录耗时与 indexed sections。

- [ ] **Step 5: 复核**：`xqdb stats`；`xqdb search "郑伯克段"`、`xqdb search "上古天真论"`、`xqdb search "贾岛"` 检查章节名与命中段落。

### Task 4: 抽样审计与文档

**Files:**
- Create: `docs/corpus-sectioning-audit-2026-11-12.md`
- Modify: `docs/corpus-audit-2026-11-11.md`（补一行指向新审计）

- [ ] **Step 1: 抽样**：随机 300 部已分章作品，统计章节数、极小章节比例、标题样例；人工检查 20 部。
- [ ] **Step 2: 写审计文档**：方法、指标、误判样例、结论。
- [ ] **Step 3: 提交并更新 handoff**。
