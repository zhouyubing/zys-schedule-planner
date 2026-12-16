# 适配器注册表（L4 调度层）

> 本层是**唯一允许排序与降级**的地方。内核（L1）与模型（L2）不得引用本表。
> **结构**：宿主 × 通道 二维矩阵。三个层——兜底层（永开）／通道层（按依赖+启用）／宿主看板层（按当前宿主匹配）。

## 一、分层总览

```
兜底层（任何宿主可用，零依赖）
└── local-md

通道层（按「连接器已装 + 用户启用」双条件）
├── feishu-calendar    飞书日历（event）            启用
├── feishu-task        飞书任务（task/habit）      启用（仅 todo/done 两态）
├── wecom-calendar     企业微信日历（event）        启用
├── wecom-todo         企业微信待办（task/habit）  启用（proceed/finished 两态）
├── dingtalk-calendar  钉钉日历（event）            启用（自动建钉钉会议）
└── dingtalk-todo      钉钉待办（task/habit）      启用（仅 isDone 布尔；有 priority）

宿主文档层（WorkBuddy 宿主）
└── workbuddy-md       Markdown 文档（移动阅读）

宿主看板层（按当前宿主匹配，不跨宿主调用）
├── workbuddy-board    WorkBuddy 工作台看板         启用（需首次配置）
├── doubao-board       豆包工作看板                 未启用·待实测
└── qwen-board         千问办公看板                 未启用·待实测
```

## 二、能力矩阵

| 适配器 | 层 | 宿主 / 依赖 | write | reminder | tags | status | calendar_view | read_back | 状态 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `local-md` | 兜底 | 任意，零依赖 | ✓ | ✗ | ✓ | ✓ | ✗ | ✓ | **启用（必开）** |
| `workbuddy-board` | 宿主看板 | WorkBuddy + `workbuddy-html` + library `database/` | ✓ | ✗ | ✓ | **✓** | **✓** | ✓ | **启用（需配置）** |
| `workbuddy-md` | 宿主文档 | WorkBuddy + library `doc/` | ✓ | ✗ | ✗ | ✗ | ✗ | ✓ | **启用** |
| `feishu-calendar` | 通道 | 飞书连接器 + `lark-calendar` | ✓ | **✓** | ✗ | ✗ | ✓ | ✓ | **启用** |
| `feishu-task` | 通道 | 飞书连接器（task scope） | ✓ | ✓ | ✗ | **◐**（仅 todo/done） | ✗ | ✓ | **启用** |
| `wecom-calendar` | 通道 | 企业微信连接器 + `wecom-cli` | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ | **启用** |
| `dingtalk-calendar` | 通道 | 钉钉连接器 + `dws` | ✓ | ✓ | ✗ | ✗ | ✓ | ✓ | **启用** |
| `wecom-todo` | 通道 | 企业微信连接器 + `wecom-cli` | ✓ | ✓ | ✗ | **◐**（proceed/finished） | ✗ | ✓ | **启用** |
| `dingtalk-todo` | 通道 | 钉钉连接器 + `dws` | ✓ | ✓ | ✓ | **◐**（仅 isDone） | ✗ | ✓ | **启用** |
| `doubao-board` | 宿主看板 | 豆包工作宿主 | 待实测 | 待实测 | 待实测 | 待实测 | 待实测 | 待实测 | **未启用（待实测）** |
| `qwen-board` | 宿主看板 | 千问办公宿主 | 待实测 | 待实测 | 待实测 | 待实测 | 待实测 | 待实测 | **未启用（待实测）** |

> `workbuddy-board` 是唯一同时具备 `status` + `calendar_view` 的适配器，对应 R3-B 的「任务进看板、事件进日历」。
> 具备原生提醒的适配器：`feishu-calendar`、`feishu-task`、`wecom-calendar`、`wecom-todo`、`dingtalk-calendar`、`dingtalk-todo`（六者均可提醒）。

## 三、分发顺序（分层，层间串行、层内按失败成本升序）

```
① 兜底层      local-md                     ← 必须最先成功
② 宿主看板层  workbuddy-board / 当前宿主对应 board
③ 宿主文档层  workbuddy-md
④ 通道层      feishu-calendar（event）/ feishu-task（task）
              wecom-calendar（event）/ wecom-todo（task）
              dingtalk-calendar（event）/ dingtalk-todo（task）
```

排序依据：

| 层 | 位置理由 |
| --- | --- |
| `local-md` | 零依赖，是**兜底底座**；它失败则整个任务失去可恢复点 |
| 宿主看板 | 结构化写入，失败成本低、可增量修正；任务状态流的真相源 |
| 宿主文档 | 需 token；成果面向移动阅读，失败可降级 |
| 通道 | 授权最易过期；写入最不可逆（飞书视频会议字段无法 patch 删除） |

**调度规则三条**：

1. **兜底层永远尝试**——`local-md` 必开不可关；
2. **通道层双重判定**——连接器未装 或 用户未启用 → 不调用（不是「失败」，是「未适用」）；
3. **宿主看板层按当前宿主匹配**——以 `profile.md` §五「当前宿主」为准，**不跨宿主调用**。

## 四、按对象类型过滤

| kind | 允许的适配器 |
| --- | --- |
| `event` | `local-md`、宿主看板（仅日历视图）、`workbuddy-md`、`feishu-calendar`、`wecom-calendar`、`dingtalk-calendar` |
| `task` | `local-md`、宿主看板（**看板列**）、`workbuddy-md`、`feishu-task` |
| `habit` | `local-md`、宿主看板（**看板列**）、`workbuddy-md`、`feishu-task` |

约束（R3-B）：
- `event` **不进看板列**——表中「状态」留空，自绘看板按「类型」过滤自然排除；
- `task` **不进日历事件**——无起止时间，写日历无意义；
- 例外：用户要求任务在日历占位时，额外建一条 `event` 记录，共享幂等键。

## 五、失败链与「未启用」的区分

| 情形 | 处理 |
| --- | --- |
| `local-md` 失败 | **严重故障**——先解决再继续，不得跳过、不得降级 |
| 宿主看板失败 | 声明 + 登记待补；本地成果保留（状态流可在补写时重建） |
| 宿主文档失败 | 降级声明 + 登记待补清单 + 保留本地成果 |
| 通道授权过期 | 走自愈流程（见对应适配器）→ 结束本轮 → 补齐后**单独重试** |
| 任一渠道失败 | 已成功渠道的成果**一律保留**，不整链重来 |

**「未启用」不等于「失败」**：目标渠道未启用时，不得尝试调用、不得登记待补，只需一句话说明：

> 「`<渠道名>` 当前未启用（需安装 `<依赖>` 并在 profile 中开启），本次未写入该渠道。」

**「未启用·待实测」的骨架适配器**（`doubao-board` / `qwen-board`）**一律不得调用**，回应口径：

> 「`<渠道名>` 适配器目前仅为设计骨架（未实测），尚不可用；本次落到已启用渠道。」

## 六、幂等校验（写前）

1. 按 `idempotency_key` 在目标渠道查既有记录：
   - `local-md`：查 `归档/日程_<日期>.md` 中是否已有同标题块；
   - `workbuddy-board`：`db_query.py --ask records` 按「幂等键」`equals` 查询；
   - `workbuddy-md`：查同日期同标题文档（命中则 `--node-id` 覆盖）；
   - `feishu-calendar`：按标题 + 日期窗口（当日 ±1 天）查重。
2. 命中 → **更新**既有记录；未命中 → 新建。
3. 严禁同一次操作在渠道内产生两条同幂等键记录。

## 七、接入新渠道的步骤（扩展性判据）

1. 新建 `adapters/<name>.md`，写清六项：能力声明、依赖前置、字段映射、失败处理、回读方式、幂等策略；
2. 在 §一 分层总览、§二 能力矩阵、§三 分发顺序、§八 启用状态中各加一行；
3. **L1 / L2 零改动**。

若必须改 L1 或 L2 才能接入，说明该渠道的抽象不成立，应重新审视设计，而不是把渠道逻辑塞进内核。

## 八、渠道启用状态

| 适配器 | 状态 | 说明 |
| --- | --- | --- |
| `local-md` | **启用（必开）** | 兜底底座，不可关闭 |
| `workbuddy-board` | **启用（需首次配置）** | 依赖 `workbuddy-html` 建表建页；配置见 `scripts/board_config.py` |
| `workbuddy-md` | 启用 | 移动端简洁阅读版（Markdown 文档） |
| `feishu-calendar` | 启用 | 对外可见 + 原生提醒 |
| `feishu-task` | 启用 | 飞书任务：两态（todo/done）+ 相对提醒；**无「进行中」**，WIP 见 `feishu-task.md` §五 |
| `wecom-calendar` | 启用 | 企微日程（调度 `wecom-cli calendar`）；三元组（时区/提醒秒）见适配器文档 |
| `dingtalk-calendar` | 启用 | 钉钉日程（`dws calendar`）；`+create` 自动建钉钉会议 |
| `doubao-board` | 未启用（待实测） | 骨架，需豆包工作宿主 |
| `wecom-todo` | 启用 | 企微待办（`wecom-cli todo`）；**`finish` 必须 `finished_all:true`** |
| `dingtalk-todo` | 启用 | 钉钉待办（`dws todo`）；仅有 isDone 布尔、有 priority |
| `qwen-board` | 未启用（待实测） | 骨架，需千问办公宿主 |

**宿主判定**：以 `<日程根>/config.json` 的 `host` 字段为准（首次配置时自动识别并登记）；缺失或为 `unknown` 时，在首次输出中提示补齐。

**启用判据**：以同文件的 `channels.<name>.enabled` 为准；`status=unavailable`（未实测骨架）**一律不得调用**。

未启用的适配器**不得调用**。**「未启用」不是「失败」**——只需一句话说明，不登记待补。
