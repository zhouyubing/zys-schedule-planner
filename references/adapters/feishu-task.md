# 适配器 · feishu-task（飞书任务）

> **状态：启用（2026-12-16 实测通过）**
> 能力：`write` ✓｜`reminder` ✓｜`tags` ✗｜`status` ◐（仅两态）｜`calendar_view` ✗｜`read_back` ✓
> 层：`通道层`（执行入口 `lark-cli`；飞书连接器为等价备选）。适用对象：`task` / `habit`（事件不进任务清单）。

## 一、能力声明（实测）

| 能力 | 结果 | 说明 |
| --- | --- | --- |
| `write` 可写 | ✓ | `lark-cli task +create` |
| `reminder` 原生提醒 | ✓ | `+reminder --set 15m`（相对时间） |
| `tags` 标签 | ✗ | 任务对象**无** tags 字段 |
| `status` 状态 | ◐ **仅 `todo` / `done`** | **没有「进行中」**——WIP 见 §五 降级 |
| `calendar_view` 日历视图 | ✗ | 任务清单，非日历 |
| `read_back` 回读 | ✓ | `tasks get` / `+search` / `+get-my-tasks` |

## 二、依赖与授权

- **执行入口是飞书 CLI（`lark-cli task`）**：已装且已授权即可用；**飞书连接器为等价备选**（桌面端通常由连接器把 CLI 与授权一并带入）。云电脑 / 沙箱等无连接器面板环境同样适用——二者有其一即可，无需同时具备。
- 分发前跑 `scripts/check_feishu_cli.py` 判三态：`READY` 可分发；`NOT_READY` 属**授权过期**（走 `feishu-calendar.md` §二 第 6 条自愈流程，**不是未启用**）；`NOT_INSTALLED` 才是依赖未装。
- `lark-cli task` 域需 task scope：**已具备** `task:task:write` / `task:task:read` / `task:tasklist:write` / `task:custom_field:write` 等；授权自愈时 `--scope` 须含 `task:task:*`（**日历 scope 不覆盖任务**）。
- **任务权限与日历权限相互独立**：飞书日历可用不代表任务可用，反之亦然。首次启用时以 `+get-my-tasks` 能否返回为准。

## 三、字段映射（实测）

| 统一模型 | 飞书任务 | 方式 |
| --- | --- | --- |
| `title` | `summary` | `--summary <标题>` |
| `detail` | `description` | `--description <纯文本>`（**不支持 Markdown 渲染**，纯文本） |
| `when.due` | `due` | `--due YYYY-MM-DD` → `{is_all_day:true, timestamp}`，**UTC 零点、毫秒**（与日历秒级+Asia/Shanghai 不同，见 §六 坑） |
| 状态「未开始 / 进行中」 | `todo` | 两态之一 |
| 状态「完成」 | `done` | `+complete` |
| 幂等键 | `idempotency_key` | `--idempotency-key <业务幂等键>`（**接受中文** ✅） |
| `priority` / `tags` | — | **无原生字段**，不写；可放 `description` 文本 |
| 归属人 | `assignee` | **`--assignee <open_id>` 必须带**，否则任务不进「我的任务」清单 |

任务主键：**`guid`**（返回）。另有短 `task_id`（如 `t100085`）——**所有操作统一用 `guid`**。

## 四、命令（实测通过）

```bash
# 创建（title 必填；建议同时带 --assignee 与 --idempotency-key）
lark-cli task +create --summary "<标题>" --description "<纯文本详情>" \
  --due 2026-12-17 --assignee "<你的 open_id>" \
  --idempotency-key "2026-12-17-<slug>" --as user

# 完成 / 重开
lark-cli task +complete --task-id "<guid>" --as user
lark-cli task +reopen   --task-id "<guid>" --as user

# 更新标题 / 截止
lark-cli task +update --task-id "<guid>" --summary "<新标题>" --due 2026-12-20 --as user

# 提醒（相对时间：15m / 1h / 1d；--remove 清空）
lark-cli task +reminder --task-id "<guid>" --set 15m --as user

# 回读
lark-cli task tasks get --task-guid "<guid>" --as user
lark-cli task +search --query "<关键词>" --as user
lark-cli task +get-my-tasks --as user

# 删除（high-risk：须用户确认后加 --yes）
lark-cli task tasks delete --task-guid "<guid>" --as user --yes
```

要点：
- `+create` 返回 `guid` / `status: "todo"` / `url`（applink 到 todo 详情）；
- `+search` 回显 `status`、`due_at`、`summary`；
- `+get-my-tasks` 返回 `completed` 布尔 + `members`（assignee/follower）——**只含带 assignee 的任务**；
- 无 `--assignee` 时任务仍可创建，但**不会出现在「我的任务」**（易漏点）；
- `+create` 返回结构是 `data.{guid,status,summary,url}`（**不是 `data.task`**）；`tasks get` 的返回才在 `data.task` 下——取字段时别看错层。
- 删除后回读：`tasks get` 返回 `not_found`（code 1470404）→ **视为删除成功**；`+search` 有索引延迟，判定以直接 `get` 为准。

## 五、WIP 降级（`status` 仅两态）

飞书任务**没有「进行中」状态**——「未开始」与「进行中」在飞书侧都表现为 `todo`。

| 场景 | 飞书任务里 | 说明 |
| --- | --- | --- |
| 写任务（未开始 / 进行中） | `todo` | 飞书侧不区分 |
| 完成 | `done` | `+complete` |
| **WIP ≤ 3 校验** | **不在飞书侧计** | 归口：`workbuddy-board` 看板（若启用）→ 否则 `local-md` 当前归档 |

技能需要 WIP 校验时**不依赖飞书任务的状态**，改用上表归口来源；飞书任务按 `todo/done` 两态镜像即可，**不得**在飞书侧伪造「进行中」。

## 六、两个实测坑（务必遵守）

1. **due 是 UTC 零点、毫秒时间戳**：`--due 2026-12-20` → `timestamp` 为 13 位毫秒（= 2026-12-20 00:00:00 UTC），搜索回显 `2026-12-20 08:00:00`。
   - 与 `feishu-calendar` 的「秒级 + `Asia/Shanghai`」**不同**；
   - 判读时按「日期」理解即可（`is_all_day: true`），**不要**把显示值当北京时间再换算。
2. **幂等键接受中文**（与日历相反）：`--idempotency-key "2026-12-17-写周报"` 实测可用且同键返回同 `guid`。
   - 飞书日历的 `idempotency_key` 拒绝中文（`99992402`）——两个域规则不同，不要互相套用。

## 七、幂等

- 用 `--idempotency-key "<业务幂等键>"`：同键重复创建返回**同一 `guid`**（实测两次调用同 guid）；
- 业务幂等键格式沿用 `<YYYY-MM-DD>-<slug>`；
- 改任务内容用 `+update`，不要用新 key 再建一条。

## 八、失败处理

| 情形 | 处理 |
| --- | --- |
| 缺 `task:task:*` scope | 提示重新授权飞书 CLI（`lark-cli auth login --scope ...` 含 `task:task:*`）；该渠道本轮跳过，不登记待补 |
| 创建成功但回读不到 | 按失败处理，重写一次；再失败即上报 |
| 状态改不动（想设「进行中」） | **这是能力限制**，不是失败——按 §五 降级，不重试 |
| 删除 / 改状态需确认 | `tasks delete` 属 high-risk，**须用户确认**并带 `--yes` |

## 九、写入顺序

作为分发链**通道层**（见 `_registry.md` §三）——在本地与宿主看板之后写入。
