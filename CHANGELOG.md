# CHANGELOG · 周永三日程规划（zys-schedule-planner）

> 版本语义：**major** = 架构分层或对象模型不兼容变更；**minor** = 新增方法／适配器／视图能力；**patch** = 规则纠偏与文档校准。
> **补建说明**：本文件于 **2026-12-04** 按 `SKILL.md`、`references/`、PRD 文档与工作日志回溯补建。技能早期为「简档」（仅 `name` / `description` / `agent_created`），无版本号登记。

---

## v2.0.0 · 2026-10-31

**性质**：major——R1–R4 架构重构（四层 + 能力矩阵 + 双轨）。

### 决策（周老师拍板）

R1A 四层 + 能力矩阵 + 双轨｜R2A WIP=3｜R3B 任务进看板、日程只进日历视图｜R4A 先改造后迁移。

### 变更

- **架构分层**：L1 内核（`methods` / `output-spec`，不含渠道名）｜L2 模型（`model.md`：三类对象 + 幂等键）｜L3 适配器（`local-md` / `library-board` / `library` / `feishu-calendar`）｜L4 调度（`_registry.md` 能力矩阵 + 失败成本升序）。
- **方法论**：新增看板法 + WIP ≤ 3、PDCA 周复盘（A 环节强制落文件）；形成「日—流—周」三尺度。
- 产出 PRD `03-想法与记录/zys-schedule-planner-PRD-v2.0.md`（V1.1 保持原样未覆写）。

### 验证与备份

- `quick_validate.py` 通过；L1 渠道名 grep 0 命中；9 个 references 引用全部存在。
- v1.0.0 全量备份至 `~/.workbuddy/_recycle/zys-schedule-planner_v1.0.0_20261031/`；被替代的 3 个 spec 备份至 `…_v2_replaced_20261031/`。

---

## v1.0.0 · 2026-10-31

**性质**：minor——PRD 第九章 Q1–Q9 全部拍板落地。

### 变更

- frontmatter 补齐 T2/T3 字段，`version: 1.0.0`，`quick_validate.py` 通过。
- **规范分层**：新增 `references/` 5 文件（output / archive / library / feishu / checklist），`SKILL.md` 14,102 → 10,978 字节（-22%）。
- **profile 五级解析**（去盘符与用户名），`grep` 验证无硬编码残留。
- PRD 修订至 V1.1：新增 §0.6.1 闭环表、§9 决策记录、AC-23～AC-29、附录 E。
- 备份：原 `SKILL.md` → `~/.workbuddy/_recycle/zys-schedule-planner_20261031/SKILL.md.bak`。

---

## v0.x 及更早 · ～ 2026-10-29

- 技能以**简档**存在（frontmatter 仅 `name` / `description` / `agent_created`），无 `version`，无法打包上架。
- **2026-10-29**：完成梳理并产出 PRD V1.0（`03-想法与记录/zys-schedule-planner-PRD-v1.0.md`，十章 + 四附录，含 22 条 AC、5 条 E2E、9 项待决策）。
  - 梳理结论：本质＝**排程决策层**（非日历客户端）；三层目标（执行 / 沉淀 / 协同）；八步裁决管线（捕获 → 澄清 → 定性 → 落位 → 缓冲 → 确认 → 分发 → 自检）；约束优先级 L1 用户当次指令 > L2 profile > L3 默认规则。
  - 发现 10 处缺口（G1–G10），关键三条：frontmatter 缺 `version` 等 T2 字段；`profile.md` 为 Windows 绝对路径硬编码（换机即失效）；归档 8 份 vs 日志 2 份（复盘链条断点）。

---

## 同版本内迭代 · 2026-10-31（不升版）

### S1–S4 适配器调整

- 决策：S1A 资料库数据表 + 数据页自绘看板/日历｜S2 独立表「日程任务库」与文档版并存｜S3 **直接移除 `flowix-kanban`**｜S4 先做最小验证。
- Flowix 放弃原因（实测）：视图 filter 语法不明、`create` 固定落 `Untitled.md`、MCP 写通道不可用、CLI 无 `collection write`。
- 最小验证通过：表「日程任务库」11 字段、写入 3 条（事件 / 任务 / 习惯）、单条回读 ✓、整表 CSV ✓、批量更新状态 ✓。
- 新增 `adapters/library-board.md`；注册表能力矩阵与分发顺序更新为 `local-md → library-board → library → feishu-calendar`。

### P1–P3 视图层

- 决策：P1A 单页 Tab 切换｜P2B 事件为主 + 任务截止小标记｜P3B 按钮版（不做拖拽）。
- 数据页「日程工作台」，与「日程任务库」建立 page↔database 关系。

---

## 版本托管 · 2026-11-25 / 11-26

- **2026-11-25**：建 GitHub 版（专有 LICENSE、`.gitignore` / `.gitattributes`、README）并 `git init` + 首提交 + 标签 `v2.0.0`。
- **2026-11-26**：推送完成，仓库 `6e7e44f` + `v2.0.0`，本地与远端同步（私有仓库）。

---

## 文档与其他变更（不升版）


- **2026-12-05**：frontmatter 补齐 T3 字段（`summary` / `examples_zh` / `examples_en`），草稿经周老师改定后写入；同步 `check_skill --stage publish` 通过。不升版本号。
- **2026-12-04**：frontmatter 增 `visibility: open`（`license: MIT` 不变）。周老师口径：本技能为**开源许可**，当前仅以私有仓库做内部沉淀测试，**稳定版计划开源分发**。不升版本号。
- **2026-12-04**：补建本 CHANGELOG。

---

## 记录缺口

- `v0.x` 期间的具体版本号与创建日期未登记；本表以 2026-10-29 的 PRD 梳理为界。
- Flowix 视图 filter 语法、date 是否驱动日历视图，标注为「待客户端实测」，未见闭环记录。
