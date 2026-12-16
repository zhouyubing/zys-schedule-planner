# 适配器 · wecom-todo（企业微信待办）

> **状态：启用（2026-12-16 实测通过）**
> 能力：`write` ✓｜`reminder` ✓｜`tags` ✗｜`status` ◐（两态）｜`calendar_view` ✗｜`read_back` ✓
> 层：`通道层`。适用对象：`task` / `habit`（事件不进待办清单）。

## 一、能力声明（实测）

| 能力 | 结果 | 说明 |
| --- | --- | --- |
| `write` 可写 | ✓ | `wecom-cli todo create`（批量 ≤20） |
| `reminder` 原生提醒 | ✓ | 由 `deadline` 驱动；`remind_at_deadline` 仅 datetime 有效 |
| `tags` 标签 | ✗ | 待办无标签字段 |
| `status` 状态 | ◐ **`proceed` / `finished` / `deleted`** | **无「未开始」**（`proceed` 即进行中） |
| `calendar_view` 日历视图 | ✗ | 待办清单 |
| `read_back` 回读 | ✓ | `todo get` / `todo list` |

## 二、依赖与授权

- 企业微信连接器已连接；`wecom-cli` ≥ 1.2.1（实测 1.3.6）
- 前置：`wecom-cli auth show --status` → `authorized`
- 输出约束同 `wecom-calendar.md` §二（**禁止外露 ID**）

## 三、字段映射（实测）

| 统一模型 | 企微待办 | 说明 |
| --- | --- | --- |
| `title` | `title` | 必填 |
| `detail` | `description` | ≤4000 字 |
| `when.due` | `deadline` | `{type: "date"|"datetime", value}`：date→`YYYY-MM-DD`；datetime→`YYYY-MM-DD HH:mm:ss` |
| 提醒 | `remind_at_deadline` | 布尔；**仅 `deadline.type=datetime` 有效**；date 默认 18:00 提醒 |
| 参与人 | `follower_ids` | userid 列表；**创建后自动把授权用户加入 followers** |
| 状态 进行中 | `proceed` | 创建默认 |
| 状态 完成 | `finished` | `todo finish` |

> **`status` 无「未开始」**：统一模型的「未开始」与「进行中」都映射为 `proceed` → **WIP 校验不在企微侧计**（同 `feishu-task`，归口看板或本地）。

## 四、命令（实测通过）

```bash
# 创建（批量 ≤20）
wecom-cli todo create --items '[{"title":"<标题>","description":"<描述>","deadline":{"type":"date","value":"2026-12-17"}}]'

# 回读 / 列表
wecom-cli todo get --items '["<todo_id>"]'
wecom-cli todo list --limit 10 --status-filter proceed --keywords "<词>"

# 更新（改标题 / 描述 / 截止 / 参与人）
wecom-cli todo update --items '[{"todo_id":"<id>","title":"<新标题>"}]'

# 完成 —— 必须 finished_all:true（机器人身份下只完成自己那份不生效）
wecom-cli todo finish --items '[{"todo_id":"<id>","finished_all":true}]'

# 删除
wecom-cli todo delete --items '["<id>"]'
```

要点：
- 所有写命令用 `--items '<json_array>'`（或 `--json`）；
- 返回 `todo_id`；
- `get` 返回字段：`todo_id / title / description / status / user_status / creator / followers / deadline / create_time / update_time / extra_info`；
- `list` 默认只返回 `proceed`；传 `--status-filter finished` 查已完成；`--limit` 最大 20；
- `deadline` 为 date 时 `extra_info` 会提示「将会在 YYYY-MM-DD 18:00:00 时间提醒」。

## 五、实测坑（务必遵守）

1. **`finish` 必须带 `finished_all: true`**：只传 `{todo_id}` 时返回 `items: null` 且**状态不变**（仍是 proceed）——因为该命令默认只完成「调用者自己那份」，而调用者是机器人，不是 follower。
2. **`status` 无「未开始」**：创建即 `proceed`。
3. **`deadline` 是对象不是字符串**：`{"type":"date","value":"2026-12-17"}`。

## 六、失败处理

| 情形 | 处理 |
| --- | --- |
| `wecom-cli` 未授权 | 提示 `wecom-cli auth init --noninteractive` |
| `finish` 后状态未变 | 检查是否带 `finished_all: true`；重试一次，仍失败即上报 |
| 批量超 20 | 分批（每批 ≤20） |

## 七、写入顺序

作为分发链**通道层**（见 `_registry.md` §三）。
