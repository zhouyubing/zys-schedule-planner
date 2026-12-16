# 适配器 · wecom-calendar（企业微信日历）

> **状态：启用（2026-12-16 实测通过）**
> 能力：`write` ✓｜`reminder` ✓｜`tags` ✗｜`status` ✗｜`calendar_view` ✓｜`read_back` ✓
> 层：`通道层`。适用对象：`event`。

## 一、能力声明（实测）

| 能力 | 结果 | 说明 |
| --- | --- | --- |
| `write` 可写 | ✓ | `wecom-cli calendar schedules create` |
| `reminder` 原生提醒 | ✓ | `--reminders` 秒级偏移，默认 `[-900]`（提前 15 分） |
| `tags` 标签 | ✗ | 日程无标签字段 |
| `status` 状态流转 | ✗ | 日程无状态 |
| `calendar_view` 日历视图 | ✓ | — |
| `read_back` 回读 | ✓ | `get` / `list` / `search` |

## 二、依赖与授权

- 企业微信连接器已连接；`wecom-cli` ≥ 1.2.1（实测 **1.3.6**）
- 首次执行前按 `wecomcli-shared` 走前置检查：`wecom-cli auth show --status` → `authorized`
- **输出约束**（来自 `wecomcli-shared`，优先级高于本技能）：最终回复**禁止出现** `userid` / `open_vid` / `department_id` / `chat_id` 等 ID，一律换可读名称
- 写入边界：机器人身份只能写「机器人创建或拥有」的数据；企微日程创建后归属机器人 → 可改（实测通过）

## 三、字段映射（实测）

| 统一模型 | 企微日程 | 说明 |
| --- | --- | --- |
| `title` | `--subject` | 必填 |
| `when.start` / `when.end` | `--begin-time` / `--end-time` | **字符串 `YYYY-MM-DD HH:mm:ss`**（非时间戳）；默认时区 `Asia/Shanghai` |
| 地点 | `--location` | — |
| `detail` | `--description` | 备注 |
| 全天 | `--is-all-day` | — |
| `reminder` | `--reminders` | JSON，单位**秒**、负数为提前；默认 `[-900]` |
| 时区 | `--timezone` | 默认 `{"timezone_id":"Asia/Shanghai","timezone_offset":28800}` |
| 参与人 | `--attendees` | userid 列表；**创建后自动包含授权用户本人** |

## 四、命令（实测通过）

```bash
# 创建
wecom-cli calendar schedules create \
  --subject "<标题>" \
  --begin-time "2026-12-17 10:00:00" \
  --end-time   "2026-12-17 11:00:00" \
  --location "<地点>" --description "<备注>" \
  --reminders '[-900]'

# 回读（注意 --schedule-ids 是复数）
wecom-cli calendar schedules get --schedule-ids "<schedule_id>"

# 列表 / 搜索
wecom-cli calendar schedules list --begin-time "2026-12-17 00:00:00" --end-time "2026-12-18 00:00:00"
wecom-cli calendar schedules search --keyword "<词>" --begin-time ... --end-time ...

# 更新（patch 语义）
wecom-cli calendar schedules update --schedule-id "<id>" --subject "<新标题>"

# 取消（周期日程需 --repeat-mod）
wecom-cli calendar schedules cancel --schedule-id "<id>"
```

要点：
- 返回 `schedule_id`；
- 回读返回 `schedule_list[]`（含 subject/begin_time/end_time/attendees/location/description/reminders/timezone/cal_id/creator_name）；
- `--begin-time`/`--end-time` 在 `list` 上是**查询范围**，别与 `create` 的同名参数混淆。

## 五、边界（不做什么）

- **含在线会议链接的会议**（腾讯会议/视频入会）走 `wecomcli-meeting`，不走本适配器；
- **消歧规则**：用户说「开会 / 约个会 / 安排个会」且未明确日程还是会议时，**必须先用固定问题追问**「需要创建日程还是会议？（请回复：日程 / 会议）」，不得臆断；
- 本适配器无标签、无状态流转；`event` 本就无状态。

## 六、失败处理

| 情形 | 处理 |
| --- | --- |
| `auth show --status` 不是 `authorized` | 提示 `wecom-cli auth init --noninteractive` 扫码授权；结束本轮 |
| `wecom-cli` 不存在或版本 < 1.2.1 | 提示 `npm install -g @wecom/cli`；结束本轮 |
| 创建返回无 `schedule_id` | 按失败处理，不重复建；请用户确认 |
| 改/删非本人创建的日程 | 明确告知「只能操作机器人创建的日程」，不重试 |

## 七、写入顺序

作为分发链**通道层**（见 `_registry.md` §三）。
