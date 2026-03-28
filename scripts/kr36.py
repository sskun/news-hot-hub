#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""36氪热点新闻数据获取 — 36Kr Hot News Fetcher

获取36氪热门新闻、创投资讯，输出结构化 JSON。

Usage:
    python kr36.py hot-search [--limit N]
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
    """获取 36氪 热门新闻 — TODO: V2 实现真实抓取"""
    return {"error": "not_implemented", "message": "36氪热门新闻抓取待 V2 实现"}


def main():
    parser = argparse.ArgumentParser(description="36氪热点新闻数据获取")
    sub = parser.add_subparsers(dest="command")

    p_hs = sub.add_parser("hot-search", help="获取 36氪 热门新闻")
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
