---
name: zys-schedule-planner
slug: zys-schedule-planner
display_name: 周永三日程规划
displayName: 周永三日程规划
display_name_en: ZYS Schedule Planner
description: 周永三日程规划技能（规划内核 + 可插拔分发的架构）。This skill should be used whenever the user's message mentions scheduling or task planning in any form — 日程/日历/安排/排期/计划/行程/复盘/待办/任务/看板/WIP or phrases like 排入日程/加入日程/新增日程/改日程/调日程/帮我安排/这周怎么排/记一下日程/查日程/这周要做什么/把任务放进看板/标记完成. Also covers the case where the user directly dumps a day's or several days' arrangements as a bare list or note (e.g. 「明天9:00见客户，11:00复盘会，下午写方案」) even with no scheduling keyword at all — such raw schedule feeds are a first-class trigger, handle via the normal planning flow without asking whether to use this skill. Distinguishes events (fixed time slots) from tasks (deadlines + status flow): events go to calendar-type adapters, tasks go to kanban-type adapters. Covers new/modified/rescheduled events, whole-day planning, prioritization, conflicts, habit plans, WIP limits, and PDCA weekly reviews. Contains an intent gate that routes pure Feishu calendar reads/writes to lark-calendar. Outputs go to chat, local markdown archive, 资料库 (mobile doc version), and optionally Feishu calendar — dispatched through a pluggable adapter registry ordered by failure cost.
description_zh: 周永三日程规划：以科学方法论（四象限／MoSCoW／PDCA／看板法+WIP）做排程与任务规划，再经可插拔适配器分发到飞书日历、资料库（文档版与看板日历页）、本地归档；覆盖新增、改期、删除、查询、复盘与任务流转。
description_en: A planning core plus pluggable delivery adapters. Applies Eisenhower matrix, MoSCoW, energy-curve slotting, PDCA weekly review and kanban WIP limits, then dispatches events and tasks to calendar-type and kanban-type adapters ordered by failure cost.
category: productivity
version: 2.0.0
author: 周永三
license: MIT
visibility: open            # 开源许可：暂以私有仓库内部沉淀，稳定版计划开源分发
summary: 周永三日程规划：以四象限／MoSCoW／PDCA／看板 WIP 做排程与任务规划，再分发到飞书日历、资料库与本地归档。
examples_zh:
  - 明天9:00见客户，11:00复盘会，下午写方案
  - 这周怎么排
  - 把这几件事放进看板
examples_en:
  - Plan my day: client meeting at 9, review at 11, proposal writing in the afternoon
  - How should I schedule this week?
  - Add these tasks to the kanban
agent_created: true
---

# 周永三日程规划（ZYS Schedule Planner）

> 技能版本 **2.0.0** · 展示名：**周永三日程规划**（ZYS Schedule Planner）
> **架构**：规划内核（与渠道无关）+ 可插拔分发的适配层。
> **核心不是某个日历的写入器**，而是"用方法论把事排明白"的能力；日历、看板、本地、资料库都只是出口。

## 概述

为周老师（保险顾问 / OPC圈深圳站主理人）提供日程与任务规划：以四象限、MoSCoW、精力曲线、时间块、番茄、**看板法 + WIP 限制**、**PDCA 周复盘**为基础，产出可直接执行的时间线与任务流。

统一产物分三类：**事件（event）**、**任务（task）**、**习惯（habit）**。事件进日历类渠道，任务进状态看板类渠道（详见 `references/model.md`）。

## 四层架构（分层纪律不可破）

| 层 | 文件 | 职责 | 禁止 |
| --- | --- | --- | --- |
| **L1 规划内核** | `references/methods.md`、`references/output-spec.md` | 方法论、裁决、负载与 WIP 校验、输出表达 | **不得出现任何渠道名** |
| **L2 统一产物模型** | `references/model.md` | event/task/habit 三类对象、幂等键、状态机、双轨分流 | 不得含渠道私有字段 |
| **L3 适配器** | `references/adapters/*.md` | 把统一对象翻译为渠道格式 | 不得含裁决逻辑 |
| **L4 调度** | `references/adapters/_registry.md`、`references/checklist.md` | 能力矩阵、分发顺序、失败链、自检 | — |

**扩展判据**：接入新渠道 = 新增 1 个 adapter 文件 + 注册表 1 行；**L1/L2 必须零改动**。

## 意图闸门（宽触发后的第一步）

| 用户意图 | 路由 | 处理方式 |
|----------|------|----------|
| **裸日程投喂**（一天/数天清单、口头记录，可能无关键词） | **本技能** | 直接进 A 排程，**不反问"要不要规划/用哪个技能"**；写入仍走确认制 |
| 纯飞书日历读/写（查明天、改会议时间、删日程） | `lark-calendar` 技能 | 直接移交，本技能不出方案、不归档 |
| 日程/任务规划、取舍、冲突、习惯、复盘 | **本技能** | 走对应流程 |
| **任务流操作**（"这周要做什么""放进看板""标记完成"） | **本技能**（双轨判定为 task） | 走 A/D 流程，落看板类渠道 |
| 规划 + 写入渠道 | **本技能** | 出事件卡 → 确认 → 按注册表顺序分发 |
| 闲聊中顺带提到"日程"（转述他人、无操作诉求） | 不执行 | 简短回应 |

## 上下文加载（两项，缺一不可）

### 1）profile 解析（五级，不写死路径）

1. 用户本轮明确给出的路径；
2. 环境变量 `ZYS_SCHEDULE_PROFILE`（绝对路径）；
3. 当前工作区相对路径：`01-日程管理/记忆/profile.md`（迁移后为 `01-工作规划/日程管理/记忆/profile.md`）；
4. 家目录兜底：`~/Documents/WorkBuddy/NagiHikaru/01-日程管理/记忆/profile.md`（**不得写死用户名或盘符**）；
5. 全部未命中 → **先询问补齐，不得凭默认假设规划**。

`profile.md` 所在目录同时承载 `待补归档.md`，两者随 profile 一起迁移。

### 2）渠道启用状态

读 `references/adapters/_registry.md` §七。`local-md` 必开不可关；其余按用户启用情况调用，未启用不得调用。

**约束优先级**：**L1 用户当次指令 > L2 profile > L3 技能默认规则**；被覆盖时须在输出中提示差异。

## 执行模式：两阶段确认制

凡涉及写入的场景（任何渠道），一律两阶段，**禁止未经确认跑完全链路**：

**阶段一 · 理解与确认（零 IO）**

1. 读 profile → 完成裁决；
2. 输出**理解陈述** + **统一事件卡**，字段九项：标题、**对象类型（event/task/habit）**、起止或截止、地点、描述要点、提醒档位、是否含视频会议（默认免）、**目标渠道**、**幂等键**；
3. 渠道无原生提醒能力时，卡内须注明「该渠道无原生提醒」；
4. **暂停**，问「确认执行，还是需要调整？」——要调整则回到第 2 步重出卡。

**阶段二 · 分发执行（仅确认后）**

1. 顺序：`local-md` → `library-board` → `library` → `feishu-calendar`（失败成本升序）；
2. 按对象类型过滤渠道（event 不进看板，task 不进日历事件）；
3. 每步完成即报进度（`本地✓ → 资料库✓ → 看板✓ → 飞书✓`），不攒到最后；
4. 单渠道失败不整链重来；`local-md` 失败属严重故障须先解决；
5. 收尾：结果汇总 + **五项自检**（`references/checklist.md`）。

**快速通道**：用户说「直接排 / 不用确认」时跳过暂停，但事件卡仍须完整展示，并输出「按上卡执行，开始分发」。模糊表述（如「快点」）不得自行判定为快速通道。

## 触发场景与流程

### A. 日程与任务排布

1. 收集条目；缺时长/截止的按经验估算并标「待确认」；
2. 四象限排序；≥5 项或"做不完"语境时追加 MoSCoW；
3. **双轨判定**（`model.md` §一）：event / task / habit；
4. 时段匹配（event 按精力曲线落位；task 按截止日与优先级排序）；
5. **负载校验**（深度 ≤6h、硬任务 ≤5 项）+ **WIP 校验**（进行中 ≤3）；
6. 生成输出（`references/output-spec.md`）；
7. 两阶段分发。

### B. 优先级取舍

1. 逐项确认截止与错过后果；2. 四象限 → MoSCoW，出「今天必做 / 顺延 / 可放弃」三档；3. 每项一句理由 + 可行时间线；4. 需要归档时走确认制。

### C. 冲突调整

1. 列冲突双方的时间、重要度、可移动性；2. 给 1 推荐 + 1 备选；3. 输出新时间线并标注变更项；4. 归档。

### D. 习惯养成与周复盘（PDCA）

- **习惯**：拆最小步骤 → 嵌固定时段 → 前两周渐进计划 → 作为 `habit` 落看板长期跟踪。
- **周复盘（C + A）**：
  1. **C1 取数**：本周归档 + 看板「完成」列；
  2. **C2 对比**：完成 / 未完成 / 新增三组；
  3. **C3 归因**：估时偏差 / 优先级误判 / 外部打断 / 精力错配，只写原因不写流水账；
  4. **A 标准化**：写明调整了什么规则并落到 `profile.md` / 输出规范 / 模板之一；无改动须显式「本次无需调整」；
  5. **P 下周**：Must ≤ 3 项 + 容量预估；
  6. 归档 `日志/周回顾_YYYY-Www.md`。

## 多渠道输出

- **对话内**：行式时间线 + 任务清单，即读即改。
- **本地**：长期资产与决策溯源（兜底底座）。
- **移动阅读版**：只留结论与注意事项，**不写决策过程**。
- **状态看板**：任务/习惯的状态流转（未开始→进行中→完成）。
- **日历**：事件的时间点与原生提醒（唯一具备原生提醒的渠道）。

## references 索引（按需读取，勿一次全读）

| 文件 | 层 | 内容 | 何时读 |
| --- | --- | --- | --- |
| `references/methods.md` | L1 | 三时间尺度、五种基础方法、看板+WIP、PDCA、裁决管线 | 每次规划前 |
| `references/output-spec.md` | L1 | 双轨输出格式、生活时间、缓冲、红线、负载与 WIP 上限 | 生成输出前 |
| `references/model.md` | L2 | 三类对象、字段定义、幂等键、状态机、双轨分流 | 判定对象类型时 |
| `references/adapters/_registry.md` | L4 | 能力矩阵、分发顺序、失败链、幂等、接入新渠道步骤 | 分发前 |
| `references/adapters/local-md.md` | L3 | 本地归档结构、命名拆分、日志判据 | 写本地时 |
| `references/adapters/library-board.md` | L3 | 任务状态流 + 日历视图（表已建，含字段 ID 与写入格式） | 写任务/习惯时 |
| `references/adapters/library.md` | L3 | 四步链、降级、待补清单 | 写移动版时 |
| `references/adapters/feishu-calendar.md` | L3 | 八条写入规范、授权自愈、回读 | 写飞书时 |
| `references/checklist.md` | L4 | 五项自检、十一条红线、一致性判定、快速通道、复盘自检 | 收尾时 |

## 已知限制（不得假装具备）

1. **`library-board` 已具备完整视图**——数据表「日程任务库」+ 数据页「日程工作台」（看板/日历双视图）均已建成并绑定；页面的真实渲染与交互依赖资料库 iframe 运行时，**尚未在真实访问端逐一验证**，异常请反馈。
2. **资料库容量与限流**——单表 10,000 行 / 50 列；页 SDK 20 QPS、表 30 QPS；批量写单次 1–100 条，需分批。
3. **看板/日历需自绘**——非平台原生视图组件，交互体验取决于页面实现；移动端拖拽待实测。
4. **页面发布需 admin 权限**。
5. **`flowix-kanban` 已于 2026-10-31 移除**——原因：视图 filter 语法不明、`create` 无法指定文件名、MCP 写通道不可用、CLI 无 collection 写。文件留存于 `~/.workbuddy/_recycle/zys-schedule-planner_v2_replaced_20261031/`，Flowix 修复后可参考重建。

## 版本范围

- **v2.0.0（当前）**
  - 四层架构（L1 内核 / L2 模型 / L3 适配器 / L4 调度）；
  - 三类对象 event/task/habit + 幂等键；
  - 适配器：`local-md`、`library-board`（数据表 + 看板/日历页）、`library`、`feishu-calendar`；
  - 方法论：四象限 / MoSCoW / 精力曲线 / 时间块 / 番茄 / GTD + **看板法 + WIP ≤3** + **PDCA 周复盘**；
  - 能力矩阵驱动 + 失败成本升序分发 + 失败链隔离。
- v2.1（规划）：习惯卡片增强、看板卡片内联编辑、日历周视图。
- v3（预留）：系统日历适配器（iOS/Android）、清单类工具适配器、早间自动排程推送、CRM 联动。

---

## 变更记录

> 每次改版本在此**新增一条**（新的在上）；与根目录 `CHANGELOG.md` 顶版保持同步。

- **2.0.0**（2026-10-31）：**架构分层**：L1 内核（`methods` / `output-spec`，不含渠道名）｜L2 模型（`model.md`：三类对象 + 幂等键）｜L3 适配器（`local-md` / `library-board` / `libr
- **1.0.0**（2026-10-31）：frontmatter 补齐 T2/T3 字段，`version: 1.0.0`，`quick_validate.py` 通过。

> 完整迭代说明见 `CHANGELOG.md`。
