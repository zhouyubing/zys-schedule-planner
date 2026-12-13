#!/usr/bin/env python3
"""board_config.py — WorkBuddy 工作台看板的本地配置读写。

用途：`workbuddy-board` 适配器所需的资源标识（数据表 ID、空间 ID、父节点 ID、
页面块 ID）不再硬编码在技能文档中，统一由本脚本读写。

配置文件位置（与 profile.md 同目录，随 profile 迁移）：
    <profile 所在目录>/widget-config.json

用法：
    python scripts/board_config.py init                      # 交互式引导写入全部键
    python scripts/board_config.py set database_id <值>
    python scripts/board_config.py get database_id           # 缺失时退出码 2
    python scripts/board_config.py list                      # 打印全部键与是否已填
    python scripts/board_config.py path                      # 打印配置文件绝对路径

设计约束：
- 只读写本地 JSON，不联网、不调用任何平台接口。
- 绝不把配置值写入技能目录或版本库（配置文件位于用户工作区）。
- 缺键时明确报错并给出 `init` 提示，不返回猜测值。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

CONFIG_NAME = "widget-config.json"

KEYS = {
    "database_id": "数据表 ID（日程任务库）",
    "space_id": "空间 ID（表所在空间）",
    "parent_node_id": "父节点 ID（表所在文件夹）",
    "page_node_block_id": "数据页块 ID（看板/日历工作台页面）",
    "database_url": "数据表链接（可选，https://…/space/d/<id>）",
    "page_url": "数据页链接（可选，https://…/space/d/<id>）",
}

PLACEHOLDER = "{{%s}}"


def profile_dir() -> Path:
    """按与 SKILL.md 一致的优先级定位 profile 目录。

    定位失败时**直接报错退出**，绝不回退到当前工作目录——否则配置文件会被写进
    技能目录并被同步到公开仓库（内含用户私有资源标识）。
    """
    env = os.environ.get("ZYS_SCHEDULE_PROFILE")
    if env:
        p = Path(env).expanduser()
        return p.parent if p.suffix else p

    markers = [
        "01-日程管理/记忆",
        "01-工作规划/日程管理/记忆",
        "日程管理/记忆",
    ]
    roots = [Path.cwd(), Path.home() / "Documents" / "WorkBuddy"]
    hits: list[Path] = []
    for root in roots:
        if not root.is_dir():
            continue
        for marker in markers:
            direct = root / marker
            if direct.is_dir():
                hits.append(direct)
            # 家目录下多工作区：<WorkBuddy>/<工作区>/<marker>
            for match in sorted(root.glob(f"*/{marker}")):
                if match.is_dir():
                    hits.append(match)

    # 去重并保持顺序
    seen, unique = set(), []
    for h in hits:
        key = str(h.resolve()).lower()
        if key not in seen:
            seen.add(key)
            unique.append(h)

    if len(unique) == 1:
        return unique[0]
    if len(unique) > 1:
        listed = "\n".join(f"  - {p}" for p in unique)
        raise SystemExit(
            f"找到多个候选 profile 目录，请用 ZYS_SCHEDULE_PROFILE 明确指定其一：\n{listed}"
        )

    raise SystemExit(
        "未找到 profile 目录。请任选其一：\n"
        "  1) 设置环境变量 ZYS_SCHEDULE_PROFILE 指向 profile.md 的绝对路径；\n"
        "  2) 先在当前工作区创建 01-工作规划/日程管理/记忆/ 目录。\n"
        "（配置不得写入技能目录，故此处不提供回退路径。）"
    )


def config_path() -> Path:
    return profile_dir() / CONFIG_NAME


def load() -> dict:
    p = config_path()
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError) as exc:
        print(f"配置文件解析失败：{p}（{exc}）", file=sys.stderr)
        return {}


def save(data: dict) -> None:
    p = config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_init(_args) -> int:
    data = load()
    print(f"配置文件：{config_path()}\n留空则跳过该项（可稍后 set 补填）。\n")
    for key, desc in KEYS.items():
        cur = data.get(key, "")
        hint = f"（当前：{cur}）" if cur else ""
        val = input(f"{desc} [{key}]{hint}: ").strip()
        if val:
            data[key] = val
    save(data)
    print("\n已写入。核对：")
    return cmd_list(None)


def cmd_set(args) -> int:
    if args.key not in KEYS:
        print(f"未知键：{args.key}\n可用键：{', '.join(KEYS)}", file=sys.stderr)
        return 2
    data = load()
    data[args.key] = args.value
    save(data)
    print(f"已设置 {args.key} = {args.value}")
    return 0


def cmd_get(args) -> int:
    if args.key not in KEYS:
        print(f"未知键：{args.key}\n可用键：{', '.join(KEYS)}", file=sys.stderr)
        return 2
    val = load().get(args.key, "")
    if not val:
        print(
            f"未配置 {args.key}。请先运行 `python scripts/board_config.py init`，"
            f"或 `set {args.key} <值>`。",
            file=sys.stderr,
        )
        return 2
    print(val)
    return 0


def cmd_list(_args) -> int:
    data = load()
    print(f"配置文件：{config_path()}")
    missing = []
    for key, desc in KEYS.items():
        val = data.get(key, "")
        mark = "✓" if val else "·"
        print(f"  {mark} {key:20s} {val or '（未填）':<40s} {desc}")
        if not val:
            missing.append(key)
    if missing:
        print(f"\n未填：{', '.join(missing)}（看板适配器需要 database_id 等）")
    else:
        print("\n全部已填。")
    return 0


def cmd_path(_args) -> int:
    print(config_path())
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="WorkBuddy 工作台看板配置读写")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="交互式写入全部键").set_defaults(func=cmd_init)
    sub.add_parser("list", help="列出全部键与填写状态").set_defaults(func=cmd_list)
    sub.add_parser("path", help="打印配置文件路径").set_defaults(func=cmd_path)

    p_set = sub.add_parser("set", help="写入单个键")
    p_set.add_argument("key", choices=list(KEYS))
    p_set.add_argument("value")
    p_set.set_defaults(func=cmd_set)

    p_get = sub.add_parser("get", help="读取单个键（缺失时退出码 2）")
    p_get.add_argument("key", choices=list(KEYS))
    p_get.set_defaults(func=cmd_get)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
