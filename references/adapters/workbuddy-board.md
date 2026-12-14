# 适配器 · workbuddy-board（WorkBuddy 工作台看板）

> 能力：`write` ✓｜`reminder` ✗｜`tags` ✓｜`status` ✓｜`calendar_view` ✓｜`read_back` ✓
> 定位：**任务状态流 + 日历视图主渠道**（R3-B：任务进看板，事件只进日历）。
> 层：`宿主看板层`（仅 WorkBuddy 宿主启用）。
> 状态：**已实现，需首次配置**（配置项见 §二）。

## 一、依赖前置（缺一不可）

| 依赖 | 用途 | 缺失后果 |
| --- | --- | --- |
| **`workbuddy-html` 技能** | 建「数据表 + 数据页」——平台现行口径：绑表页由该技能承载 | 无法建表建页，本适配器不可用 |
| **library 技能 `5.13.x`** 的 `database/` 模块 | 表内记录的查询、新增、更新、删除 | 读写命令全部失效 |
| 本地配置 `<日程根>/config.json` | 存放数据表 ID 等资源标识（`channels.workbuddy-board.keys.*`） | 命令无法定位目标表 |

> **适配器自身不含硬编码资源标识。** 所有 ID 一律经 `scripts/board_config.py` 读写，落在 `<日程根>/config.json`，不入版本库。

## 二、配置（两条路径，二选一）

> **先判断：资料库里是否已有「日程管理」文件夹 + 数据表 + 数据页？**
> 有 → 走 **A**（直接接入，不动数据）；没有 → 走 **B**（新建）。

### A · 已有资产直接接入（推荐，零重建）

适用于此前已建好「日程管理 / 日程工作台 / 日程任务库」的情形。**不要重建**，只需读出四个 ID 并写入配置。

**第 1 步 · 读 ID**

```bash
LIB="<library 技能基目录>"

# 1) 按表名查数据表（同时验证库可访问）
python3 "$LIB/database/db_query.py" --target "<数据表名>" --ask schema

# 2) 读该表节点：拿 parentId（= 数据页块 ID）与 spaceId
python3 "$LIB/space_api.py" space.workspace.node-info --node-id "<数据表ID>"

# 3) 读数据页节点：拿它的 parentId（= 所在文件夹 ID）
python3 "$LIB/space_api.py" space.workspace.node-info --node-id "<数据页块ID>"
```

**四个 ID 的对应关系**（务必分清，极易错位）：

| 配置键 | 取自 |
| --- | --- |
| `database_id` | 表本身的 `id` |
| `page_node_block_id` | **表的 `parentId`**（表挂在页面的 block 下） |
| `parent_node_id` | **页面的 `parentId`**（页面所在文件夹） |
| `space_id` | 表的 `spaceId`（三层相同） |

**第 2 步 · 写入配置**

```bash
python scripts/board_config.py set database_id <表 ID>
python scripts/board_config.py set page_node_block_id <表的 parentId>
python scripts/board_config.py set parent_node_id <页面的 parentId>
python scripts/board_config.py set space_id <spaceId>
python scripts/board_config.py list          # 核对六项全绿
```

**第 3 步 · 验证只读通道**（不改任何数据）

```bash
DB="$(python scripts/board_config.py get database_id)"
python3 "$LIB/database/db_query.py" --target "$DB" --ask schema
python3 "$LIB/database/db_query.py" --target "$DB" --ask records --limit 3
```

**第 4 步 · 打开页面**：`<page_url>?db=<database_id>`（页面会记住该值）。

### B · 从零新建（交给 `workbuddy-html`）

### 第 1 步 · 建表 + 建页

按 `workbuddy-html` 技能的 `scripts/workbench_create.py --stdin` 建一个工作台：

| spec 字段 | 取值 |
| --- | --- |
| `title` | 日程工作台 |
| `frontend` | 本技能 `assets/schedule_board.html` 的绝对路径 |
| `data_tables` | 见 §三 字段定义（原生表用 `{key, definition, seed?}` + `"dt:<key>"`；CSV 用 `{key, properties, records?}` + `"db:<key>"`） |
| `space_id` / `parent_id` | 目标空间与父文件夹（可选，省略则落「我的资料」） |

> 若平台未开通原生表（返回 `56190` / `not_enabled`），按 `workbuddy-html` 的 error-handling 指引改走 CSV 表。

### 第 2 步 · 读回标识

建成的三样东西各有一个 ID，全部要记下：

| 对象 | 从哪里取 |
| --- | --- |
| 数据表 ID | 建表回执 / 表的 `/space/d/<id>` 链接 |
| 数据页块 ID | 建页回执 / 页面的 `/space/d/<id>` 链接 |
| 空间 ID、父节点 ID | 建表回执（若指定了 `space_id` / `parent_id`） |

### 第 3 步 · 写入本地配置

```bash
python scripts/board_config.py set database_id <数据表ID>
python scripts/board_config.py set page_node_block_id <数据页块ID>
python scripts/board_config.py list          # 核对是否全部已填
```

> 配置写入 `<日程根>/config.json` 的 `channels.workbuddy-board.keys.*`。日程根若尚未指定，先跑
> `python scripts/onboard.py --init-home "<文件夹>"`。

**首次打开页面**：访问 `<页面链接>?db=<数据表ID>`，页面会记住该值（存 `localStorage`），之后直接打开即可。

## 三、字段定义

> **写记录用字段名，不用字段 ID。** 平台接受字段名文本，可读性更好；字段 ID 若需核对，用 `db_query.py --ask schema` 现取。

| 字段 | 类型 | 取值 | 必填 |
| --- | --- | --- | --- |
| 标题 | text | 纯名称（不含时间/地点/人物） | ✓ |
| 类型 | select | 事件 / 任务 / 习惯 | ✓ |
| 状态 | select | 未开始 / 进行中 / 完成 | task/habit 必填；**event 留空** |
| 日期 | date | `YYYY-MM-DD` | ✓ |
| 开始 | text | `HH:MM` | event 必填 |
| 结束 | text | `HH:MM` | event 必填 |
| 优先级 | select | Must / Should / Could | 建议 |
| 象限 | select | Q1 重要紧急 / Q2 重要不紧急 / Q3 紧急不重要 / Q4 都不 | 建议 |
| 详情 | text | 集合、着装、交通、入口链接 | 可选 |
| 幂等键 | text | `<日期>-<slug>` | ✓ |
| 渠道 | multi_select | 本地归档 / 资料库 / 飞书日历 | 可选 |

**写入结构**：必须用 `{ "<类型键>": 值 }` 的 oneof 形式，不能给裸值。

```json
{
  "标题": { "text": "客户面谈-A" },
  "类型": { "select": "事件" },
  "状态": { "select": "进行中" },
  "日期": { "date": "2026-12-15" },
  "开始": { "text": "14:00" },
  "结束": { "text": "15:30" },
  "优先级": { "select": "Must" },
  "象限": { "select": "Q1 重要紧急" },
  "详情": { "text": "线上会议，提前10分钟进入" },
  "幂等键": { "text": "2026-12-15-客户面谈-A" },
  "渠道": { "multi_select": ["本地归档", "资料库"] }
}
```

要点：
- `select` 可传选项文本或选项 ID，**传文本更可读**；
- `date` 传 `"YYYY-MM-DD"` 或完整 ISO 8601，读回为 `"YYYY-MM-DDTHH:MM:SSZ"`；
- **`event` 不填「状态」**——自绘看板按「类型」过滤，天然不显示事件。

## 四、命令（library 5.13.x 接口）

`$LIB` = library 技能的基目录；`$DB` 从配置读：

```bash
LIB="<library 技能基目录>"
DB="$(python scripts/board_config.py get database_id)"
```

### 4.1 查询（替代旧 `query_database_record` / `get_database_record` / `get_database_content`）

```bash
# 按幂等键查重（写前必做）
python3 "$LIB/database/db_query.py" --target "$DB" --ask records \
  --filter '{"property":{"property":"幂等键","text":{"equals":"<幂等键>"}}}'

# 取单条记录（回读校验）
python3 "$LIB/database/db_query.py" --target "$DB" --ask record --record-id "<rid>"

# 取表结构（字段名与选项核对）
python3 "$LIB/database/db_query.py" --target "$DB" --ask schema

# 统计（WIP 计数等）
python3 "$LIB/database/db_query.py" --target "$DB" --ask stats \
  --aggregates '{"property":"状态"}'

# 整表导出（周复盘取数、备份）
python3 "$LIB/database/db_query.py" --target "$DB" --ask csv
```

### 4.2 新增（替代旧 `batch_add_database_records`）

```bash
printf '%s' '<单个 record 的 properties JSON>' \
  | python3 "$LIB/database/db_create.py" --stdin
```

### 4.3 更新（替代旧 `batch_update_database_records`）

```bash
python3 "$LIB/database/db_edit.py" --target "$DB" \
  --record-id "<rid>" \
  --properties '{"状态":{"select":"进行中"}}'
```

> `db_edit.py` 未传的字段保持原值，可安全用于增量更新。**具体参数以 `db_edit.py --help` 为准**——若参数名与本例不符，以脚本帮助为准，不要盲试。

### 4.4 删除（替代旧 `delete`）

```bash
python3 "$LIB/database/db_delete.py" --target "$DB" --record-id "<rid>"
```

> 删除属不可逆操作：须先向用户列出待删记录并获确认，且只删本技能创建的记录。

### 4.5 强制校验

`db_create.py` 返回成功**不能作为落库凭据**——必须 `--ask record` 回读确认字段与内容。

## 五、幂等策略

| 项 | 规则 |
| --- | --- |
| 键 | 「幂等键」字段，格式 `<YYYY-MM-DD>-<slug(标题)>` |
| 查重 | 写前按该字段 `equals` 查询（§4.1 第一条） |
| 命中 | **更新**既有记录，不新建 |
| 未命中 | 新增 |
| 硬约束 | 同一幂等键在表内**只允许一条记录** |

## 六、状态流转（WIP 联动）

| 动作 | 操作 | 前置校验 |
| --- | --- | --- |
| 未开始 → 进行中 | 更新「状态」= 进行中 | **WIP 校验：当前「进行中」总数 < 3** |
| 进行中 → 完成 | 更新「状态」= 完成 | 无 |
| 顺延 | 更新「日期」+ 详情追加「顺延自 <原日期>」 | 无 |
| 放弃 | 更新「状态」= 完成 + 详情标注「已放弃」 | 无 |

WIP 统计：

```bash
python3 "$LIB/database/db_query.py" --target "$DB" --ask records \
  --filter '{"property":{"property":"状态","select":{"equals":"进行中"}}}'
```

超限处置（**不阻断，只提示**）：列出当前 3 项 → 请用户选「先完成哪件 / 哪件退回未开始」→ 用户坚持则放行并在归档备注记录例外。

## 七、读回（周复盘取数）

| 取什么 | 怎么取 |
| --- | --- |
| 本周完成项 | `状态 = 完成` 且 `日期` 落在本周区间 |
| 当前并行项 | `状态 = 进行中` 全部取出，用于 WIP 校验与复盘 |
| 整表快照 | `--ask csv` |

## 八、失败处理

| 情形 | 处理 |
| --- | --- |
| 配置缺键（`board_config get` 退出码 2） | 按提示补写该项，或重跑 `onboard.py --set-channel-key`；结束本轮，**不得猜 ID** |
| 写记录失败 | 声明 + 登记 `待补归档.md`；本地与文档版成果保留 |
| 返回成功但回读无记录 | 按失败处理，重写一次；再失败即上报 |
| 字段名/选项不匹配 | 先 `--ask schema` 核对最新结构，不得盲目重试 |
| 鉴权失败 | 提示完成授权，结束本轮，不阻塞其他渠道 |
| 表不存在（ID 失效） | 提示重新执行 §二 首次配置 |

## 九、页面参考实现

看板/日历双视图的 HTML 实现（时间轴常量、非均匀小时高度、`segTop` 位置算法、ES5 约束、质量门记录）见
[`workbuddy-board-page.md`](workbuddy-board-page.md)；页面源文件为 `assets/schedule_board.html`。

> 页面只读 URL 参数 `?db=<数据表ID>` 或 `localStorage` 中的库 ID，**不含任何硬编码标识**。首次使用需带参数访问一次。
