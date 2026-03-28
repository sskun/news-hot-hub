#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""微博热搜数据获取 — Weibo Hot Search Fetcher

获取微博热搜榜数据，输出结构化 JSON。

Usage:
    python weibo.py hot-search [--limit N]
"""

import argparse
import json
import sys
from datetime import datetime


def _now():
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


def _output(data_type, data):
    result = {
        "type": data_type,
        "timestamp": _now(),
        "count": len(data),
        "data": data,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


def fetch_hot_search(limit=50):
    """获取微博热搜榜 — TODO: V2 实现真实抓取"""
    return {"error": "not_implemented", "message": "微博热搜抓取待 V2 实现"}


def main():
    parser = argparse.ArgumentParser(description="微博热搜数据获取")
    sub = parser.add_subparsers(dest="command")

    p_hs = sub.add_parser("hot-search", help="获取微博热搜榜")
    p_hs.add_argument("--limit", type=int, default=50, help="结果数量 (默认 50)")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "hot-search":
        result = fetch_hot_search(limit=args.limit)
        if isinstance(result, dict) and result.get("error"):
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            _output("hot_search", result)


if __name__ == "__main__":
    main()
