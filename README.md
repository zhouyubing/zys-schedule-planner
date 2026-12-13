<h1 align="center">日程秘书（ZYS Schedule Planner）</h1>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-yellow.svg" alt="License"></a>
  <a href="#适配环境"><img src="https://img.shields.io/badge/Platform-WorkBuddy-lightgrey.svg" alt="Platform"></a>
  <a href="CHANGELOG.md"><img src="https://img.shields.io/badge/Version-2.1.0-green.svg" alt="Version"></a>
</p>

用方法论把日程与任务排明白：四象限、MoSCoW、精力曲线、时间块、番茄、看板法 + WIP 限制、PDCA 周复盘，再经**可插拔适配器**分发到你实际在用的地方——本地 Markdown、宿主看板、移动文档、日历。

> **核心不是某个日历的写入器，而是排程决策本身。** 渠道可换，内核不动。

## 作者

周永三 · <izhouyongsan@agent.qq.com> · https://zhouyongsan.cn

---

## 功能 / 工作流程

1. **意图闸门**——判断这次是做规划、还是纯日历读写（纯读写移交 `lark-calendar`）。
2. **规划内核**——捕获 → 澄清 → 定性（四象限 / MoSCoW）→ 落位（精力曲线）→ 缓冲 → 校验（负载 6h / 5 项；WIP ≤3）。
3. **双轨分流**——`event`（有起止）进日历；`task`/`habit`（有截止、有状态）进看板。
4. **两阶段确认**——先出「事件卡」（9 字段，零 IO），确认后才写。
5. **分层分发**——兜底 → 宿主看板 → 宿主文档 → 日历通道；单渠道失败不整链重来。
6. **周复盘（PDCA）**——完成/未完成/新增三组对比 → 归因 → **A 环节必须落到文件**。

## 安装

请帮我安装这个技能：https://github.com/zhouyubing/zys-schedule-planner

安装后直接投喂日程即可，例如「明天9:00见客户，11:00复盘会，下午写方案」。

## 适配环境

| 条件 | 要求 |
| --- | --- |
| 宿主 | WorkBuddy 桌面端（核心通道）；其他宿主仅 `local-md` 可用 |
| 必需 | 无——`local-md` 零依赖，装完即可用 |
| 可选 · 看板 | `workbuddy-html` 技能（建数据表 + 数据页）+ library 技能 `5.13.x` |
| 可选 · 移动文档 | library 技能的 `doc/` 模块 |
| 可选 · 飞书日历 | 飞书连接器 + `lark-calendar` 技能 |
| 不支持 | 企业微信 / 钉钉 / 豆包 / 千问四类通道目前**仅设计骨架，未实测，不可用** |

## 使用

1. **首次**：把 `assets/profile.template.md` 复制到你的工作区 `01-工作规划/日程管理/记忆/profile.md`，按自己情况改写（作息、精力曲线、负载偏好、渠道启用）。
2. **投喂**：「这周要做什么」「把这几件事放进看板」「明天排一下」——直接说，不需要记住命令。
3. **确认**：技能会先出一张事件卡，你确认或调整后再落盘。
4. **看板（可选）**：按 `references/adapters/workbuddy-board.md` §二 建表建页并写入配置。
5. **复盘**：周末说「复盘这周」，得到 PDCA 四问与下周计划。

## 已知限制

- **看板需首次配置**：数据表与页面要用 `workbuddy-html` 建成后，再用 `scripts/board_config.py` 写入资源 ID；未配置时该渠道不可用。
- **五个通道仅骨架**：飞书任务、企微日历、钉钉日历、豆包看板、千问看板均标注「未启用（待实测）」，**不会调用**。
- **接口版本敏感**：看板与文档适配器依据 library `5.13.x` 的脚本布局；该技能若再重构，命令需同步。
- **资料库限流**：单表 10,000 行 / 50 列；表 30 QPS、页 20 QPS。
- **看板为自绘页面**：非平台原生组件，交互体验取决于页面实现；移动端为按钮操作，不支持拖拽。
- **不提供执行力干预**：不督促、不打卡、不惩罚。

## 免责声明

本技能输出的是**排程建议**，不构成对任何时间安排效果的保证。日程与任务数据的写入、修改、删除由使用者自行确认；误写造成的影响需自行回滚（技能保留本地归档作为兜底）。涉及第三方平台（飞书、企业微信、钉钉等）的可用性、授权与数据结构变更，由对应平台决定，本技能仅做适配。

## 反馈与贡献

使用中遇到问题或有改进建议，欢迎[提 Issue](https://github.com/zhouyubing/zys-schedule-planner/issues)。
如果这个小技能帮到了你，给个 Star 是很好的鼓励。

## 许可

**MIT License**，详见 [`LICENSE`](LICENSE)。
