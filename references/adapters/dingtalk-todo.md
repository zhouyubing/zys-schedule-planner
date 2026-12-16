# 适配器 · dingtalk-todo（钉钉待办）

> **状态：启用（2026-12-16 实测通过）**
> 能力：`write` ✓｜`reminder` ✓｜`tags` ✓｜`status` ◐（仅布尔）｜`calendar_view` ✗｜`read_back` ✓
> 层：`通道层`。适用对象：`task` / `habit`。

## 一、能力声明（实测）

| 能力 | 结果 | 说明 |
| --- | --- | --- |
| `write` 可写 | ✓ | `dws todo +create` |
| `reminder` 原生提醒 | ✓ | `+reminder --base-time dueTime --due-date-offset <分钟>` |
| `tags` 标签 | ✓ | `dws todo tag add/create/list/update/delete`（命令存在，未实测） |
| `status` 状态 | ◐ **仅 `isDone` 布尔** | 无进行中；有 **`priority` 10/20/30/40** |
| `calendar_view` 日历视图 | ✗ | 待办清单 |
| `read_back` 回读 | ✓ | `+get` / `+search` |

## 二、依赖与授权

- 钉钉连接器已连接；`dws profile list` 确认当前账号
- 写操作需 `--yes`
- 自己 userId 可从 `dws profile list` 的 `profiles[].userId` 取（`--executors` 必填）

## 三、字段映射（实测）

| 统一模型 | 钉钉待办 | 说明 |
| --- | --- | --- |
| `title` | `--title` | 必填 → 返回 `subject` |
| `detail` | — | `+create` **不支持描述**（无 `--desc`）；需要描述走 `dws todo task create` 原始命令（未测） |
| `when.due` | `--due` | ISO8601；返回 `dueTime` 毫秒 |
| 优先级 | `--priority` | 仅 `10/20/30/40` |
| 执行人 | `--executors` | userId（**必填**）；返回 `executorIds` |
| 状态 未完成 | `isDone: false` | — |
| 状态 完成 | `isDone: true` | `+complete` |

> **无 `status` 字段，只有 `isDone` 布尔** → 飞书式的「进行中」不存在 → **WIP 校验归口看板或本地**。

## 四、命令（实测通过）

```bash
# 创建（--executors 必填；--yes）
dws todo +create --title "<标题>" --executors <userId> \
  --due "2026-12-18T18:00:00+08:00" --priority 20 --yes

# 回读
dws todo +get --task-id "<taskId>"

# 搜索（--query 不是 --keyword；--status true|false 可选）
dws todo +search --query "<关键词>"

# 我的待办
dws todo +get-my-tasks

# 更新
dws todo +update --task-id "<taskId>" --title "<新标题>" --due "...+08:00" --priority 20 --yes

# 完成 / 重开
dws todo +complete --task-id "<taskId>" --yes
dws todo +reopen   --task-id "<taskId>" --yes

# 删除
dws todo task delete --task-id "<taskId>" --yes
```

要点：
- 返回 `taskId`；字段 `subject / dueTime(ms) / priority / isDone / finishTime / executorIds / detailUrl`；
- `+create` 的 `--executors` 必填，传自己 `userId`；
- 删除返回 `{"success": true}`。

## 五、实测坑

1. **`+search` 用 `--query`**（`--keyword` 无效/静默 0 命中）；
2. **已完成待办删除会返回 `business error: success=false`**；未完成的可正常删除（返回 `success=true`）。清理已完成测试数据时可先 `+reopen` 再删——但实测 `+reopen` 对「已删除/不存在」的任务会报 `task not exist`；
3. **`+create` 无 `--desc`**：描述能力缺失；
4. **`--executors` 必填**（不传直接校验失败）；
5. 返回的 `executorIds` 可能与你传入的 userId 不相等（钉钉内部数字 id）——以返回为准。

## 六、失败处理

| 情形 | 处理 |
| --- | --- |
| 缺 `--executors` | 用 `dws profile list` 取当前 userId 重试 |
| 删已完成待办失败 | 如实告知不可删；不再重试 |
| `+reopen` 报 not exist | 该任务已不存在，跳过 |

## 七、写入顺序

作为分发链**通道层**（见 `_registry.md` §三）。
