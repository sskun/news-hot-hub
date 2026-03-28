#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""V2EX 热门主题数据获取 — V2EX Hot Topics Fetcher

获取 V2EX 热门讨论主题，输出结构化 JSON。

Usage:
    python v2ex.py hot-search [--limit N]
"""

import argparse
import contextlib
import json
import sys
from datetime import datetime

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# ──────────────────────────── Constants ────────────────────────────

API_URL = "https://www.v2ex.com/api/topics/hot.json"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 13_2_3 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.0.3 "
        "Mobile/15E148 Safari/604.1"
    ),
    "Accept": "application/json",
    "Referer": "https://www.v2ex.com/",
}

RETRIES = Retry(
    total=3,
    backoff_factor=1,
    status_forcelist=[k for k in range(400, 600)],
)


# ──────────────────────────── Helpers ────────────────────────────────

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


@contextlib.contextmanager
def _session():
    s = requests.Session()
    try:
        s.headers.update(HEADERS)
        s.mount("http://", HTTPAdapter(max_retries=RETRIES))
        s.mount("https://", HTTPAdapter(max_retries=RETRIES))
        yield s
    finally:
        s.close()


# ──────────────────────────── Fetcher ────────────────────────────────

def fetch_hot_search(limit=50):
    """获取 V2EX 热门主题"""
    items = []
    with _session() as s:
        resp = s.get(API_URL)
        resp.raise_for_status()
        raw = resp.json()
        for item in raw[:limit]:
            items.append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "node": item.get("node", {}).get("name", ""),
                "node_title": item.get("node", {}).get("title", ""),
                "author": item.get("member", {}).get("username", ""),
                "replies": item.get("replies", 0),
            })
    return items


# ──────────────────────────── CLI ───────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="V2EX 热门主题数据获取")
    sub = parser.add_subparsers(dest="command")

    p_hs = sub.add_parser("hot-search", help="获取 V2EX 热门主题")
    p_hs.add_argument("--limit", type=int, default=50, help="结果数量 (默认 50)")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    if args.command == "hot-search":
        try:
            data = fetch_hot_search(limit=args.limit)
            _output("hot_search", data)
        except requests.exceptions.HTTPError as e:
            print(f"Error: HTTP error: {e}", file=sys.stderr)
            sys.exit(1)
        except requests.exceptions.ConnectionError:
            print("Error: Network connection failed", file=sys.stderr)
            sys.exit(1)
        except json.JSONDecodeError:
            print("Error: Failed to parse API response", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
