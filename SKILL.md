---
name: zys-schedule-planner
slug: zys-schedule-planner
display_name: 日程秘书
displayName: 日程秘书
display_name_en: Schedule Planner
description: 日程秘书：以科学方法论做排程与任务规划，再经可插拔适配器分发到本地归档、宿主看板/文档与日历渠道。This skill should be used whenever the user's message mentions scheduling or task planning in any form — 日程/日历/安排/排期/计划/行程/复盘/待办/任务/看板/WIP or phrases like 排入日程/加入日程/新增日程/改日程/调日程/帮我安排/这周怎么排/记一下日程/查日程/这周要做什么/把任务放进看板/标记完成. Also covers the case where the user directly dumps a day's or several days' arrangements as a bare list or note (e.g. 「明天9:00见客户，11:00复盘会，下午写方案」) even with no scheduling keyword at all — such raw schedule feeds are a first-class trigger, handle via the normal planning flow without asking whether to use this skill. Distinguishes events (fixed time slots) from tasks (deadlines + status flow) — events go to calendar-type adapters, tasks go to kanban-type adapters. Covers new/modified/rescheduled events, whole-day planning, prioritization, conflicts, habit plans, WIP limits, and PDCA weekly reviews. Outputs go to chat, local markdown archive, host board/document, and optionally calendar channels — dispatched through a pluggable adapter registry ordered by failure cost.
description_zh: 日程秘书：以科学方法论（四象限／MoSCoW／PDCA／看板法+WIP）做排程与任务规划，再经可插拔适配器分发到本地归档、宿主看板与文档、日历渠道；覆盖新增、改期、删除、查询、复盘与任务流转。
description_en: A planning core plus pluggable delivery adapters. Applies Eisenhower matrix, MoSCoW, energy-curve slotting, PDCA weekly review and kanban WIP limits, then dispatches events and tasks to calendar-type and kanban-type adapters ordered by failure cost.
category: productivity
version: 2.5.0
author: 周永三
license: MIT
visibility: open            # 开源许可（MIT）；仓库已转公开
summary: 日程秘书：以四象限／MoSCoW／PDCA／看板 WIP 做排程与任务规划，再分发到本地归档、宿主看板与文档、日历渠道。
author_url: https://zhouyongsan.cn
author_email: izhouyongsan@agent.qq.com
tags: [日程, 任务规划, 看板, PDCA, WIP, 时间管理]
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

# 日程秘书（ZYS Schedule Planner）

> 技能版本 **2.5.0** · 展示名：**日程秘书**（ZYS Schedule Planner）
> **架构**：规划内核（与渠道无关）+ 可插拔分发的适配层。
> **核心不是某个日历的写入器**，而是"用方法论把事排明白"的能力；日历、看板、文档、本地都只是出口。

## 概述

为目标用户提供日程与任务规划：以四象限、MoSCoW、精力曲线、时间块、番茄、**看板法 + WIP 限制**、**PDCA 周复盘**为基础，产出可直接执行的时间线与任务流。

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
| 纯飞书日历读/写（查明天、改会议时间、删日程） | `lark-cli calendar`（`lark-calendar` 技能为其封装） | 直接移交，本技能不出方案、不归档 |
| 日程/任务规划、取舍、冲突、习惯、复盘 | **本技能** | 走对应流程 |
| **任务流操作**（"这周要做什么""放进看板""标记完成"） | **本技能**（双轨判定为 task） | 走 A/D 流程，落看板类渠道 |
| 规划 + 写入渠道 | **本技能** | 出事件卡 → 确认 → 按注册表顺序分发 |
| 闲聊中顺带提到"日程"（转述他人、无操作诉求） | 不执行 | 简短回应 |

## 第 0 步 · 首次配置（未配置时**先做这个，别做别的**）

### 判定是否已配置

先看是否已配置，**不要猜任何目录**：

```bash
python scripts/onboard.py --status
```

- 输出「✅ 已配置」→ 跳到「上下文加载」；
- 输出「⚠️ 未配置 / 尚未指定日程目录」→ **进入下面的向导**。

> **禁止**：不要去扫 `~/Documents`、当前工作区或任何预设目录找 `profile.md`。本技能**不知道**用户数据在哪，直到用户告诉它。

### 触发时机

| 场景 | 处理 |
| --- | --- |
| 用户问「这个技能怎么用 / 怎么配置」 | 直接进向导 |
| 用户第一次投喂日程 | **先做向导**，配完再排程（不要边问边排） |
| 用户说「改配置」 | 重走向导（已答项带入当前值） |

### 交互方式（按宿主能力三级降级）

| 级 | 条件 | 做法 |
| --- | --- | --- |
| **L1** | 宿主有交互卡片（如 WorkBuddy 的选择卡片工具） | 用卡片：单选/多选按钮 |
| **L2** | 无卡片能力 | **编号选项文本**，允许用户回「1、3」或一句话 |
| **L3** | 用户跳过、只想赶紧开始 | **只强制问第 1 步**，其余取默认；首次输出顶部标注「⚠️ 使用默认配置，说『改配置』可调整」 |

### 向导四步

**第 0 步 · 识别宿主（不问，自动判）**

从运行环境判断当前 Agent 宿主，写入 `host`：

| 宿主 | 值 |
| --- | --- |
| WorkBuddy | `workbuddy` |
| 豆包工作 | `doubao` |
| 千问办公 | `qwen` |
| 判断不出 | `unknown`（此时问一句「你现在用的是哪个产品？」） |

**第 1 步 · 日程存哪儿（必答，无默认）**

> 「日程秘书会把你的每天安排存成普通的 Markdown 文件，放在你电脑的一个文件夹里，随时能打开看、也能自己改。
> 请给一个文件夹位置。建议新建一个，比如桌面的「我的日程」。
> 直接回我路径就行，例如 `D:\我的日程`。」

收到路径后立即执行（**这是唯一允许在确认前写盘的动作**——它只是建目录）：

```bash
python scripts/onboard.py --set-host <识别到的宿主>
python scripts/onboard.py --init-home "<用户给的路径>"
```

脚本会自动建 `归档 / 日志 / 记忆 / 备份`，写 `config.json`、指针 `user-config.json`、`记忆/profile.md`。
若报「不可写 / 无法创建」→ 把原因原样转告用户，请其换位置，**不要自行换路径**。

**第 2 步 · 要不要同步到别处（多选，可全不选）**

> 「日程存好之后，要不要再同步一份到别的地方？可以多选，也可以都不选——不选就只存本地。」

| 选项 | 文案 | 处理 |
| --- | --- | --- |
| A | 保存到 **{{当前宿主}}工作台**，手机也能看、能勾完成 | 仅当宿主为 WorkBuddy/豆包/千问时出现；开启后**建表动作单独确认** |
| B | 同步到**飞书日历**（支持原生提醒） | 执行入口是飞书 CLI（`lark-cli`，已装+已授权即可用；**飞书连接器为等价备选**）。先跑 `scripts/check_feishu_cli.py`：`READY` 可启用；`NOT_READY` 走授权自愈（**不是未启用**）；`NOT_INSTALLED` 才记 `disabled` 并如实告知 |
| C | 同步到**企业微信日历** | 需企业微信 CLI（`wecom-cli` ≥1.2.1 已授权）；未装/未授权则如实告知并记 `disabled` |
| D | 同步到**钉钉日历** | 需钉钉 CLI（`dws` 已登录）；未装/未登录则如实告知并记 `disabled` |
| E | 都不要，只存本地 | — |

执行：

```bash
python scripts/onboard.py --enable-channel <渠道名>
```

- 选 A 且用户同意现在建 → 走 `workbuddy-html` 建表建页，回执后用 `--set-channel-key` 写入资源 ID；
- 选 A 但用户说以后再说 → 保持 `enabled` 但 `status=pending`，首次排程时再提示；
- 选 C/D → 脚本会提示「仅为设计骨架，不会被调用」，**如实转告，不要承诺可用**。

**第 3 步 · 作息习惯（给默认值，可跳）**

> 「最后问几句作息，排日程时会避开你的休息时间。不想答直接说『用默认』。」

| 问 | 默认 |
| --- | --- |
| 几点起床 | 08:00 |
| 三餐时间 | 08:00 / 12:00 / 18:30 |
| 中午午休吗 | 不午休 |
| 晚上几点必须收尾 | 23:30 |
| 哪个时段最专注 | 下午到晚上（`afternoon_evening`） |

```bash
python scripts/onboard.py --set-work-hours '{"wake":"07:30","nap":true,"cutoff":"23:00","focus":"morning"}'
```

**第 4 步 · 收尾**

输出一张配置摘要（`--status` 的输出可直接用），并说一句：

> 「配置好了。以后直接说『明天9点见客户』这类话就行。想改设置随时说『改配置』。」

### 向导纪律

1. **不要一次抛五个问题**——按步来，每步等回答；
2. **不要用专业术语**——说「文件夹」不说 `local_root`，说「同步到别处」不说 `adapter`；
3. **不要假装已配置**——`--status` 没绿就不能进入排程；
4. **用户中途说「先这样」**——保存已答部分，缺失取默认，明确告知哪些是默认值。

## 上下文加载（配置已就绪后）

### 1）读配置（单一来源，不再分级猜路径）

```bash
python scripts/onboard.py --status --json     # 机器可读：home / host / channels / work_hours
```

- 日程根目录解析顺序**只有三步**：环境变量 `ZYS_SCHEDULE_HOME` → 技能目录 `user-config.json` 的 `home` → 报错引导。
- 全部配置在 `<home>/config.json`；人读偏好在 `<home>/记忆/profile.md`（用户可手改）。
- **`local-md` 的归档根 = `config.json` 的 `home`**，其下有 `归档/`、`日志/`、`记忆/`、`备份/`。

### 2）渠道启用状态

读 `config.json` 的 `channels`：

- `local-md` 恒为开启，不可关；
- 其余按 `channels.<name>.enabled` 判断；`status=unavailable`（未实测骨架）**一律不得调用**；
- 未启用 ≠ 失败：只需一句话说明「该渠道未开启」，不登记待补。

**约束优先级**：**L1 用户当次指令 > L2 `config.json` / `profile.md` > L3 技能默认规则**；被覆盖时须在输出中提示差异。

### 3）飞书通道的 CLI 路径判据（云电脑 / 无连接器环境）

`feishu-calendar` / `feishu-task` 的**执行入口是 `lark-cli`**，不是连接器专有调用。桌面端的「飞书连接器」只是把 CLI 装好并授权好的便捷外壳；云电脑 / 沙箱没有连接器面板时，只要 CLI 已装已授权，两个渠道同样可用。

分发前必跑三态判据：

```bash
python scripts/check_feishu_cli.py            # 人读三态；--json 结构化；--quiet 只出状态词
```

| 输出 | 判定 | 处理 |
| --- | --- | --- |
| `READY` | CLI 已装、用户授权可用（`needs_refresh` 也算 READY，调用时自动刷新） | 按适配器命令分发（`--as user`） |
| `NOT_READY` | CLI 已装，授权缺失 / 过期 | **属「授权过期」不是「未启用」**——走适配器「授权自愈」：`auth login --no-wait` 取链接 → 展示二维码 → 结束本轮；不得跳过该渠道 |
| `NOT_INSTALLED` | 找不到 `lark-cli` | 才是「依赖未装」——按未启用口径说明，不登记待补 |

退出码：0=READY，2=NOT_READY，3=NOT_INSTALLED。

> **连接器不是依赖**：企微 / 钉钉同理——真实依赖是 `wecom-cli`（≥1.2.1 已授权）/ `dws`（已登录）；连接器只是便捷外壳。

## 执行模式：两阶段确认制

凡涉及写入的场景（任何渠道），一律两阶段，**禁止未经确认跑完全链路**：

**阶段一 · 理解与确认（零 IO）**

1. 读 `config.json`（home / host / channels / work_hours）与 `记忆/profile.md` → 完成裁决；
2. 输出**理解陈述** + **统一事件卡**，字段九项：标题、**对象类型（event/task/habit）**、起止或截止、地点、描述要点、提醒档位、是否含视频会议（默认免）、**目标渠道**、**幂等键**；
3. 渠道无原生提醒能力时，卡内须注明「该渠道无原生提醒」；
4. **暂停**，问「确认执行，还是需要调整？」——要调整则回到第 2 步重出卡。

**阶段二 · 分发执行（仅确认后）**

1. 顺序：**兜底层** `local-md` → **宿主看板层**（当前宿主对应的 board）→ **宿主文档层** `workbuddy-md` → **通道层**（`feishu-calendar` / `feishu-task`，按启用与对象类型）；层间串行、层内按失败成本升序；
2. 按对象类型过滤渠道（event 不进看板，task 不进日历事件）；
3. 每步完成即报进度（`本地✓ → 看板✓ → 文档✓ → 日历✓`），不攒到最后；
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
| `references/output-spec.md` | L1 | 双轨输出格式、缓冲、红线、负载与 WIP 上限 | 生成输出前 |
| `references/model.md` | L2 | 三类对象、字段定义、幂等键、状态机、双轨分流 | 判定对象类型时 |
| `references/adapters/_registry.md` | L4 | 分层矩阵、分发顺序、失败链、幂等、接入新渠道步骤 | 分发前 |
| `references/adapters/local-md.md` | L3 | 本地归档结构、命名拆分、日志判据 | 写本地时 |
| `references/adapters/workbuddy-board.md` | L3 | 看板主渠道：首次配置、字段、读写命令、WIP 联动 | 写任务/习惯时 |
| `references/adapters/workbuddy-board-page.md` | L3 | 看板/日历页实现参考（时间轴、定位算法、ES5 约束） | 改页面时 |
| `references/adapters/workbuddy-md.md` | L3 | Markdown 文档版：四步链、降级、待补清单 | 写移动阅读版时 |
| `references/adapters/feishu-calendar.md` | L3 | 八条写入规范、授权自愈、回读 | 写飞书日历时 |
| `references/adapters/feishu-task.md` | L3 | 飞书任务：两态 todo/done、WIP 降级、幂等与时区坑 | 写飞书任务时 |
| `references/adapters/wecom-calendar.md` | L3 | 企业微信日历（实测）：`YYYY-MM-DD HH:mm:ss`、提醒秒、`--schedule-ids` | 写企微日历时 |
| `references/adapters/wecom-todo.md` | L3 | 企业微信待办（实测）：`proceed/finished`、`finish` 须 `finished_all:true` | 写企微待办时 |
| `references/adapters/dingtalk-calendar.md` | L3 | 钉钉日历（实测）：RFC3339、`--event` 非 `--event-id`、**自动建钉钉会议**、`--yes` | 写钉钉日历时 |
| `references/adapters/dingtalk-todo.md` | L3 | 钉钉待办（实测）：仅 `isDone`、有 `priority`、`+search --query` | 写钉钉待办时 |
| `references/adapters/doubao-board.md` | L3 | 豆包工作看板骨架（**未启用·待实测**） | 同上 |
| `references/adapters/qwen-board.md` | L3 | 千问办公看板骨架（**未启用·待实测**） | 同上 |
| `references/checklist.md` | L4 | 五项自检、红线、一致性判定、快速通道、复盘自检 | 收尾时 |

**模板与脚本**：`scripts/onboard.py`（**首次配置向导**：建目录/写配置/改作息/查状态）、`scripts/board_config.py`（看板资源 ID 读写）、`scripts/gen_feishu_payload.py`（飞书时间换算）、`scripts/check_feishu_cli.py`（飞书 CLI 三态判据）、`assets/schedule_board.html`（看板页源）、`assets/profile.template.md`（偏好项参考，正常无需手改）。

## 已知限制（不得假装具备）

1. **`workbuddy-board` 需首次配置**——数据表与数据页须先用 `workbuddy-html` 技能建成，再用 `scripts/board_config.py` 写入资源 ID；未配置时该渠道不可用（不是失败，是未就绪）。
2. **两个通道/看板仅骨架**——`doubao-board`、`qwen-board` 均标注「未启用（待实测）」，**一律不得调用**；调用即违反红线。
3. **library 接口版本敏感**——`workbuddy-board` 与 `workbuddy-md` 依据 library `5.13.x` 的 `database/` 与 `doc/` 模块路径；library 若再次重构脚本布局，命令将失效，须按新版 `entry.md` 重写。
4. **资料库容量与限流**——单表 10,000 行 / 50 列；页 SDK 20 QPS、表 30 QPS；批量写单次 1–100 条，需分批。
5. **看板/日历需自绘**——非平台原生视图组件，交互体验取决于页面实现；移动端拖拽未实现（按 P3-B 用按钮）。
6. **页面发布需 admin 权限**。

## 版本范围

- **v2.5.0（当前）**
  - **飞书通道去连接器化**：`feishu-calendar` / `feishu-task` 依赖表述由「飞书连接器」校正为「**`lark-cli` 已装+已授权即可用；连接器为等价备选**」——云电脑 / 沙箱无连接器面板也能用。
  - **新增 `scripts/check_feishu_cli.py`**（三态判据：READY / NOT_READY / NOT_INSTALLED；`needs_refresh` 计 READY）。
  - 能力矩阵新增 **`transport` 列**（cli / library / fs），口径统一为「CLI 优先」（企微 `wecom-cli`、钉钉 `dws` 同步）。
  - 补「删除参数差异 + 回读语义（cancelled / not_found / 搜索延迟）」与 refresh token 7 天运维提示。
  - 修残留：「唯一支持原生提醒的渠道」「企业微信日历未实测骨架」「宿主以 profile §五 为准」等过时表述。
- v2.4.0（2026-12-16）
  - **四个渠道转正（实测）**：`wecom-calendar`、`wecom-todo`（新增）、`dingtalk-calendar`、`dingtalk-todo`（新增）。
  - 关键实测：企微待办 `status` 为 `proceed`/`finished`（**无「未开始」**），`finish` 必须带 `finished_all:true`；钉钉待办仅 `isDone` 布尔但有 `priority`；钉钉日历 `+create` **自动建视频会议**、`+update` 用 `--event` 且必须 `--yes`；企微日程时间格式为 `YYYY-MM-DD HH:mm:ss`（非时间戳）、提醒单位为秒。
  - 骨架名单 4 → **2**（仅剩 `doubao-board` / `qwen-board`）；能力矩阵新增 `wecom-todo` / `dingtalk-todo` 两行。
- v2.3.0（2026-12-16）：`feishu-task` 转正（实测：仅 todo/done；幂等键接受中文；due 为 UTC 零点毫秒；必须带 `--assignee`）。
  - **`feishu-task` 转正**：由「未启用·待实测」骨架转为启用渠道——实测创建/更新/完成/重开/提醒/回读/删除全通。
  - 实测结论：`status` **仅 `todo`/`done`**（**无「进行中」**）→ WIP 校验降级归口 `workbuddy-board` 或 `local-md`；**`idempotency_key` 接受中文**（与日历相反）；`due` 为 **UTC 零点毫秒**（与日历秒级+Asia/Shanghai 不同）；必须带 `--assignee` 才进「我的任务」。
  - 能力矩阵同步：`feishu-task` 的 `status` 标 ◐、`tags` ✗（无字段）；骨架名单由 5 个减为 **4 个**。
- v2.2.0（2026-12-14）：零预设 + 首次配置向导；`scripts/onboard.py`；配置单一来源 `<日程根>/config.json`；卡片三级降级。
  - **零预设**：删除全部预设目录猜测（不再扫当前工作区、家目录或任何作者结构）；发布版不含任何作者路径。
  - **首次配置向导**：未配置时先向导后排程——① 存哪儿（必答）② 同步到哪些渠道（可全不选）③ 作息（可跳）；新增 `scripts/onboard.py`。
  - **配置单一来源**：`<日程根>/config.json`（home / host / channels / work_hours）+ 技能目录 `user-config.json` 指针；环境变量由旧名更至 `ZYS_SCHEDULE_HOME`（语义从「指向偏好文件」改为「指向日程根目录」）。
  - **卡片三级降级**：宿主卡片 → 编号选项 → 仅问第 1 步并标注默认配置。
  - 适配器渠道判据改读 `config.json` 的 `channels`。
- v2.1.0（2026-12-13）：更名「日程秘书」；宿主 × 通道 二维四层；`workbuddy-board` / `workbuddy-md` 改名；脱敏 + 配置化 + 接口对齐 library 5.13.x；5 个骨架。
- v2.0.0（2026-10-31）：四层架构、event/task/habit 三类对象、能力矩阵与失败链。
- v2.6（规划）：剩余两个宿主看板骨架（豆包 / 千问）转实测、宿主自动探测。

---

## 变更记录

> 每次改版本在此**新增一条**（新的在上）；与根目录 `CHANGELOG.md` 顶版保持同步。

- **2.5.0**（2026-12-17）：**飞书通道去连接器化（CLI 优先）**。① 依赖口径：`feishu-calendar` / `feishu-task` 改「`lark-cli` 已装+已授权即可用；飞书连接器为等价备选」；② 新增 `scripts/check_feishu_cli.py`（READY/NOT_READY/NOT_INSTALLED 三态，`needs_refresh` 计 READY）；③ `_registry.md` 能力矩阵增 `transport` 列（cli/library/fs），企微/钉钉口径统一为 CLI 优先；④ 补删除参数差异（`events delete --need-notification false` 不接受 `--yes`；`+delete` 才 `--yes`）与回读语义（cancelled / not_found 1470404 / 搜索索引延迟），补 refresh token 7 天提示、`whoami --json` 取 open_id；⑤ 修残留：唯一提醒渠道、企微「未实测骨架」、宿主以 profile §五 为准。
- **2.4.0**（2026-12-16）：**四个渠道转正（实测）**——`wecom-calendar`、`wecom-todo`（新增）、`dingtalk-calendar`、`dingtalk-todo`（新增）。实测要点：企微待办 `proceed/finished` 两态、`finish` 须 `finished_all:true`（否则不生效）、无「未开始」；钉钉待办仅 `isDone` 布尔 + `priority` 10/20/30/40、`+search --query`；钉钉日历 `+create` 自动建钉钉会议、`+update` 用 `--event` 需 `--yes`；企微日程时间 `YYYY-MM-DD HH:mm:ss`、提醒为秒、`get --schedule-ids` 复数。骨架名单 4→2（只剩豆包/千问）；能力矩阵增 `wecom-todo` / `dingtalk-todo` 两行；`onboard.py` 的 `UNVERIFIED` 同步收窄。
- **2.3.0**（2026-12-16）：**`feishu-task` 转正（实测）**——从「未启用·待实测」骨架转为启用渠道。实测：创建/更新/完成/重开/提醒/回读/删除全通；`status` 仅 `todo`/`done`（无「进行中」，WIP 降级归口看板或本地）；`idempotency_key` 接受中文；`due` 是 UTC 零点毫秒；必须带 `--assignee` 才进「我的任务」；`tags` 无字段。注册表骨架名单 5→4 个。
- **2.2.0**（2026-12-14）：**零预设 + 首次配置向导**。删除 profile 五级解析（不再扫当前工作区/家目录/作者目录结构）；新增 `scripts/onboard.py` 与「第 0 步 · 首次配置」四步向导；配置改单一来源 `<日程根>/config.json` + 指针 `user-config.json`；环境变量改为 `ZYS_SCHEDULE_HOME`（旧名已弃用）；卡片能力三级降级；渠道判据改读 `channels`。
- **2.1.0**（2026-12-13）：**更名 + 脱敏 + 配置化 + 接口对齐**。中文名改「日程秘书」（ID / slug / 仓库名不变）；`library-board` → `workbuddy-board`、`library` → `workbuddy-md`；注册表升「宿主 × 通道」二维四层；资源 ID 全部移入配置；命令按 library 5.13.x 重写；新增 `assets/`、`scripts/`、`edition.json` 与 5 个未启用骨架。
- **2.0.0**（2026-10-31）：**架构分层**——L1 内核（`methods` / `output-spec`，不含渠道名）｜L2 模型（`model.md`：三类对象 + 幂等键）｜L3 适配器（`local-md` / `library-board` / `library` / `feishu-calendar`）｜L4 调度（`_registry.md` 能力矩阵 + 失败成本升序）。
- **1.0.0**（2026-10-31）：frontmatter 补齐 T2/T3 字段，`version: 1.0.0`，`quick_validate.py` 通过。

> 完整迭代说明见 `CHANGELOG.md`。
