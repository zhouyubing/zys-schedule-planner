#!/usr/bin/env python3
"""check_feishu_cli.py — 飞书通道（feishu-calendar / feishu-task）的 CLI 可用性判据。

为什么要有这个脚本
------------------
飞书两个适配器实际执行的命令是 `lark-cli`，**不是**连接器专有的 MCP 调用。
桌面端里「飞书连接器」只是把 CLI 装好并授权好的便捷外壳；在云电脑/沙箱这类
没有连接器面板的环境，只要 CLI 已装且已授权，两个飞书渠道同样可用。

三态判据（分发前必跑）：

| 输出            | 含义                        | 处理                                          |
| --------------- | --------------------------- | --------------------------------------------- |
| `READY`         | CLI 已装、用户授权可用      | 按适配器命令分发（`--as user`）               |
| `NOT_READY`     | CLI 已装、授权缺失/过期     | 走「授权自愈」（展示二维码后结束本轮），**不是**「未启用」 |
| `NOT_INSTALLED` | 找不到 lark-cli             | 才是「依赖未装」，按未启用口径说明            |

`needs_refresh` 视为 READY（下次真实调用时自动刷新），不触发重扫。

用法
----
    python scripts/check_feishu_cli.py              # 一行状态
    python scripts/check_feishu_cli.py --json       # 结构化输出
    python scripts/check_feishu_cli.py --quiet      # 只输出状态词

退出码：0 = READY；2 = NOT_READY；3 = NOT_INSTALLED。
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

OK_STATUSES = {"valid", "active", "ready", "ok", "needs_refresh"}
BAD_STATUSES = {"expired", "invalid", "revoked", "unauthorized", "missing", "none"}


def find_cli() -> str | None:
    for name in ("lark-cli", "lark-cli.cmd", "lark-cli.exe"):
        path = shutil.which(name)
        if path:
            return path
    return None


def cli_version(exe: str) -> str:
    try:
        r = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20)
        return (r.stdout or r.stderr or "").strip().splitlines()[0][:120] if (r.stdout or r.stderr) else ""
    except Exception:
        return ""


def auth_status(exe: str):
    """返回 (user_identity: dict | None, error: str | None)。"""
    try:
        r = subprocess.run(
            [exe, "auth", "status", "--json"],
            capture_output=True, text=True, timeout=40,
            encoding="utf-8", errors="replace",
        )
    except Exception as exc:  # noqa: BLE001
        return None, f"调用 auth status 失败：{exc}"

    raw = (r.stdout or "").strip()
    if not raw:
        return None, f"auth status 无输出（stderr: {(r.stderr or '')[:200]}）"
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None, f"auth status 返回非 JSON：{raw[:200]}"

    user = (data.get("identities") or {}).get("user")
    if not isinstance(user, dict):
        return None, "返回体缺少 identities.user"
    return user, None


def evaluate() -> dict:
    exe = find_cli()
    if not exe:
        return {
            "state": "NOT_INSTALLED",
            "message": "未找到 lark-cli：飞书日历/任务渠道依赖未装，按「未启用」口径说明。",
            "hint": "npm install -g @larksuite/cli，然后 lark-cli config init / auth login --recommend",
        }

    version = cli_version(exe)
    user, err = auth_status(exe)
    if err or user is None:
        return {
            "state": "NOT_READY", "message": err or "无法判定授权状态", "cli": exe, "version": version,
            "hint": "先跑 lark-cli auth status 人工确认；不要当作「未启用」跳过。",
        }

    available = bool(user.get("available"))
    status = str(user.get("tokenStatus") or user.get("status") or "").strip().lower()

    if available and status in OK_STATUSES:
        note = "（needs_refresh：下次真实调用会自动刷新，无需重扫）" if status == "needs_refresh" else ""
        return {"state": "READY", "message": f"飞书 CLI 可用{note}", "cli": exe,
                "version": version, "token_status": status}
    if available and status not in BAD_STATUSES:
        # 未知但 available=true：按可用处理并标注，避免误判成未启用
        return {"state": "READY", "message": f"飞书 CLI 可用（token 状态：{status or '未知'}）",
                "cli": exe, "version": version, "token_status": status}

    return {
        "state": "NOT_READY",
        "message": f"飞书 CLI 已装但用户授权不可用（available={available}, status={status or '空'}）",
        "cli": exe, "version": version, "token_status": status,
        "hint": "走适配器「授权自愈」：auth login --no-wait 拿链接 → 展示二维码 → 结束本轮；这不是「未启用」。",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="飞书 CLI 三态判据（READY / NOT_READY / NOT_INSTALLED）")
    ap.add_argument("--json", action="store_true", help="输出结构化 JSON")
    ap.add_argument("--quiet", action="store_true", help="只输出状态词")
    args = ap.parse_args()

    res = evaluate()
    code = {"READY": 0, "NOT_READY": 2, "NOT_INSTALLED": 3}.get(res["state"], 2)

    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    elif args.quiet:
        print(res["state"])
    else:
        print(res["state"])
        print(res["message"])
        if res.get("hint"):
            print("提示：" + res["hint"])
    return code


if __name__ == "__main__":
    sys.exit(main())
