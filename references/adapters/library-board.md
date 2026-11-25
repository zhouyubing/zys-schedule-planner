# 适配器 · library-board（资料库数据表 + 数据看板页）

> 能力：`write` ✓｜`reminder` ✗｜`tags` ✓（multi_select 替代）｜`status` **✓**｜`calendar_view` **✓**（自绘）｜`read_back` ✓
> 定位：**任务状态流 + 日历视图主渠道**（R3-B：任务进看板，事件只进日历）。
> 状态：**数据层已建成并验证（2026-10-31）；视图层（数据页）待建。**

## 一、已建成的数据层（实测，勿重建）

| 项 | 值 |
| --- | --- |
| 数据表 | **日程任务库** |
| `database_id` | `YhdV6Mz7zhe6f1nuUM3vuK` |
| `space_id` | `m8FbJsGV5ZBOOiQ4ToXzIy`（个人空间「我的资料」） |
| `parent_node_id` | `lWqLFhWDt3Z9LCgSa7J7Gf`（文件夹「日程管理」） |
| 表链接 | `https://www.workbuddy.cn/space/d/YhdV6Mz7zhe6f1nuUM3vuK` |
| 容量上限 | 10,000 行 / 50 列 / 单行 1 MB；表 30 QPS、页 20 QPS |

## 二、字段与 ID（实测，写记录用**字段名**，不用 ID）

| 字段 | ID | 类型 | 取值 |
| --- | --- | --- | --- |
| 标题 | `hhp0MnQt` | text | 纯名称 |
| 类型 | `4hqEVBQW` | select | 事件 / 任务 / 习惯 |
| 状态 | `fJxiG1QS` | select | 未开始 / 进行中 / 完成 |
| 日期 | `U0sfnNtl` | date | `yyyy-mm-dd` |
| 开始 | `QH8K6nDg` | text | `HH:MM` |
| 结束 | `NQjDq7cd` | text | `HH:MM` |
| 优先级 | `gIKnGjtV` | select | Must / Should / Could |
| 象限 | `QcRSbM2m` | select | Q1 重要紧急 / Q2 重要不紧急 / Q3 紧急不重要 / Q4 都不 |
| 详情 | `K54XVoyl` | text | 集合、着装、交通、入口链接 |
| 幂等键 | `scIrHZih` | text | `<日期>-<slug>` |
| 渠道 | `hjlQOIAQ` | multi_select | 本地归档 / 资料库 / 飞书日历 |

## 三、写入格式（PropertyValue，实测通过）

```json
{
  "标题": { "text": "客户面谈-张先生" },
  "类型": { "select": "事件" },
  "状态": { "select": "进行中" },
  "日期": { "date": "2026-11-02" },
  "开始": { "text": "14:00" },
  "结束": { "text": "15:30" },
  "优先级": { "select": "Must" },
  "象限": { "select": "Q1 重要紧急" },
  "详情": { "text": "线上腾讯会议，提前10分钟进入" },
  "幂等键": { "text": "2026-11-02-客户面谈-张先生" },
  "渠道": { "multi_select": ["本地归档", "资料库", "飞书日历"] }
}
```

要点：
- 必须用 `{ "<类型键>": 值 }` 的 oneof 结构，不能直接给裸值；
- `select` 可传选项文本或选项 ID，传文本更可读；
- `date` 传 `"YYYY-MM-DD"` 或完整 ISO 8601，读回为 `"YYYY-MM-DDTHH:MM:SSZ"`；
- **事件（event）不填 `状态`**——自绘看板按 `类型` 过滤，天然不显示事件。

## 四、写入步骤

```bash
LIB="<library skill dir>"
DB="YhdV6Mz7zhe6f1nuUM3vuK"

# 1) 幂等查重：按幂等键查询
python "$LIB/database/query_database_record.py" --database-id "$DB" \
  --filter '{"property":{"property":"幂等键","text":{"equals":"<幂等键>"}}}'

# 2) 未命中 → 批量新增（单次 1–100 条）
python "$LIB/database/batch_add_database_records.py" --database-id "$DB" --records '<JSON array>'

# 3) 命中 → 按 record_id 增量更新（未传字段保持原值）
python "$LIB/database/batch_update_database_records.py" --database-id "$DB" \
  --records '[{"record_id":"<rid>","properties":{"状态":{"select":"进行中"}}}]'

# 4) 回读核对（必做，`success:true` 不等于落库）
python "$LIB/database/get_database_record.py" --database-id "$DB" --record-id "<rid>"
```

**强制校验**：`batch_add` 返回的 `results[].success=true` **不能作为成功凭据**——必须 `get_database_record` 回读确认。

## 五、幂等策略

- 键：`幂等键` 字段（`<日期>-<slug>`）；
- 查重：写前按该字段 `equals` 查询；
- 命中 → 更新；未命中 → 新增；
- 同一幂等键在表内**只允许一条记录**。

## 六、状态流转（WIP 联动）

| 动作 | 操作 | 前置校验 |
| --- | --- | --- |
| 未开始 → 进行中 | update `状态` = 进行中 | **WIP 校验：当前「进行中」总数 < 3** |
| 进行中 → 完成 | update `状态` = 完成 | 无 |
| 顺延 | update `日期` + 详情追加「顺延自 <原日期>」 | 无 |
| 放弃 | update `状态` = 完成 + 详情标注「已放弃」 | 无 |

WIP 统计方式：

```bash
python "$LIB/database/query_database_record.py" --database-id "$DB" \
  --filter '{"property":{"property":"状态","select":{"equals":"进行中"}}}'
```

## 七、读回（周复盘取数）

- 本周完成项：`状态 = 完成` 且 `日期` 落在本周区间；
- 当前并行项：`状态 = 进行中` 全部取出，用于 WIP 校验与复盘；
- 读整表：`get_database_content.py` 输出 CSV 文本。

## 八、视图层（已建成，2026-10-31）

| 项 | 值 |
| --- | --- |
| 页面 | **日程工作台** |
| `node_block_id` | `YELA5MsbjuaTIspx7xZdKw` |
| 链接 | `https://www.workbuddy.cn/space/d/YELA5MsbjuaTIspx7xZdKw` |
| 位置 | 我的资料 / 日程管理 |
| 绑定 | page ↔ database 关系已建立（`page_database_relation --page-id ... --action list` 确认） |
| 源文件 | 本工作空间 `00-临时处理/schedule_board.html`（改动后用 `--node-block-id` 覆盖导入） |

两个 Tab、三种视图（日历内含「月 / 周」切换）：

| 视图 | 数据过滤 | 交互 |
| --- | --- | --- |
| **看板** | `类型 ∈ {任务, 习惯}`，按 `状态` 分三列 | 卡片按钮「开始 / 完成 / 退回」；点「开始」时做 WIP 校验（超限弹确认，不阻断） |
| **日历 · 月** | 事件显示色块（时间+标题）；任务截止显示小标记（P2 放宽：仅日历可见，不进看板列） | 切换月份、点日期看当日详情 |
| **日历 · 周** | **时间轴网格**：左列 06:00–24:00 每小时 48px，右侧 7 列；事件按起止绝对定位（最小高 20px）；无开始时间的事件与任务截止进「全天」行；当天显示红色当前时间线 | 上/下周切换、点列头看详情；**<720px 自动退化为逐日列表**（保留时间与标题，任务标「截止」） |

**时间轴常量**：`DAY_START_H = 7`、`DAY_END_H = 24`（17 个小时段）。

**非均匀小时高度（2026-10-31 二次调优，解决"周视图过高"）**：

| 常量 | 值 | 含义 |
| --- | --- | --- |
| `HOUR_EMPTY`（A） | 26px | 整周该小时**无任何安排**时的高度 |
| `HOUR_BUSY`（B） | 52px | 该小时有安排时的基准高度 |
| `HOUR_BUSY_MAX` | 96px | B 的上限（同一小时多条安排时按 `+8px/条` 递增） |

**关键约束：7 列必须共享同一套小时高度**，否则左侧时间刻度与各列事件会横向错位。因此"该小时是否加高"按**整周判定**——周内任一天该小时有事件，整行用 B；全部为空则用 A。

**定位算法**（不能用 `分钟/60 × 固定高`）：

1. `computeRowHeights()` 先算出 17 个小时段的高度与累积偏移 `offsets[]`；
2. `segTop(minute)`：`offsets[idx] + (该小时内分钟/60) × heights[idx]`；
3. `segHeight(s, e)`：按小时切段，逐段 `(段内分钟/60) × 该段高度` 累加；
4. 小时线由 17 个 `.wk-slot` 的 `border-top` 提供（非均匀后无法再用 `repeating-linear-gradient`）。

**实测效果**（2026-11-01~07，仅 1 个 1.5h 事件）：15×26 + 2×52 = **494px**，较原均分方案（17×44=748px）减少约 **34%**。

**月历 1:1 方格（同期调优）**：`.cell{aspect-ratio:1/1}`；渲染格数改按需计算——`rows = ceil((首日偏移 + 当月天数)/7)`，只渲染 `rows×7` 格（5 或 6 行），不再固定 42 格，省掉一行空行。移动端覆盖为 `aspect-ratio:auto; min-height:64px`。

**布局与自适应（2026-10-31 调优，解决"宽屏局促 + 周视图需滚动"）**：

| 问题 | 根因 | 改法 |
| --- | --- | --- |
| 宽屏显局促 | `.app{max-width:1120px}` 硬限宽 | 改 `--page-max:1360px`；看板列距、卡片内距同步放宽 |
| 顶栏占两行 | 状态条独立成行 | 状态条移入顶栏右侧（`margin-left:auto`），省约 56px 高度 |
| 周视图必须内部滚动 | `.wk-scroll{max-height:620px}` 把 864px 时间轴塞进 620px 盒 | 取消固定高度，改 `overflow:visible`；每小时高度改由 JS 计算 |
| 时间轴过高 | 06:00–24:00 共 18 小时 | 改 **07:00 起（17 小时）**——06 段几乎无安排 |
| 详情区挤压时间轴 | 详情区常驻 | **周模式默认隐藏**（`.cal-detail.week-mode`），点列头按需展开 |

**每小时高度计算**：`hourH = clamp(30, 76, (视口高 − 周视图顶部偏移 − 18) / 17)`，写入 CSS 变量 `--hour-h`；窗口 `resize` 后 180ms 去抖重算并重绘。屏幕极矮时触底 30px，此时允许整页滚动（不做内部滚动盒）。


**实现要点（改动时必守）**：

- **ES5**：只用 `function` / `var`，禁用箭头函数、`let`/`const`、模板字符串、`for...of`、`Array.from`；
- **记录主键是 `_id`**（系统字段，随 query 结果返回）——改状态用
  `db.updateRecord({ databaseId, recordId: row._id, properties: { '状态': { select: '进行中' } } })`；
- 分页三重保险：`guard > 100` 熔断、`nextCursor !== startCursor`、本页非空才续翻；
- `onUpdated` 订阅 + 300ms 去抖，重查走同一 `loadAll`；
- 绑定标记 `data-sp-bindable="database"` + `data-sp-database-id` 成对出现（统计数字与计数徽标）；
- 无 SDK 环境降级为提示文案，不得报错白屏。

**质量门记录**：

- `lint_page_quality.py --has-database` → **`MINDX_PAGE_QUALITY_OK`**（PQ005 以 `--ack` 放行：三处 innerHTML 右侧为累积结构字符串，动态值均经 `escapeHtml()` 转义，静态检测无法追踪）；
- `lint_database_sdk_usage.py` 在本机 Python 3.13.14 下**无法运行**（SIGTERM，最小样本亦然）——已按 DSDK 规则**逐条人工核验**：调用携带 databaseId、sorts 字段真实存在、只从 `result.results` 取数、绑定标记成对、分页完整、无截断、catch 中无 mock 假数据。

## 八之一、内容更新方式

页面改动流程：改本地 `schedule_board.html` → 重跑质量门 → 覆盖导入：

```bash
python "$LIB/page/import_html.py" "<本地 html>" \
  --node-block-id "YELA5MsbjuaTIspx7xZdKw" \
  --databases '[{"id":"YhdV6Mz7zhe6f1nuUM3vuK"}]'
```


## 九、失败处理

| 情形 | 处理 |
| --- | --- |
| 写记录失败 | 声明 + 登记待补；本地与文档版成果保留 |
| `success:true` 但回读无记录 | 按失败处理，重新写入一次；再失败即上报 |
| 字段名/选项不匹配 | 先 `get_database_schema.py` 核对最新 schema，不得盲目重试 |
| 鉴权失败 | 提示完成授权，结束本轮，不阻塞其他渠道 |
