#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Zhihu Data Fetcher CLI — 知乎热榜数据获取工具

Single-file CLI tool for fetching Zhihu trending data.
Cookie authentication via ZHIHU_COOKIES environment variable.

Usage:
    python zhihu_cli.py hot-search
    python zhihu_cli.py hot-question [--limit N]
    python zhihu_cli.py hot-video [--limit N]
    python zhihu_cli.py topic QUERY [--limit N] [--sort upvoted_count|created]
    python zhihu_cli.py all
"""

import argparse
import contextlib
import json
import os
import re
import sys
import urllib.parse
from datetime import datetime

import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ──────────────────────────── Constants ────────────────────────────

HOT_SEARCH_URL = "https://www.zhihu.com/topsearch"
HOT_QUESTION_URL = "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total?limit={limit}"
HOT_VIDEO_URL = "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/zvideo?limit={limit}"
HOT_TOPIC_SEARCH_URL = (
    "https://www.zhihu.com/api/v4/search_v3"
    "?t=question&q={query}&correction=1&offset=0&limit={limit}&sort_by={sort_by}"
)

HEADERS = {
    "x-api-version": "3.0.76",
    "user-agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "accept": "application/json, text/plain, */*",
    "accept-language": "zh-CN,zh;q=0.9",
    "referer": "https://www.zhihu.com/",
    "origin": "https://www.zhihu.com",
}

RETRIES = Retry(total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504])


# ──────────────────────────── Helpers ──────────────────────────────

def _now():
    return datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z")


def _parse_cookies(cookie_str):
    cookies = {}
    if cookie_str:
        for part in cookie_str.split(";"):
            part = part.strip()
            if "=" in part:
                k, v = part.split("=", 1)
                cookies[k.strip()] = v.strip()
    return cookies


@contextlib.contextmanager
def _session(cookies=None):
    s = requests.Session()
    try:
        s.headers.update(HEADERS)
        if cookies:
            s.cookies.update(cookies)
        s.mount("http://", HTTPAdapter(max_retries=RETRIES))
        s.mount("https://", HTTPAdapter(max_retries=RETRIES))
        yield s
    finally:
        s.close()


def _output(data_type, data):
    result = {
        "type": data_type,
        "timestamp": _now(),
        "count": len(data),
        "data": data,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


def _error(msg):
    print(f"Error: {msg}", file=sys.stderr)
    sys.exit(1)


# ──────────────────────────── Fetchers ─────────────────────────────

def fetch_hot_search(cookies):
    """获取知乎热搜榜（无需 cookie）"""
    items = []
    with _session(cookies) as s:
        resp = s.get(HOT_SEARCH_URL)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, features="html.parser")
        script = soup.find("script", type="text/json", id="js-initialData")
        if script:
            obj = json.loads(script.string)
            raw_items = obj.get("initialState", {}).get("topsearch", {}).get("data", [])
            for item in raw_items:
                q = item.get("realQuery", "")
                items.append({
                    "title": item.get("queryDisplay", ""),
                    "url": f"https://www.zhihu.com/search?q={urllib.parse.quote(q)}",
                    "query": q,
                })
    return items


def fetch_hot_question(cookies, limit=50):
    """获取知乎热门话题（需要 cookie）"""
    items = []
    url = HOT_QUESTION_URL.format(limit=min(limit, 50))
    with _session(cookies) as s:
        resp = s.get(url)
        if resp.status_code == 401:
            print("Error: hot-question requires ZHIHU_COOKIES (401 Unauthorized)", file=sys.stderr)
            return items
        resp.raise_for_status()
        raw_items = resp.json().get("data", [])
        for item in raw_items:
            target = item.get("target", {})
            title = target.get("title_area", {}).get("text", "")
            link = target.get("link", {}).get("url", "")
            heat = target.get("metrics_area", {}).get("text", "")
            excerpt = target.get("excerpt_area", {}).get("text", "")
            items.append({
                "title": title,
                "url": link,
                "heat": heat,
                "excerpt": excerpt,
            })
    return items


def fetch_hot_video(cookies, limit=50):
    """获取知乎热门视频（需要 cookie）"""
    items = []
    url = HOT_VIDEO_URL.format(limit=min(limit, 50))
    with _session(cookies) as s:
        resp = s.get(url)
        if resp.status_code == 401:
            print("Error: hot-video requires ZHIHU_COOKIES (401 Unauthorized)", file=sys.stderr)
            return items
        resp.raise_for_status()
        raw_items = resp.json().get("data", [])
        for item in raw_items:
            target = item.get("target", {})
            title = target.get("title_area", {}).get("text", "")
            link = target.get("link", {}).get("url", "")
            heat = target.get("metrics_area", {}).get("text", "")
            author = target.get("author_area", {}).get("name", "")
            items.append({
                "title": title,
                "url": link,
                "heat": heat,
                "author": author,
            })
    return items


def fetch_topic(cookies, query, limit=20, sort_by="upvoted_count"):
    """按关键词搜索知乎热门问题（需要 cookie）"""
    items = []
    url = HOT_TOPIC_SEARCH_URL.format(
        query=urllib.parse.quote(query),
        limit=min(limit, 50),
        sort_by=sort_by,
    )
    with _session(cookies) as s:
        resp = s.get(url)
        if resp.status_code in (400, 401):
            print(f"Error: topic search requires ZHIHU_COOKIES ({resp.status_code})", file=sys.stderr)
            return items
        resp.raise_for_status()
        raw_items = resp.json().get("data", [])
        for item in raw_items:
            obj = item.get("object", {})
            if obj.get("type") != "question":
                continue
            title = re.sub(r"<[^>]+>", "", obj.get("title", ""))
            raw_url = obj.get("url", "")
            qid = raw_url.rstrip("/").split("/")[-1]
            items.append({
                "title": title,
                "url": f"https://www.zhihu.com/question/{qid}",
                "answer_count": obj.get("answer_count", 0),
                "follower_count": obj.get("follower_count", 0),
            })
    return items


# ──────────────────────────── CLI ──────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Zhihu Data Fetcher — 知乎热榜数据获取工具",
    )
    sub = parser.add_subparsers(dest="command", help="Available commands")

    # hot-search
    sub.add_parser("hot-search", help="获取热搜榜")

    # hot-question
    p_q = sub.add_parser("hot-question", help="获取热门话题")
    p_q.add_argument("--limit", type=int, default=50, help="Max results (default: 50)")

    # hot-video
    p_v = sub.add_parser("hot-video", help="获取热门视频")
    p_v.add_argument("--limit", type=int, default=50, help="Max results (default: 50)")

    # topic
    p_t = sub.add_parser("topic", help="按关键词搜索热门问题")
    p_t.add_argument("query", help="Search keyword, e.g. '人工智能'")
    p_t.add_argument("--limit", type=int, default=20, help="Max results (default: 20)")
    p_t.add_argument(
        "--sort",
        choices=["upvoted_count", "created"],
        default="upvoted_count",
        help="Sort order (default: upvoted_count)",
    )

    # all
    sub.add_parser("all", help="获取全部热榜（热搜+热问+热视频）")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Parse cookies
    cookie_str = os.environ.get("ZHIHU_COOKIES", "")
    cookies = _parse_cookies(cookie_str)
    if not cookies:
        print("Warning: ZHIHU_COOKIES not set, API may return limited data", file=sys.stderr)

    try:
        if args.command == "hot-search":
            data = fetch_hot_search(cookies)
            _output("hot_search", data)

        elif args.command == "hot-question":
            data = fetch_hot_question(cookies, limit=args.limit)
            _output("hot_question", data)

        elif args.command == "hot-video":
            data = fetch_hot_video(cookies, limit=args.limit)
            _output("hot_video", data)

        elif args.command == "topic":
            data = fetch_topic(cookies, args.query, limit=args.limit, sort_by=args.sort)
            _output("topic", data)

        elif args.command == "all":
            searches = fetch_hot_search(cookies)
            questions = fetch_hot_question(cookies)
            videos = fetch_hot_video(cookies)
            result = {
                "type": "all",
                "timestamp": _now(),
                "hot_search": {"count": len(searches), "data": searches},
                "hot_question": {"count": len(questions), "data": questions},
                "hot_video": {"count": len(videos), "data": videos},
            }
            print(json.dumps(result, ensure_ascii=False, indent=2))

    except requests.exceptions.HTTPError as e:
        _error(f"HTTP error: {e}")
    except requests.exceptions.ConnectionError:
        _error("Network connection failed")
    except json.JSONDecodeError:
        _error("Failed to parse API response")
    except Exception as e:
        _error(f"Unexpected error: {e}")


if __name__ == "__main__":
    main()
