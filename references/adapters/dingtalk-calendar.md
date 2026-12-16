# 适配器 · dingtalk-calendar（钉钉日历）

> **状态：启用（2026-12-16 实测通过）**
> 能力：`write` ✓｜`reminder` ✓｜`tags` ✗｜`status` ✗｜`calendar_view` ✓｜`read_back` ✓
> 层：`通道层`。适用对象：`event`。

## 一、能力声明（实测）

| 能力 | 结果 | 说明 |
| --- | --- | --- |
| `write` 可写 | ✓ | `dws calendar +create` |
| `reminder` 原生提醒 | ✓ | 默认提前 15 分钟（`[{method:"dingtalk",minutes:15}]`） |
| `tags` 标签 | ✗ | 日程无标签 |
| `status` 状态 | ✗ | 日程仅 `status:"confirmed"` / 可取消 |
| `calendar_view` 日历视图 | ✓ | — |
| `read_back` 回读 | ✓ | `+get` / `+agenda` |

## 二、依赖与授权

- 钉钉连接器已连接；使用 `dws` 命令（`dws profile list` 确认当前账号）
- 写操作在非交互环境**必须带 `--yes`**（否则报 `confirmation_required`）

## 三、字段映射（实测）

| 统一模型 | 钉钉日程 | 说明 |
| --- | --- | --- |
| `title` | `--title` | 必填 |
| `when.start` / `when.end` | `--start` / `--end` | **RFC3339**，如 `2026-12-18T14:00:00+08:00` |
| `detail` | `--desc` | — |
| 地点 | `--location` | — |
| 时区 | `--timezone` | `Asia/Shanghai` |
| 参与人 | `--attendees` | userId 列表（≤500） |
| 会议室 | `--rooms` | roomId 列表 |
| 忙闲 | `--free-busy` | `busy` / `free` |
| 日历 | `--calendar-id` | 默认 primary |

> **实测发现：`+create` 默认会自动创建钉钉视频会议**（返回 `onlineMeetingInfo`，含 `conferenceId`/`url`/`roomCode`）。若只要纯日程不要会议，需在文档层提示用户——当前 dws `+create` 未见关闭开关（实测 help 无相关 flag）。

## 四、命令（实测通过）

```bash
# 创建（非交互必须 --yes）
dws calendar +create \
  --title "<标题>" \
  --start "2026-12-18T14:00:00+08:00" \
  --end   "2026-12-18T15:00:00+08:00" \
  --desc "<描述>" --location "<地点>" --timezone "Asia/Shanghai" --yes

# 回读
dws calendar +get --event-id "<eventId>"

# 列表（--start / --end）
dws calendar +agenda --start "2026-12-18T00:00:00+08:00" --end "2026-12-19T00:00:00+08:00"

# 更新（--event 不是 --event-id；必须 --yes）
dws calendar +update --event "<eventId>" --title "<新标题>" --yes

# 取消
dws calendar +cancel-event --event "<eventId>" --yes
```

要点：
- 返回 `eventId`（= `id` = `iCalUID`）；
- 事件字段：`summary / description / start.dateTime / end.dateTime / location / attendees / reminders / onlineMeetingInfo / status:"confirmed"`。

## 五、实测坑

1. **`--event` 不是 `--event-id`**：`+update` / `+cancel-event` 用 `--event`；`+get` 用 `--event-id`。用错报错。
2. **写操作必须 `--yes`**：`+update` 不带会返回 `confirmation_required`。
3. **自动创建视频会议**：`+create` 会生成 `onlineMeetingInfo`（钉钉会议），见 §三。
4. `+agenda` 用 `--start` / `--end`，没有 `--date`。

## 六、失败处理

| 情形 | 处理 |
| --- | --- |
| 报 `confirmation_required` | 补 `--yes` 重试 |
| 参数错（`--event-id`） | 换 `--event` |
| 未授权/未登录 | 提示 `dws` 授权/登录；结束本轮 |

## 七、写入顺序

作为分发链**通道层**（见 `_registry.md` §三）。
