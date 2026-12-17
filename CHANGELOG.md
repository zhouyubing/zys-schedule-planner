# CHANGELOG · 日程秘书（zys-schedule-planner）

> 版本语义：**major** = 架构分层或对象模型不兼容变更；**minor** = 新增方法／适配器／视图能力；**patch** = 规则纠偏与文档校准。
> **补建说明**：本文件于 **2026-12-04** 按 `SKILL.md`、`references/`、PRD 文档与工作日志回溯补建。技能早期为「简档」（仅 `name` / `description` / `agent_created`），无版本号登记。
> **更名说明**：**自 v2.1.0 起，中文名由「周永三日程规划」改为「日程秘书」**；此前条目保留原名以便追溯。技能 ID / slug / 仓库名不变。

---

---

---

## v2.5.0 · 2026-12-17

**性质**：minor——**飞书通道去连接器化（CLI 优先）**：校正「连接器 = 依赖」的错误表述，新增三态判据脚本，能力矩阵补 `transport` 列。

### 背景

WorkBuddy **云电脑模式**无飞书连接器（官方机制：个人授权票据仅存本地、不上云）。实测：安装官方 `lark-cli` 并授权后，**可正常读写飞书日历 / 任务**。反查技能发现口径写错了——两个适配器执行的命令本来就是 `lark-cli`，飞书连接器只是把 CLI 装好并授权好的便捷外壳。旧表述会让云环境误判「依赖未装 → 未启用」而跳过飞书渠道。

### 变更

- **新增 `scripts/check_feishu_cli.py`**：三态判据——`READY`（CLI 已装 + 用户授权可用；`needs_refresh` 也算 READY，调用时自动刷新）/ `NOT_READY`（授权缺失/过期 → 走自愈，**不是未启用**）/ `NOT_INSTALLED`（找不到 `lark-cli` → 才是依赖未装）。退出码 0 / 2 / 3。
- **`SKILL.md`**：① 版本 2.5.0；② 意图闸门「纯飞书读写」入口改 `lark-cli calendar`（`lark-calendar` 为其封装）；③ 向导第 2 步 B/C/D 改 CLI 口径（B 先跑判据；C 去掉过时的「未实测骨架」）；④ 新增「上下文加载 §3）飞书通道的 CLI 路径判据」；⑤ 模板与脚本补 `check_feishu_cli.py`；⑥ 版本范围 / 变更记录。
- **`_registry.md`**：① 能力矩阵新增 **`transport` 列**（`cli` / `library` / `fs`），依赖列统一为 CLI 优先（飞书 `lark-cli`、企微 `wecom-cli`、钉钉 `dws`）；② 加「连接器不是依赖」说明；③ §三 补飞书 CLI 路径说明；④ §一 通道层条件改「CLI 可用 + 用户启用」；⑤ §三 调度规则 2、§八 启用判据同步；⑥ 修「宿主以 profile §五 为准」→ `config.json` 的 `host`。
- **`feishu-calendar.md`**：头部改 CLI 口径；授权自愈补 **refresh token 7 天**运维提示；§三 补 `primary 日历 id` 与 `whoami --json` 取 open_id；**新增 §五「删除与回读语义」**（`events delete --need-notification false` 不接受 `--yes`；`+delete` 才要 `--yes`；删除后 `get` 仍返回 `cancelled`、窗口搜索 0 才算成功；`+search` 有索引延迟）原 §五/§六 顺延为 §六/§七；修「唯一支持原生提醒的渠道」残留。
- **`feishu-task.md`**：§二 依赖改 CLI 优先（含 task scope 不覆盖日历 scope 的说明）；补 `+create` 返回结构（`data.{guid,...}` 而非 `data.task`）与删除回读（`tasks get` 返回 `not_found` 1470404 即成功）；失败处理改 CLI 口径。
- **`README.md`** / **`assets/profile.template.md`**：依赖表与徽章（2.5.0）同步。

### 未采纳

云电脑经验文档附录中的真实 ID（app_id / open_id / calendar_id）**不进技能文档**——仓库公开，私有标识不入库。

### 验证

- `check_feishu_cli.py` 五分支桩测通过（READY-valid / READY-needs_refresh / NOT_READY / NOT_INSTALLED / 调用异常）；本机实跑输出 `READY`（`needs_refresh` 口径）。
- `check_skill --stage publish` 通过（0 阻断 / 0 敏感）。

---

## v2.4.0 · 2026-12-16

**性质**：minor——**四个渠道由骨架转正**（2 改 + 2 新增）：`wecom-calendar`、`wecom-todo`、`dingtalk-calendar`、`dingtalk-todo`。

### 实测结论（2026-12-16，建测试条后全部清理，回查计数归零）

| 渠道 | 关键事实 |
| --- | --- |
| **企业微信日历** `wecom-calendar` | 时间格式 **`YYYY-MM-DD HH:mm:ss`**（字符串非时间戳）；提醒 `--reminders` 单位**秒**、默认 `[-900]`；回读 `get --schedule-ids`（复数）；`list --begin-time/--end-time` 为查询范围；自动含授权用户本人；需 `wecom-cli` ≥1.2.1（实测 1.3.6，authorized） |
| **企业微信待办** `wecom-todo`（新） | `status` 枚举 **`proceed` / `finished` / `deleted`**——**无「未开始」**（proceed 即进行中）；`finish` **必须带 `finished_all: true`** 才生效（不带返回 items:null 且状态不变）；`deadline` 是对象 `{type: date|datetime, value}`；date 类型默认 18:00 提醒 |
| **钉钉日历** `dingtalk-calendar` | 时间 **RFC3339**（`+08:00`）；`+create` **会自动创建钉钉视频会议**（`onlineMeetingInfo`）；`+update`/`+cancel-event` 用 `--event`（`+get` 用 `--event-id`）；写操作**必须 `--yes`**；默认提前 15 分提醒 |
| **钉钉待办** `dingtalk-todo`（新） | 无 `status`，只有 **`isDone` 布尔**（无进行中）；**有原生 `priority` 10/20/30/40**；`--executors` 必填；`+search` 用 `--query`（`--keyword` 无效）；`+create` 无 `--desc`；已完成待办删除返回 `business error: success=false` |

### 变更

- **新增**：`references/adapters/wecom-todo.md`、`references/adapters/dingtalk-todo.md`（均为实测版）。
- **重写**：`wecom-calendar.md`、`dingtalk-calendar.md`（骨架 → 实测版）。
- `_registry.md`：能力矩阵新增 `wecom-todo` / `dingtalk-todo` 两行；`wecom-calendar`、`dingtalk-calendar` 改实测值；§一 分层总览、§三 分发顺序、§五 骨架名单（**4→2**）、§八 启用状态同步。
- `SKILL.md`：版本 → 2.4.0；版本范围加 v2.4.0；「已知限制」由四个骨架 → 两个骨架；references 索引 4 行改/增。
- `scripts/onboard.py`：`CHANNELS` 增 `wecom-todo` / `dingtalk-todo`；`UNVERIFIED` 收窄为 `{doubao-board, qwen-board}`。
- `references/checklist.md` 红线 12：骨架名单同步；`assets/profile.template.md`、`README.md` 渠道支持同步。

### WIP 降级口径（两处相同）

`wecom-todo`（无「未开始」）与 `dingtalk-todo`（仅 isDone）均**无法表达「进行中」** → WIP ≤3 校验归口 `workbuddy-board` 看板 → 否则 `local-md` 归档。

### 验证

- 4 渠道各建测试条：企微日程（create/get/update/list/cancel）、企微待办（create/get/list/update/finish/delete）、钉钉日程（create/get/agenda/update/cancel）、钉钉待办（create/get/update/complete/search/delete）；清理后回查计数均为 0。
- `check_skill --stage publish` 通过。

---

## v2.3.0 · 2026-12-16

**性质**：minor——**`feishu-task` 由骨架转正**（新增可用渠道）。对象模型未变更。

### 背景

周老师问「日程秘书能否规划工作任务并写入飞书任务」。此前 `feishu-task` 为「未启用（待实测）」骨架；
本次实测 `lark-cli task` 域后转正。

### 实测结论（2026-12-16）

| 项 | 结果 |
| --- | --- |
| 创建 | `lark-cli task +create --summary <标题> [--description 纯文本] [--due YYYY-MM-DD] [--assignee open_id] [--idempotency-key 键]` |
| **状态枚举** | **仅 `todo` / `done`**——**无「进行中」** → WIP 校验降级 |
| 授权 | task scope（`task:task:write` 等）**已具备**；与日历权限**独立** |
| 幂等 | `--idempotency-key` 有效（同键 → 同 `guid`），**接受中文**（与日历相反） |
| `due` | `--due 2026-12-20` → `{is_all_day:true, timestamp:<13位毫秒>}`（**UTC 零点、毫秒**；日历是秒级 + `Asia/Shanghai`） |
| 描述 | `description` **纯文本**（无富文本字段） |
| 归属 | **必须带 `--assignee <open_id>`**，否则不进「我的任务」清单 |
| 回读 | `tasks get --task-guid` / `+search --query` / `+get-my-tasks` |
| 更新/完成 | `+update --task-id`、`+complete --task-id`、`+reopen --task-id` |
| 提醒 | `+reminder --task-id <guid> --set 15m`（相对时间） |
| 删除 | `tasks delete --task-guid --yes`（high-risk，需确认） |
| tags / priority | **无原生字段** |

### 变更

- `references/adapters/feishu-task.md` **重写**（骨架 → 实测版：字段映射、命令、WIP 降级、两个坑、幂等、失败处理）。
- `references/adapters/_registry.md`：能力矩阵 `feishu-task` 行改实测值（`status` ◐、`tags` ✗、状态改「启用」）；§一 分层总览、§五 失败链骨架名单（5→4）、§八 启用状态同步。
- `SKILL.md`：版本 → 2.3.0；版本范围加 v2.3.0；「已知限制」由「五个骨架」改「四个骨架」；references 索引行改实测描述；变更记录补本条。
- `scripts/onboard.py`：`CHANNELS["feishu-task"]` 描述去掉「不可用」；`UNVERIFIED` 集合移除 `feishu-task`。
- `references/checklist.md` 红线 12：骨架名单去掉 `feishu-task`。
- `assets/profile.template.md`：`feishu-task` 改为可选启用项。
- `README.md`：已启用能力与「四个骨架」同步。

### WIP 降级口径（写进适配器）

`status` 只有 `todo`/`done` → 「未开始」与「进行中」在飞书侧均表现为 `todo`；
**WIP ≤ 3 校验不在飞书侧计**，归口：`workbuddy-board` 看板（若启用）→ 否则 `local-md` 当前归档。不得在飞书侧伪造「进行中」。

### 验证

- 实测建 4 条测试任务，全部 `tasks delete --yes` 清除（`+get-my-tasks` 实测命中原回到基线 31 条；`tasks get` 对已删 guid 返回 cannot be found）。
- `check_skill --stage publish` 通过；`onboard.py` 可正常启用 `feishu-task` 渠道。

---

## v2.2.0 · 2026-12-14

**性质**：minor——**配置模型重构**：删除全部预设路径猜测，改为「零预设 + 首次配置向导」。对象模型（event/task/habit、幂等键规则）未变更。

### 背景

豆包工作 Agent 全新安装后反馈：技能会**自动去扫一个预设的本地目录**（作者的工作区结构），而该目录在陌生用户机器上并不存在。
定性为**设计取向错误**——技能在「猜路径」而非「问用户」。风险不止于「找不到」：若陌生用户碰巧存在同名目录，技能会**静默读写他人目录**。

### 变更

- **零预设**：删除 profile 五级解析（第 2/3/4 级）、`board_config.py` 的 `markers` 表与家目录 glob 探测。**发布版不含任何作者业务目录名、工作区命名或平台私有路径。**
- **首次配置向导**（新增 `scripts/onboard.py`）：未配置时先向导后排程——① 存哪儿（必答，无默认）② 同步到哪些渠道（可全不选）③ 作息（可跳）④ 摘要确认。
- **配置单一来源**：`<日程根>/config.json`（`home` / `host` / `channels` / `work_hours`）+ 技能目录 `user-config.json` 指针（仅存 `home`）。
- **环境变量更名**：旧名 `…_PROFILE`（指向偏好文件）→ 新名 `ZYS_SCHEDULE_HOME`（指向日程根目录）。
- **卡片三级降级**：宿主交互卡片 → 编号选项文本 → 仅问第 1 步并在输出标注「使用默认配置」。
- **渠道判据**：适配器启用状态改读 `config.json` 的 `channels.<name>.enabled`；`status=unavailable` 的未实测骨架一律不得调用。
- **覆盖保护**：`--init-home` 重复执行不覆盖已有 `记忆/profile.md`（避免冲掉用户手改内容）；`--set-work-hours` 才强制重写。
- **`board_config.py` 重写**：不再写技能目录，改为薄封装复用 `onboard.py` 的解析逻辑；移除 `init` 子命令（改由 `onboard.py --init-home` 承担）。
- **`edition.json`**：`runtime` 增 `user-config.json` 与 `config.json`（含本机路径与私有 ID，绝不可入库）。
- **README**：安装/使用节改为「直接说话，技能带你做四步配置」，删除手改文件与作者目录结构说明。

### 验证

- 未配置态：`onboard.py --status` / `board_config.py list` 均给出引导、**不扫任何目录**。
- 临时目录实测：init 建四目录 + 写三文件；set-host / enable-channel / set-work-hours / status 全部通过；未实测渠道 enable 时正确警告 `unavailable`。
- 覆盖保护实测：重复 init 保 `profile.md` 手改内容；`--set-work-hours` 按预期重写。
- `check_skill --stage publish` 通过；四项预设路径字符串（作者业务目录名 ×2、平台私有路径、旧环境变量名）grep 归零。

### 发布后修正 · 2026-12-14（.gitignore 补齐运行时目录）

- **缺陷**（工坊审计发现）：仓库 `.gitignore` 只忽略了配置文件（`user-config.json` / `config.json` / `widget-config.json`），**漏了 `归档/`、`日志/`、`记忆/`、`备份/` 四个运行时目录**——结果配置文件不入库，**用户真实日程与个人信息却可能被 `git add` 收录**。`edition.json` 的 `runtime` 虽已排除（构建时不打包），但不构成对仓库本身防线。
- **修复**：`.gitignore` 补四行目录规则，并注明「与 edition.json 的 runtime 名单保持一致，二者互为防线」。
- **实测**：`git check-ignore -v` 逐条命中（归档/日志/记忆/备份/config.json/user-config.json 全部指向具体行号）；`git add 归档/` 被正确拒绝（`The following paths are ignored…`）。
- **泄漏核查**：`git ls-files` 无四目录记录、仓库工作目录无残留——**历史上从未被同步进仓库**，无需清理历史。
- **未升版本号**：`.gitignore` 不进任何构建产物（构建锁 26 条目不含它），分发包内容无变化，故不作为版本变更。

---

## v2.1.0 · 2026-12-13

**性质**：minor——更名 + 脱敏 + 配置化 + 接口对齐 + 架构升维。**对象模型（event/task/habit、幂等键规则）未变更**。

### 决策（作者拍板）

Q1 先改造后公开｜Q2 通用可配置适配器 + `library-board` → `workbuddy-board`｜Q3 作息外置模板｜Q4 看板页随包｜Q5 补入 `scripts/`｜Q6 升 v2.1.0｜Q7 中文名「日程秘书」，ID 不变｜Q8 `library` → `workbuddy-md`｜Q9 建 5 个骨架｜Q10 跟随官方新口径（绑表页归 `workbuddy-html`）｜Q11 不留旧脚本兼容期。

### 变更

- **更名**：`display_name` / `displayName` → 日程秘书；`display_name_en` → `Schedule Planner`；H1 → 日程秘书（ZYS Schedule Planner）。
- **脱敏**：清除全部私有资源标识（数据表/空间/节点/页面块 ID、私有链接、字段 ID）、个人身份与作息硬约束、真实业务事件描述、内部路径。
- **配置化**：新增 `scripts/board_config.py`，资源 ID 移入 `widget-config.json`（profile 同目录，不入库）；`assets/schedule_board.html` 的库 ID 改为 URL `?db=` 或 `localStorage` 读取。
- **接口对齐 library 5.13.x**：旧版四个查询／写入脚本改为 `db_query.py` / `db_create.py` / `db_edit.py` / `db_delete.py` 四入口；文档创建由 `doc/` 下的旧脚本改为 `doc/scripts/document.py`。
- **架构升维**：注册表由一维列表改为**宿主 × 通道 二维四层**——兜底层 / 通道层 / 宿主文档层 / 宿主看板层；新增「未启用 ≠ 失败」的调度口径。
- **适配器改名**：`library-board` → `workbuddy-board`；`library` → `workbuddy-md`；视图实现细节拆出 `workbuddy-board-page.md`。
- **新增骨架（未启用·待实测）**：`feishu-task`、`wecom-calendar`、`dingtalk-calendar`、`doubao-board`、`qwen-board`。
- **新增资产**：`assets/profile.template.md`、`assets/schedule_board.html`、`scripts/gen_feishu_payload.py`（通用时间换算，替代原一次性活动脚本）、`scripts/check_update.py`、`edition.json`、`README.md`。
- **文档**：`README` 按骨架重写；`SKILL.md` 补 `tags` / `author_url` / `author_email`，修复 2.0.0 变更记录条目截断；`checklist` 增 2 条红线（禁止调用未启用渠道、禁止调用待实测骨架）。

### 验证

- `check_skill.py --stage publish` 通过；私有 ID / 个人身份 / 旧脚本引用 grep 归零。
- 文件数 11 → 22。

---

## v2.0.0 · 2026-10-31

**性质**：major——R1–R4 架构重构（四层 + 能力矩阵 + 双轨）。

### 决策（作者拍板）

R1A 四层 + 能力矩阵 + 双轨｜R2A WIP=3｜R3B 任务进看板、日程只进日历视图｜R4A 先改造后迁移。

### 变更

- **架构分层**：L1 内核（`methods` / `output-spec`，不含渠道名）｜L2 模型（`model.md`：三类对象 + 幂等键）｜L3 适配器（`local-md` / `library-board` / `library` / `feishu-calendar`）｜L4 调度（`_registry.md` 能力矩阵 + 失败成本升序）。
- **方法论**：新增看板法 + WIP ≤ 3、PDCA 周复盘（A 环节强制落文件）；形成「日—流—周」三尺度。
- 产出 PRD 文档 V2.0（V1.1 保持原样未覆写）。

### 验证与备份

- `quick_validate.py` 通过；L1 渠道名 grep 0 命中；9 个 references 引用全部存在。
- v1.0.0 全量备份至本地回收目录；被替代的 3 个 spec 另行备份。

---

## v1.0.0 · 2026-10-31

**性质**：minor——PRD 第九章 Q1–Q9 全部拍板落地。

### 变更

- frontmatter 补齐 T2/T3 字段，`version: 1.0.0`，`quick_validate.py` 通过。
- **规范分层**：新增 `references/` 5 文件（output / archive / library / feishu / checklist），`SKILL.md` 14,102 → 10,978 字节（-22%）。
- **profile 五级解析**（去盘符与用户名），`grep` 验证无硬编码残留。
- PRD 修订至 V1.1：新增 §0.6.1 闭环表、§9 决策记录、AC-23～AC-29、附录 E。
- 备份：原 `SKILL.md` 已留档至本地回收目录。

---

## v0.x 及更早 · ～ 2026-10-29

- 技能以**简档**存在（frontmatter 仅 `name` / `description` / `agent_created`），无 `version`，无法打包上架。
- **2026-10-29**：完成梳理并产出 PRD V1.0（十章 + 四附录，含 22 条 AC、5 条 E2E、9 项待决策）。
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


- **2026-12-05**：frontmatter 补齐 T3 字段（`summary` / `examples_zh` / `examples_en`），草稿经作者改定后写入；同步 `check_skill --stage publish` 通过。不升版本号。
- **2026-12-04**：frontmatter 增 `visibility: open`（`license: MIT` 不变）。作者口径：本技能为**开源许可**，当前仅以私有仓库做内部沉淀测试，**稳定版计划开源分发**。不升版本号。
- **2026-12-04**：补建本 CHANGELOG。

---

## 记录缺口

- `v0.x` 期间的具体版本号与创建日期未登记；本表以 2026-10-29 的 PRD 梳理为界。
- Flowix 视图 filter 语法、date 是否驱动日历视图，标注为「待客户端实测」，未见闭环记录。
