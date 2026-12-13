#!/usr/bin/env python3
"""gen_feishu_payload.py — 生成飞书日历事件 payload（JSON）。

解决的问题：飞书完整 API 要求 `start_time` / `end_time` 用 **Unix 秒时间戳**，
且必须显式带 `"timezone": "Asia/Shanghai"`。容器或宿主的默认时区不可依赖，
故统一由此脚本换算。

用法：
    # 单次事件（普通）
    python scripts/gen_feishu_payload.py \
        --title "客户面谈" \
        --start 2026-12-15T14:00 \
        --end   2026-12-15T15:30 \
        --desc-file detail.md \
        --reminder 10

    # 全天/多日事件
    python scripts/gen_feishu_payload.py \
        --title "项目冲刺周" --allday \
        --start-date 2026-12-15 --end-date 2026-12-19

    # 输出到文件（不带 --out 则打印到 stdout）
    python scripts/gen_feishu_payload.py ... --out payload.json

约束：
- 只做时间换算与字段组装，**不调用任何网络接口**。
- 时区固定 Asia/Shanghai（UTC+8，无夏令时）。
- `--desc-file` 内容写入 `description_rich`（Markdown），空则省略该字段。
- 提醒分钟数范围 ±20160（飞书限制），超出直接报错。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone, timedelta

TZ = timezone(timedelta(hours=8))
TZ_NAME = "Asia/Shanghai"
REMINDER_LIMIT = 20160


def parse_local(value: str, fmt: str) -> datetime:
    try:
        return datetime.strptime(value, fmt).replace(tzinfo=TZ)
    except ValueError:
        raise SystemExit(f"时间格式不符，期望 {fmt}：{value!r}")


def build(args) -> dict:
    if args.reminder is not None and abs(args.reminder) > REMINDER_LIMIT:
        raise SystemExit(f"--reminder 超出飞书限制 ±{REMINDER_LIMIT}：{args.reminder}")

    payload: dict = {"summary": args.title}

    if args.allday:
        start = parse_local(args.start_date, "%Y-%m-%d").date().isoformat()
        end = parse_local(args.end_date, "%Y-%m-%d").date().isoformat()
        payload["start_time"] = {"date": start}
        payload["end_time"] = {"date": end}
    else:
        start = parse_local(args.start, "%Y-%m-%dT%H:%M")
        end = parse_local(args.end, "%Y-%m-%dT%H:%M")
        if end <= start:
            raise SystemExit("结束时间必须晚于开始时间")
        payload["start_time"] = {"timestamp": str(int(start.timestamp())), "timezone": TZ_NAME}
        payload["end_time"] = {"timestamp": str(int(end.timestamp())), "timezone": TZ_NAME}

    if args.location:
        payload["location"] = {"name": args.location}

    if args.desc_file:
        try:
            body = open(args.desc_file, encoding="utf-8").read()
        except OSError as exc:
            raise SystemExit(f"读取描述文件失败：{exc}")
        if body.strip():
            payload["description_rich"] = body

    if args.reminder is not None:
        payload["reminders"] = [{"minutes": args.reminder}]

    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="生成飞书日历事件 payload（UTC+8）")
    ap.add_argument("--title", required=True, help="纯事件名，不含时间/地点/人物")
    ap.add_argument("--start", help="开始时间，格式 YYYY-MM-DDTHH:MM")
    ap.add_argument("--end", help="结束时间，格式 YYYY-MM-DDTHH:MM")
    ap.add_argument("--allday", action="store_true", help="全天/多日事件（用 --start-date/--end-date）")
    ap.add_argument("--start-date", help="全天事件起始日 YYYY-MM-DD")
    ap.add_argument("--end-date", help="全天事件结束日 YYYY-MM-DD（含当日）")
    ap.add_argument("--desc-file", help="description_rich 的 Markdown 正文文件")
    ap.add_argument("--location", help="地点")
    ap.add_argument("--reminder", type=int, help="开始前提醒分钟数（负数表示之后）")
    ap.add_argument("--out", help="输出文件路径；省略则打印到 stdout")
    args = ap.parse_args()

    if args.allday:
        if not (args.start_date and args.end_date):
            raise SystemExit("--allday 需要同时提供 --start-date 与 --end-date")
    elif not (args.start and args.end):
        raise SystemExit("普通事件需要 --start 与 --end（或使用 --allday）")

    payload = build(args)
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"已写入 {args.out}")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
