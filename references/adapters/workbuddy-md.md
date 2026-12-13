# 适配器 · workbuddy-md（WorkBuddy Markdown 文档）

> 能力：`write` ✓｜`reminder` ✗｜`tags` ✗｜`status` ✗｜`calendar_view` ✗｜`read_back` ✓
> 定位：**移动端阅读版**。PC + APP / 小程序随时查看；只留结论，不写决策过程。
> 层：`宿主文档层`（仅 WorkBuddy 宿主启用）。
> 依赖：library 技能的 **`doc/` 模块**（创建与编辑 Markdown 文档）。

> **命名说明**：本适配器输出的是 **Markdown 正文**，故命名 `workbuddy-md`；技能内的模块目录名为 `doc/`（`doc/entry.md`：「Create, read, and edit ordinary documents using Markdown」）。二者不矛盾——对外按产物格式命名，对内依赖 `doc/` 模块。

## 一、内容规格

- 标题：`日程_YYYY-MM-DD`
- 正文：当日时间线表格 + 关键注意事项；任务表（若有）；手机小屏优化
- **不得出现**：取舍理由、备选方案对比、决策过程（这些只进本地日志）

## 二、执行链（四步）

### 1. 鉴权

静默运行 `runtime_context.py` 判定模式；client 模式经 `ToolSearch` + `DeferExecuteTool` 走 `connect_open_platform`（`skill_id=library`）换取 token。失败即停、转第 4 步降级。

### 2. 定位目录

确保「我的资料」下存在「日程管理」文件夹（`manage/create_folder.py`；纯容器节点，已存在则复用 `nodeBlockId`，不重复创建）。

### 3. 写入文档（library 5.13.x 接口）

```bash
LIB="<library 技能基目录>"

# 新建：正文走 Markdown 文件，避免 heredoc 尾换行问题
python3 "$LIB/doc/scripts/document.py" create \
  --title "日程_YYYY-MM-DD" \
  --content-file "<正文 .md 路径>" \
  --space-id "<空间ID>" \
  --parent-id "<日程管理文件夹ID>"

# 已存在 → 覆盖写回（保留原节点 ID 与链接，不新建版本）
python3 "$LIB/doc/scripts/document.py" create \
  --node-id "<既有文档链接或 ID>" \
  --content-file "<正文 .md 路径>"
```

> **以 `document.py --help` 为准**——若参数名与本例不符，按脚本帮助执行，不要盲试。

**回执处理**：新建成功回 `data.url`，向用户回报该链接；覆盖写须确认 `data.overwrite_status: overwritten`，**不得把覆盖成功报成新建**。

### 4. 失败降级

任一步失败（鉴权 / 网络 / 权限）→ 立即降级为本地归档，并在对话内**明确声明「资料库归档失败、已落本地」**，同时登记待补清单。**禁止静默降级。**

## 三、待补归档清单（`记忆/待补归档.md`）

- **位置**：与 `profile.md` 同目录，随 profile 一起迁移，不单独硬编码。
- **写入时机**：任一日期归档失败或被降级时追加一行。

| 日程日期 | 降级时间 | 失败环节 | 余留动作 | 已补归档 |
| --- | --- | --- | --- | --- |
| YYYY-MM-DD | YYYY-MM-DD HH:MM | 鉴权 / 网络 / 权限 | 补写资料库 `日程_YYYY-MM-DD` | 否 |

- **补归档时机**：① 下次执行任意日程任务时顺带检查；② 用户询问是否漏归档；③ 周复盘时统一清理。
- **关闭条件**：补写成功后标记「已补归档 = 是」，**不删除历史行**（保留失败审计痕迹）。

## 四、幂等

以「日期 + 标题」为准：同日期同标题文档存在即用 `--node-id` 覆盖写回，不新建；节点 ID 与链接保持不变。

## 五、写入顺序

分发链的文档层（见 `_registry.md` §二）。
