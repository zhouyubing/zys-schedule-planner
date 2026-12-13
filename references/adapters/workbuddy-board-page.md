# 页面参考实现 · workbuddy-board 看板/日历工作台

> 本文件是 `workbuddy-board` 的**页面实现参考**，不是调度规范。调度与写入见 [`workbuddy-board.md`](workbuddy-board.md)。
> 页面源文件：[`assets/schedule_board.html`](../../assets/schedule_board.html)（约 41 KB，MIT）。
> 改动方式：编辑本地 HTML → 重跑页面质量门 → 由 `workbuddy-html` 技能更新页面。

## 一、页面结构

两个 Tab、三种视图：

| 视图 | 数据过滤 | 交互 |
| --- | --- | --- |
| **看板** | `类型 ∈ {任务, 习惯}`，按 `状态` 分三列 | 卡片按钮「开始 / 完成 / 退回」；点「开始」时做 WIP 校验（超限弹确认，不阻断） |
| **日历 · 月** | 事件显示色块（时间 + 标题）；任务截止显示小标记（R3-B 放宽：仅日历可见，不进看板列） | 切换月份、点日期看当日详情 |
| **日历 · 周** | **时间轴网格**：左列 07:00–24:00 每小时一段，右侧 7 列；事件按起止绝对定位（最小高 20px）；无开始时间的事件与任务截止进「全天」行；当天显示红色当前时间线 | 上/下周切换、点列头看详情；**<720px 自动退化为逐日列表** |

## 二、时间轴常量

| 常量 | 值 | 含义 |
| --- | --- | --- |
| `DAY_START_H` | 7 | 时间轴起点（06 段几乎无安排，裁掉） |
| `DAY_END_H` | 24 | 时间轴终点 |
| `TIME_HOURS` | 17 | `DAY_END_H − DAY_START_H` |
| `HOUR_EMPTY`（A） | 26px | 整周该小时**无任何安排**时的高度 |
| `HOUR_BUSY`（B） | 52px | 该小时有安排时的基准高度 |
| `HOUR_BUSY_MAX` | 96px | B 的上限（同一小时多条安排按 `+8px/条` 递增） |

**关键约束：7 列必须共享同一套小时高度**，否则左侧时间刻度与各列事件会横向错位。因此「该小时是否加高」按**整周判定**——周内任一天该小时有事件，整行用 B；全部为空则用 A。

## 三、定位算法（不能用 `分钟/60 × 固定高`）

1. `computeRowHeights()` 先算出 17 个小时段的高度与累积偏移 `offsets[]`；
2. `segTop(minute)` = `offsets[idx] + (该小时内分钟/60) × heights[idx]`；
3. `segHeight(s, e)`：按小时切段，逐段 `(段内分钟/60) × 该段高度` 累加；
4. 小时线由 17 个 `.wk-slot` 的 `border-top` 提供（非均匀后无法再用 `repeating-linear-gradient`）。

**实测效果**（仅 1 个 1.5h 事件的周）：`15×26 + 2×52 = 494px`，较原均分方案（`17×44 = 748px`）减少约 **34%**。

## 四、月历 1:1 方格

- `.cell { aspect-ratio: 1/1 }`；
- 渲染格数按需计算：`rows = ceil((首日偏移 + 当月天数) / 7)`，只渲染 `rows × 7` 格（5 或 6 行），不再固定 42 格；
- 移动端覆盖为 `aspect-ratio: auto; min-height: 64px`。

## 五、布局与自适应

| 问题 | 根因 | 改法 |
| --- | --- | --- |
| 宽屏显局促 | `.app{max-width:1120px}` 硬限宽 | 改 `--page-max:1360px`；看板列距、卡片内距同步放宽 |
| 顶栏占两行 | 状态条独立成行 | 状态条移入顶栏右侧（`margin-left:auto`），省约 56px |
| 周视图必须内部滚动 | `.wk-scroll{max-height:620px}` 把 864px 时间轴塞进 620px 盒 | 取消固定高度，改 `overflow:visible`；每小时高度改由 JS 计算 |
| 时间轴过高 | 06:00–24:00 共 18 小时 | 改 07:00 起（17 小时） |
| 详情区挤压时间轴 | 详情区常驻 | 周模式默认隐藏（`.cal-detail.week-mode`），点列头按需展开 |

**每小时高度计算**：`hourH = clamp(30, 76, (视口高 − 周视图顶部偏移 − 18) / 17)`，写入 CSS 变量 `--hour-h`；窗口 `resize` 后 180ms 去抖重算并重绘。屏幕极矮时触底 30px，此时允许整页滚动（不做内部滚动盒）。

## 六、实现要点（改动时必守）

- **ES5**：只用 `function` / `var`，禁用箭头函数、`let`/`const`、模板字符串、`for...of`、`Array.from`；
- **记录主键是 `_id`**（系统字段，随 query 结果返回）——改状态用
  `db.updateRecord({ databaseId, recordId: row._id, properties: { '状态': { select: '进行中' } } })`；
- 分页三重保险：`guard > 100` 熔断、`nextCursor !== startCursor`、本页非空才续翻；
- `onUpdated` 订阅 + 300ms 去抖，重查走同一 `loadAll`；
- 绑定标记 `data-sp-bindable="database"` + `data-sp-database-id` 成对出现（静态值留空，运行时由 `DATABASE_ID` 填充）；
- **库 ID 来源**：优先 URL `?db=<数据表ID>`，其次 `localStorage['zys_schedule_database_id']`；两者皆空时显示配置引导，**不得报错白屏**；
- 无 SDK 环境降级为提示文案，不得报错白屏。

## 七、质量门记录（v2.0.0 实测，沿用）

- `lint_page_quality.py --has-database` → `MINDX_PAGE_QUALITY_OK`（PQ005 以 `--ack` 放行：三处 `innerHTML` 右侧为累积结构字符串，动态值均经 `escapeHtml()` 转义，静态检测无法追踪）；
- `lint_database_sdk_usage.py` 在 Python 3.x 下曾无法运行（SIGTERM，最小样本亦然）——已按 DSDK 规则**逐条人工核验**：调用携带 `databaseId`、`sorts` 字段真实存在、只从 `result.results` 取数、绑定标记成对、分页完整、无截断、`catch` 中无 mock 假数据。
