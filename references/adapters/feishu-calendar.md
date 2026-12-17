# 适配器 · feishu-calendar（飞书日历）

> 能力：`write` ✓｜`reminder` **✓**｜`tags` ✗｜`status` ✗｜`calendar_view` ✓｜`read_back` ✓
> 定位：**对外可见 + 原生提醒**。
> 执行入口：**飞书 CLI —— `lark-cli calendar` 命令优先**（`lark-calendar` 技能为其命令封装，保留兼容）；**禁止经由其他飞书类技能**。
> 以下规范经真实日程实测验证。
> 层：`通道层` —— **执行入口是 `lark-cli`**（已装且已授权即可用；**飞书连接器为等价备选**，桌面端通常由连接器把 CLI 与授权一并带入）。需用户在 `config.json` 中启用本渠道。分发前先跑 `scripts/check_feishu_cli.py` 判三态（READY / NOT_READY / NOT_INSTALLED）。

## 一、适用范围

仅 `event`。`task` 不写入日历事件（无起止时间无意义）；例外见 `_registry.md` §三。

## 二、八条写入规范

1. **字段映射**：标题→`summary`（纯事件名，禁含时间/地点/人物）；起止→`start_time`/`end_time`；地点→`location.name`；集合安排、着装、交通等详情→`description_rich`（Markdown）；提醒→`reminders`。
2. **创建路径选择**：一律默认用完整 API `calendar events create`（**不传 `vchat` 字段**，即默认不含飞书视频会议），无论线上线下日程。仅当日程内容中**明确包含飞书视频会议安排**时才附加视频会议（完整 API 传入 `vchat` 或用 `+create`）。**严禁用 `+create` 作为默认路径**——它会强制附加视频会议，且 patch 无法删除已有 vchat，只能删除重建。
3. **时间规范**：`+create`/`+update` 用 ISO 8601 且必须带时区偏移（`2026-09-08T16:00+08:00`）；完整 API 用 Unix 秒时间戳 + `"timezone":"Asia/Shanghai"`，换算必须用外部命令/脚本，**禁止依赖容器默认时区**。已沉淀实现：`scripts/gen_feishu_payload.py`（本技能内，CLI 入参 → payload JSON，UTC+8 固定）。
4. **描述字段**：写入一律用 `description_rich`（Markdown，标题最多三级，支持列表/表格/引用/链接），与纯文本 `description` 互斥，同时传报错。
5. **提醒字段**：`reminders: [{"minutes": N}]`，N 为开始前偏移分钟数（范围 ±20160）；可按业务设定多档（如集合时刻提醒 = 开始时间减去间隔分钟数）。
6. **授权自愈**：lark-cli 用户授权令牌会过期（报 `token_missing`/`need_user_authorization`）。处理流程：
   `lark-cli auth login --scope "calendar:calendar.event:create calendar:calendar.event:update calendar:calendar.event:read" --no-wait --json`
   → `lark-cli auth qrcode <verification_url> --output qr.png`（相对路径）
   → 向用户展示链接 + 二维码并**结束本轮**
   → 用户确认后执行 `lark-cli auth login --device-code <device_code>` 续上。
   **禁止在同一轮展示 URL 后立即阻塞等待。**
   令牌时效：access token ≈2 小时（CLI 自动刷新）；refresh token **7 天**（每次调用自动续期；连续 7 天不用失效需重扫）。`needs_refresh` **不代表失效**，以实际调用为准；运维建议每周至少用一次。
7. **写前确认**：创建/删除/更新均为写入操作，先向用户展示将写入的字段清单（标题/时间/地点/提醒），获确认后执行；批量写入逐条核对。
8. **写后校验**：写入成功后回读（`events get` 或响应体）核对字段，并在对话内回报事件链接（`app_link`）。

## 三、字段映射速查

| 统一模型字段 | 飞书 API 字段 | 注意 |
| --- | --- | --- |
| `title` | `summary` | 纯事件名 |
| `when.start/end` | `start_time` / `end_time` | Unix 秒 + `timezone: Asia/Shanghai` |
| 地点 | `location.name` | 线上可留空 |
| `detail` | `description_rich` | Markdown；与 `description` 互斥 |
| `reminder.minutes` | `reminders[{minutes: N}]` | N ∈ ±20160 |
| — | `vchat` | **默认不传** |

取 ID：

```bash
# primary 日历 id
lark-cli api GET /open-apis/calendar/v4/calendars \
  --jq '.data.calendar_list[] | select(.type=="primary") | .calendar_id'
# 当前授权用户的 open_id（写任务 assignee 时用）
lark-cli whoami --json
```

## 四、幂等查重

写前按「标题 + 日期窗口（当日 ±1 天）」查既有事件：

- 命中且字段一致 → 跳过，不重复创建；
- 命中但字段不同 → 提示用户选择「更新」或「另建」，不擅自修改他人已有事件。

> ⚠️ **不要用中文幂等键传 `idempotency_key`**（2026-12-13 实测）：飞书该参数只接受 UUID 形态的 ASCII 串，传「`2026-12-15-某某活动-下午场`」会直接返回
> `99992402 field validation failed`，且错误信息**不指出是哪个字段**，极易误判成时间或地点格式问题。
>
> - 需要防重 → **省略该参数**，改用上面的「标题 + 日期窗口」查重（技能默认做法）；
> - 确需用官方幂等 → 传标准 UUID，例如 `uuid.uuid4()`，不要传业务键。

## 五、删除与回读语义（实测）

| 操作 | 命令 | 注意 |
| --- | --- | --- |
| 删除（完整 API 建的日程） | `lark-cli calendar events delete --calendar-id <cal_id> --event-id <event_id> --need-notification false --as user` | **不接受 `--yes`** |
| 删除（`+create` 建的日程） | `lark-cli calendar +delete --event-id <event_id> --notify=false --yes` | 这条才需要 `--yes` |
| 删除后回读 | `events get` **仍返回对象**但 `status: cancelled`；日期窗口 `+search-event` 命中 0 → **算删除成功** | 别把 `cancelled` 当失败再删一次 |
| `+search` 索引延迟 | 删除后短时间可能仍返回旧结果 | **直接 `events get` 更准** |

## 六、失败处理

| 情形 | 处理 |
| --- | --- |
| 授权过期 | 走第 6 条自愈；本地/资料库/看板成果保留，补齐后**单独重试** |
| 批量部分失败 | 逐条重试失败项，已成功项不重写（避免重复事件） |
| 回读不一致 | 以回读为准，修正后重新核对，并在对话内说明差异 |

## 七、写入顺序

分发链**通道层**（见 `_registry.md` §三）——授权最易过期、写入最不可逆，故置于所有本地类适配器之后。
