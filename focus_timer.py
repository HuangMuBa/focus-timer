#!/usr/bin/env python3
"""focus-timer: 命令行番茄钟/专注计时，会话记录到 JSONL，可看统计。

零第三方依赖，Python 3.9+。
"""

import argparse
import json
import os
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone

DEFAULT_LOG = os.path.expanduser("~/.focus-timer.jsonl")


def record_session(log_path, label, planned_seconds, actual_seconds,
                   completed, started_at=None):
    """把一次会话追加写入 JSONL 日志，返回记录 dict。"""
    record = {
        "label": label,
        "planned_seconds": planned_seconds,
        "actual_seconds": round(actual_seconds, 3),
        "completed": bool(completed),
        "started_at": (started_at or datetime.now(timezone.utc)).isoformat(),
    }
    parent = os.path.dirname(os.path.abspath(log_path))
    os.makedirs(parent, exist_ok=True)
    with open(log_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def run_session(planned_seconds, label="专注", log_path=DEFAULT_LOG,
                sleep=time.sleep, clock=time.monotonic, tick=None):
    """跑一次计时并记录。sleep/clock 可注入，方便测试时不真等。

    tick(remaining_seconds) 每秒回调一次（可为 None）。
    Ctrl-C 中断时记录 completed=False 并重新抛出 KeyboardInterrupt。
    """
    started_at = datetime.now(timezone.utc)
    start = clock()
    completed = True
    try:
        while True:
            remaining = planned_seconds - (clock() - start)
            if remaining <= 0:
                break
            if tick is not None:
                tick(remaining)
            sleep(min(1.0, remaining))
    except KeyboardInterrupt:
        completed = False
        record_session(log_path, label, planned_seconds,
                       clock() - start, completed, started_at)
        raise
    actual = clock() - start
    return record_session(log_path, label, planned_seconds, actual,
                          completed, started_at)


def load_sessions(log_path):
    if not os.path.exists(log_path):
        return []
    sessions = []
    with open(log_path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                sessions.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return sessions


def summarize(sessions):
    """汇总统计: 总次数、完成次数、总专注分钟、按标签分钟数。"""
    by_label = defaultdict(float)
    total_seconds = 0.0
    completed = 0
    for s in sessions:
        secs = float(s.get("actual_seconds", 0))
        total_seconds += secs
        by_label[s.get("label", "专注")] += secs / 60.0
        if s.get("completed"):
            completed += 1
    return {
        "sessions": len(sessions),
        "completed": completed,
        "total_minutes": round(total_seconds / 60.0, 2),
        "by_label_minutes": {k: round(v, 2) for k, v in
                             sorted(by_label.items(),
                                    key=lambda kv: kv[1], reverse=True)},
    }


def _print_tick(remaining):
    mins, secs = divmod(int(remaining + 0.999), 60)
    print("\r剩余 %02d:%02d " % (mins, secs), end="", flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="focus-timer", description="命令行番茄钟：计时、记录、统计。")
    sub = parser.add_subparsers(dest="command", required=True)

    p_start = sub.add_parser("start", help="开始一次专注计时")
    p_start.add_argument("--minutes", type=float, default=25,
                         help="专注时长（分钟，可为小数，默认 25）")
    p_start.add_argument("--seconds", type=float, default=None,
                         help="专注时长（秒，设置后覆盖 --minutes，方便试跑）")
    p_start.add_argument("--label", default="专注", help="本次会话标签")
    p_start.add_argument("--log", default=DEFAULT_LOG,
                         help="JSONL 日志路径（默认 ~/.focus-timer.jsonl）")

    p_stats = sub.add_parser("stats", help="查看专注统计")
    p_stats.add_argument("--log", default=DEFAULT_LOG,
                         help="JSONL 日志路径（默认 ~/.focus-timer.jsonl）")
    p_stats.add_argument("--json", action="store_true", help="以 JSON 输出")

    args = parser.parse_args(argv)

    if args.command == "start":
        seconds = args.seconds if args.seconds is not None else args.minutes * 60
        if seconds <= 0:
            parser.error("时长必须为正数")
        print("开始「%s」，时长 %.0f 秒。Ctrl-C 可中断。" % (args.label, seconds))
        try:
            record = run_session(seconds, label=args.label,
                                 log_path=args.log, tick=_print_tick)
        except KeyboardInterrupt:
            print("\n已中断，本次记录为未完成。")
            return 130
        print("\n完成！本次专注 %.1f 分钟，已记录到 %s"
              % (record["actual_seconds"] / 60.0, args.log))
        print("\a", end="")  # 终端响铃提醒
        return 0

    if args.command == "stats":
        summary = summarize(load_sessions(args.log))
        if args.json:
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print("会话总数: %d（完成 %d）" % (summary["sessions"],
                                                summary["completed"]))
            print("总专注时长: %.2f 分钟" % summary["total_minutes"])
            for label, mins in summary["by_label_minutes"].items():
                print("  %s: %.2f 分钟" % (label, mins))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
