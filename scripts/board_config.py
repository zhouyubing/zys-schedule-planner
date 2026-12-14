#!/usr/bin/env python3
"""board_config.py — WorkBuddy 工作台看板的资源标识读写。

v2.2.0 起：**配置只有一个来源** —— `<日程根>/config.json` 的
`channels.workbuddy-board.keys.*`。本脚本不再猜测任何目录，
也不再把配置写到技能目录（v2.1.0 的 `widget-config.json` 方案已废弃）。

"日程根" 由 `scripts/onboard.py` 的同一套规则解析：
    环境变量 ZYS_SCHEDULE_HOME → 技能目录 user-config.json 的 home → 报错引导。

用法：
    python scripts/board_config.py path                    # 打印 config.json 路径
    python scripts/board_config.py list                    # 列出本渠道全部键与填写状态
    python scripts/board_config.py set database_id <值>     # 写入单个键
    python scripts/board_config.py get database_id         # 读取；缺失时退出码 2

未配置日程根时直接报错并指向 onboard.py，不做任何回退。
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from onboard import (  # noqa: E402  复用唯一解析逻辑，避免两套实现漂移
    CHANNELS,
    config_path,
    load_config,
    resolve_home,
    save_config,
)

CHANNEL = "workbuddy-board"

KEYS = {
    "database_id": "数据表 ID（日程任务库）",
    "space_id": "空间 ID（表所在空间）",
    "parent_node_id": "父节点 ID（表所在文件夹 = 数据页所在文件夹）",
    "page_node_block_id": "数据页块 ID（表的 parentId）",
    "database_url": "数据表链接（可选）",
    "page_url": "数据页链接（可选）",
}

MISSING_HINT = (
    "未配置日程根目录。请先执行：\n"
    '  python scripts/onboard.py --init-home "<你希望存放日程的文件夹>"'
)


def _load_keys() -> dict:
    try:
        home = resolve_home()
    except SystemExit:
        raise SystemExit(MISSING_HINT)
    cfg = load_config(home)
    return cfg.get("channels", {}).get(CHANNEL, {}).get("keys", {}) or {}


def _save_key(key: str, value: str) -> None:
    try:
        home = resolve_home()
    except SystemExit:
        raise SystemExit(MISSING_HINT)
    cfg = load_config(home)
    entry = cfg.setdefault("channels", {}).setdefault(CHANNEL, {})
    entry.setdefault("keys", {})[key] = value
    entry["enabled"] = True
    entry["status"] = "configured"
    save_config(cfg, home)


def cmd_path(_args) -> int:
    try:
        home = resolve_home()
    except SystemExit:
        raise SystemExit(MISSING_HINT)
    print(config_path(home))
    return 0


def cmd_get(args) -> int:
    if args.key not in KEYS:
        print(f"未知键：{args.key}\n可用键：{', '.join(KEYS)}", file=sys.stderr)
        return 2
    val = (_load_keys() or {}).get(args.key, "")
    if not val:
        print(
            f"未配置 {CHANNEL}.{args.key}。\n"
            f"  方式一：python scripts/onboard.py --set-channel-key {CHANNEL} --key {args.key} --value <值>\n"
            f"  方式二：python scripts/board_config.py set {args.key} <值>",
            file=sys.stderr,
        )
        return 2
    print(val)
    return 0


def cmd_set(args) -> int:
    if args.key not in KEYS:
        print(f"未知键：{args.key}\n可用键：{', '.join(KEYS)}", file=sys.stderr)
        return 2
    _save_key(args.key, args.value)
    print(f"已设置 {CHANNEL}.{args.key} = {args.value}")
    return 0


def cmd_list(_args) -> int:
    try:
        home = resolve_home()
    except SystemExit:
        raise SystemExit(MISSING_HINT)
    keys = _load_keys()
    print(f"配置文件：{config_path(home)}")
    print(f"渠道：{CHANNEL}（{CHANNELS[CHANNEL][1]}）\n")
    missing = []
    for key, desc in KEYS.items():
        val = keys.get(key, "")
        print(f"  {'✓' if val else '·'} {key:20s} {val or '（未填）':<44s} {desc}")
        if not val:
            missing.append(key)
    if missing:
        print(f"\n未填：{', '.join(missing)}")
        print("提示：至少要填 database_id；其余可在建表建页后从回执补。")
    else:
        print("\n全部已填。")
    return 0


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="WorkBuddy 工作台看板资源标识读写")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="列出全部键与填写状态").set_defaults(func=cmd_list)
    sub.add_parser("path", help="打印 config.json 路径").set_defaults(func=cmd_path)

    p_get = sub.add_parser("get", help="读取单个键（缺失时退出码 2）")
    p_get.add_argument("key", choices=list(KEYS))
    p_get.set_defaults(func=cmd_get)

    p_set = sub.add_parser("set", help="写入单个键")
    p_set.add_argument("key", choices=list(KEYS))
    p_set.add_argument("value")
    p_set.set_defaults(func=cmd_set)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
