#!/usr/bin/env python3
"""onboard.py — 首次配置（把「猜路径」换成「问用户」）。

设计原则
--------
1. **零预设**：本脚本不含任何默认业务目录。日程根目录必须由用户给出。
2. **单一来源**：配置只有一处真相 `<home>/config.json`；技能目录的
   `user-config.json` 仅作指针（只存 home），可由 `--init-home` 重建。
3. **可重入**：重复执行 `--init-home` 不会清空已选渠道与作息，只更新 home。

用法
----
    # 第 1 步（必做）：指定日程根目录，建目录结构并写配置
    python scripts/onboard.py --init-home "D:\\我的日程"

    # 第 0 步：登记当前 Agent 宿主（workbuddy|doubao|qwen|unknown）
    python scripts/onboard.py --set-host doubao

    # 第 2 步：开启/关闭渠道
    python scripts/onboard.py --enable-channel feishu-calendar
    python scripts/onboard.py --disable-channel workbuddy-board

    # 写宿主看板的资源标识（建表建页后回填）
    python scripts/onboard.py --set-channel-key workbuddy-board database_id <值>

    # 第 3 步：作息（未提供的字段保持原值或取默认）
    python scripts/onboard.py --set-work-hours '{"wake":"07:30","cutoff":"23:00"}'

    # 查看状态与摘要
    python scripts/onboard.py --status
    python scripts/onboard.py --status --json

退出码：0 成功；2 用法错误或前置未满足（如 home 未配置）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

CONFIG_NAME = "config.json"
POINTER_NAME = "user-config.json"
MEMO_DIR = "记忆"
SUB_DIRS = ("归档", "日志", MEMO_DIR, "备份")

TZ = timezone(timedelta(hours=8))

# 渠道登记表：名称 → (是否需外部资源, 说明)
CHANNELS = {
    "local-md":           (False, "本地 Markdown 归档（兜底，必开）"),
    "workbuddy-board":    (True,  "WorkBuddy 工作台看板"),
    "workbuddy-md":       (False, "WorkBuddy 资料库 Markdown 文档"),
    "feishu-calendar":    (False, "飞书日历（唯一原生提醒）"),
    "feishu-task":        (False, "飞书任务（task/habit，仅 todo/done 两态）"),
    "wecom-todo":         (False, "企业微信待办（proceed/finished 两态）"),
    "dingtalk-todo":      (False, "钉钉待办（仅 isDone 布尔；有 priority）"),
    "wecom-calendar":     (False, "企业微信日历（已实测）"),
    "dingtalk-calendar":  (False, "钉钉日历（已实测，自动建钉钉会议）"),
    "doubao-board":       (True,  "豆包工作看板（未实测，不可用）"),
    "qwen-board":         (True,  "千问办公看板（未实测，不可用）"),
}

# 未实测渠道：即使被 enable 也标记 unavailable，避免误调用
UNVERIFIED = {"doubao-board", "qwen-board"}

DEFAULT_WORK_HOURS = {
    "wake": "08:00",
    "meals": ["08:00", "12:00", "18:30"],
    "nap": False,
    "cutoff": "23:30",
    "focus": "afternoon_evening",
    "deep_hours_per_day": 6,
    "hard_tasks_per_day": 5,
    "wip_limit": 3,
}

# 给人看的时段标签
FOCUS_LABELS = {
    "morning": "上午",
    "afternoon": "下午",
    "evening": "晚上",
    "afternoon_evening": "下午到晚上",
    "morning_afternoon": "上午到下午",
    "all_day": "全天均衡",
}

HOSTS = {"workbuddy", "doubao", "qwen", "unknown"}


# ---------------------------------------------------------------- 定位

def pointer_path() -> Path:
    """指针文件固定在技能根目录（本脚本的上一级）。"""
    return Path(__file__).resolve().parent.parent / POINTER_NAME


def resolve_home() -> Path:
    """解析日程根目录。唯一顺序：环境变量 → 指针文件 → 报错。不猜任何默认路径。"""
    env = os.environ.get("ZYS_SCHEDULE_HOME", "").strip()
    if env:
        return Path(env).expanduser()

    p = pointer_path()
    if p.is_file():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError) as exc:
            raise SystemExit(f"指针文件损坏：{p}（{exc}）。请重新执行 --init-home。")
        home = str(data.get("home") or "").strip()
        if home:
            return Path(home).expanduser()

    raise SystemExit(
        "尚未配置日程目录。请先执行：\n"
        '  python scripts/onboard.py --init-home "<你希望存放日程的文件夹>"\n'
        "（例如 --init-home \"D:\\\\我的日程\"）"
    )


def config_path(home: Path | None = None) -> Path:
    return (home or resolve_home()) / CONFIG_NAME


# ---------------------------------------------------------------- 读写

def load_config(home: Path | None = None) -> dict:
    p = config_path(home)
    if not p.is_file():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError) as exc:
        raise SystemExit(f"配置文件损坏：{p}（{exc}）")


def save_config(cfg: dict, home: Path | None = None) -> Path:
    p = config_path(home)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return p


def now_iso() -> str:
    return datetime.now(TZ).replace(microsecond=0).isoformat()


# ---------------------------------------------------------------- 命令

def cmd_init_home(args) -> int:
    raw = (args.init_home or "").strip()
    if not raw:
        raise SystemExit("--init-home 需要一个文件夹路径")

    home = Path(raw).expanduser()
    if not home.is_absolute():
        raise SystemExit(f"请给出绝对路径（收到的是相对路径）：{raw}")

    # 可写校验：父目录必须存在且可写，或本目录已存在且可写
    try:
        home.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise SystemExit(f"无法创建目录：{home}（{exc}）。请换一个位置或先手动建好。")

    probe = home / ".zys_write_probe"
    try:
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
    except OSError as exc:
        raise SystemExit(f"该目录不可写：{home}（{exc}）")

    for name in SUB_DIRS:
        (home / name).mkdir(exist_ok=True)

    # 保留已选渠道/作息，只更新 home 与元信息
    cfg = load_config(home) if config_path(home).is_file() else {}
    cfg.setdefault("schema", 1)
    cfg["home"] = str(home)
    cfg.setdefault("host", "unknown")
    cfg.setdefault("channels", {"local-md": {"enabled": True, "status": "ready"}})
    cfg.setdefault("work_hours", dict(DEFAULT_WORK_HOURS))
    cfg["created_at"] = cfg.get("created_at") or now_iso()
    cfg["updated_at"] = now_iso()

    # 兜底渠道永远视为开启
    cfg["channels"].setdefault("local-md", {"enabled": True, "status": "ready"})
    cfg["channels"]["local-md"]["enabled"] = True
    cfg["channels"]["local-md"]["status"] = "ready"

    save_config(cfg, home)

    # 指针文件：只存 home
    pp = pointer_path()
    pp.write_text(
        json.dumps({"schema": 1, "home": str(home)}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    write_profile(home, cfg)

    print(f"✅ 日程目录已就绪：{home}")
    print(f"   已创建：{'、'.join(SUB_DIRS)}")
    print(f"   配置：{config_path(home)}")
    print(f"   指针：{pp}")
    print(f"   偏好：{home / MEMO_DIR / 'profile.md'}")
    return 0


def cmd_set_host(args) -> int:
    host = (args.set_host or "").strip()
    if host not in HOSTS:
        raise SystemExit(f"未知宿主：{host}。可选：{', '.join(sorted(HOSTS))}")
    home = resolve_home()
    cfg = load_config(home)
    cfg["host"] = host
    cfg["updated_at"] = now_iso()
    save_config(cfg, home)
    print(f"已登记宿主：{host}")
    return 0


def _set_channel(name: str, enabled: bool) -> int:
    if name not in CHANNELS:
        raise SystemExit(f"未知渠道：{name}。可选：{', '.join(CHANNELS)}")
    if name == "local-md" and not enabled:
        raise SystemExit("local-md 是兜底通道，不可关闭")
    home = resolve_home()
    cfg = load_config(home)
    ch = cfg.setdefault("channels", {})
    entry = ch.setdefault(name, {})
    entry["enabled"] = enabled
    if name in UNVERIFIED:
        entry["status"] = "unavailable"
        print(f"⚠️ {name} 目前仅为设计骨架（未实测），已登记但不会被调用。")
    else:
        entry.setdefault("status", "ready" if enabled else "disabled")
    cfg["updated_at"] = now_iso()
    save_config(cfg, home)
    print(f"{'已开启' if enabled else '已关闭'}：{name}（{CHANNELS[name][1]}）")
    return 0


def cmd_enable_channel(args) -> int:
    return _set_channel(args.enable_channel, True)


def cmd_disable_channel(args) -> int:
    return _set_channel(args.disable_channel, False)


def cmd_set_channel_key(args) -> int:
    name = args.set_channel_key
    if name not in CHANNELS:
        raise SystemExit(f"未知渠道：{name}")
    home = resolve_home()
    cfg = load_config(home)
    entry = cfg.setdefault("channels", {}).setdefault(name, {})
    keys = entry.setdefault("keys", {})
    keys[args.key] = args.value
    entry["status"] = "configured"
    entry["enabled"] = True
    cfg["updated_at"] = now_iso()
    save_config(cfg, home)
    print(f"已写入 {name}.{args.key} = {args.value}")
    return 0


def cmd_set_work_hours(args) -> int:
    raw = args.set_work_hours
    try:
        patch = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise SystemExit(f"--set-work-hours 需要 JSON 对象（{exc}）")
    if not isinstance(patch, dict):
        raise SystemExit("--set-work-hours 需要 JSON 对象")

    home = resolve_home()
    cfg = load_config(home)
    wh = cfg.setdefault("work_hours", dict(DEFAULT_WORK_HOURS))
    unknown = set(patch) - set(DEFAULT_WORK_HOURS)
    if unknown:
        print(f"⚠️ 忽略未知字段：{', '.join(sorted(unknown))}", file=sys.stderr)
    for k, v in patch.items():
        if k in DEFAULT_WORK_HOURS:
            wh[k] = v
    cfg["updated_at"] = now_iso()
    save_config(cfg, home)
    write_profile(home, cfg, force=True)
    print("已更新作息，并同步 profile.md")
    return 0


def cmd_status(args) -> int:
    try:
        home = resolve_home()
    except SystemExit:
        if args.json:
            print(json.dumps({"configured": False, "reason": "home_unset"}, ensure_ascii=False))
            return 0
        print("未配置：尚未指定日程目录。")
        print('  下一步：python scripts/onboard.py --init-home "<文件夹路径>"')
        return 0

    ok = home.is_dir()
    cfg = load_config(home) if ok else {}
    configured = bool(ok and cfg.get("home"))

    if args.json:
        print(json.dumps({
            "configured": configured,
            "home": str(home),
            "home_exists": ok,
            "host": cfg.get("host", "unknown"),
            "channels": cfg.get("channels", {}),
            "work_hours": cfg.get("work_hours", {}),
            "updated_at": cfg.get("updated_at"),
        }, ensure_ascii=False))
        return 0

    print(f"日程目录：{home}{'' if ok else '  ❌ 不存在'}")
    print(f"配置状态：{'✅ 已配置' if configured else '⚠️ 未完成'}")
    print(f"当前宿主：{cfg.get('host', 'unknown')}")
    print("\n渠道：")
    chs = cfg.get("channels", {}) or {"local-md": {"enabled": True, "status": "ready"}}
    for name in CHANNELS:
        e = chs.get(name)
        if not e:
            continue
        mark = "✓" if e.get("enabled") else "·"
        print(f"  {mark} {name:20s} {e.get('status', '-'):12s} {CHANNELS[name][1]}")
    wh = cfg.get("work_hours", {})
    if wh:
        meals = wh.get("meals") or []
        print("\n作息：")
        print(f"  起床 {wh.get('wake')}｜三餐 {' / '.join(meals)}｜"
              f"午休 {'有' if wh.get('nap') else '无'}｜收尾 {wh.get('cutoff')}")
    return 0


def write_profile(home: Path, cfg: dict, force: bool = False) -> None:
    """生成人可读的 profile.md。

    **已存在且非 force 时不覆盖**——用户可能手改过，或导入过旧偏好。
    需要在 resync 时强制重写，用 `--set-work-hours`（那是明确表达要改）。
    """
    memo = home / MEMO_DIR
    memo.mkdir(parents=True, exist_ok=True)
    target = memo / "profile.md"

    if target.is_file() and not force:
        print(f"ℹ️ 已存在偏好文件，保持不变：{target}")
        return

    wh = cfg.get("work_hours", DEFAULT_WORK_HOURS)
    chs = cfg.get("channels", {})
    enabled = [n for n, e in chs.items() if e.get("enabled")]

    lines = [
        "# 我的日程偏好",
        "",
        f"> 本文件由首次配置自动生成于 {cfg.get('created_at', now_iso())}。",
        "> 可以随时直接改；也可让助手说「改配置」重新走一遍问答。",
        "",
        "## 作息",
        "",
        f"- 起床：{wh.get('wake')}",
        f"- 三餐：{' / '.join(wh.get('meals') or [])}",
        f"- 午休：{'有' if wh.get('nap') else '无'}",
        f"- 收尾红线：{wh.get('cutoff')}（所有安排在此之前结束）",
        f"- 专注时段：{FOCUS_LABELS.get(wh.get('focus'), wh.get('focus'))}",
        "",
        "## 负载偏好",
        "",
        f"- 每日深度工作上上限：{wh.get('deep_hours_per_day')} 小时",
        f"- 每日高优先级硬任务上限：{wh.get('hard_tasks_per_day')} 项",
        f"- 并行进行中上限（WIP）：{wh.get('wip_limit')} 项",
        "",
        "## 已开启的同步渠道",
        "",
    ]
    if enabled:
        for n in enabled:
            lines.append(f"- {CHANNELS.get(n, (False, n))[1]}")
    else:
        lines.append("- 仅本地文件夹")
    lines.append("")
    lines.append("## 未开启（可要求开启）")
    lines.append("")
    for n, (need, desc) in CHANNELS.items():
        if n not in enabled:
            lines.append(f"- {desc}")
    lines.append("")
    memo = home / MEMO_DIR
    memo.mkdir(parents=True, exist_ok=True)
    (memo / "profile.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"   已生成偏好文件：{memo / 'profile.md'}")


def main() -> int:
    ap = argparse.ArgumentParser(description="日程秘书 · 首次配置与配置维护")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--init-home", metavar="PATH", help="指定日程根目录并完成初始化")
    g.add_argument("--set-host", metavar="HOST", help="登记当前宿主：workbuddy|doubao|qwen|unknown")
    g.add_argument("--enable-channel", metavar="NAME", help="开启渠道")
    g.add_argument("--disable-channel", metavar="NAME", help="关闭渠道")
    g.add_argument("--set-work-hours", metavar="JSON", help="更新作息（部分字段）")
    g.add_argument("--status", action="store_true", help="查看配置状态")
    g.add_argument("--set-channel-key", metavar="CHANNEL", help="写入某渠道的资源标识（配合 --key/--value）")

    ap.add_argument("--key", help="配合 --set-channel-key：键名，如 database_id")
    ap.add_argument("--value", help="配合 --set-channel-key：值")
    ap.add_argument("--json", action="store_true", help="配合 --status：输出机器可读 JSON")

    args = ap.parse_args()

    if args.init_home is not None:
        return cmd_init_home(args)
    if args.set_host is not None:
        return cmd_set_host(args)
    if args.enable_channel is not None:
        return cmd_enable_channel(args)
    if args.disable_channel is not None:
        return cmd_disable_channel(args)
    if args.set_work_hours is not None:
        return cmd_set_work_hours(args)
    if args.set_channel_key is not None:
        if not (args.key and args.value):
            raise SystemExit("--set-channel-key 需要同时提供 --key 与 --value")
        return cmd_set_channel_key(args)
    if args.status:
        return cmd_status(args)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
