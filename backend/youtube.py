"""YouTube Data API v3 抓取：搜索 F1 相关新视频 → 规范化返回。

ECS 无法直连 googleapis.com（GFW），需走代理（YOUTUBE_PROXY 环境变量，
默认 frp 隧道 http://127.0.0.1:7890）。API Key 来自环境变量
YOUTUBE_API_KEY（Google Cloud Console 免费申请，每天 1 万 units 配额，
搜索 100 units/次、详情 1 unit/条）。
"""
import os
from datetime import datetime, timedelta, timezone

import requests

API_URL = "https://www.googleapis.com/youtube/v3"
CN_TZ = timezone(timedelta(hours=8))

# 每轮搜索的关键词；4 词 × 100 units = 400 units/轮，3 小时一轮约 3200/天
SEARCH_QUERIES = ["Formula 1", "F1 race", "F1 Grand Prix", "F1 news"]


def _proxies():
    p = os.environ.get("YOUTUBE_PROXY", "").strip()
    return {"http": p, "https": p} if p else None


def _get(path, params, timeout=25):
    key = os.environ.get("YOUTUBE_API_KEY", "").strip()
    if not key:
        raise RuntimeError("未配置 YOUTUBE_API_KEY")
    params = dict(params)
    params["key"] = key
    resp = requests.get(
        API_URL + path, params=params, proxies=_proxies(), timeout=timeout
    )
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise RuntimeError(str(data["error"].get("message", data["error"]))[:200])
    return data


def search_videos(query, max_results=25):
    """按发布时间倒序搜索视频（order=date），返回基础字段列表。"""
    data = _get(
        "/search",
        {
            "part": "snippet",
            "q": query,
            "type": "video",
            "order": "date",
            "maxResults": max_results,
            "relevanceLanguage": "en",
        },
    )
    out = []
    for it in data.get("items", []):
        sn = it.get("snippet") or {}
        vid = (it.get("id") or {}).get("videoId") or ""
        if not vid:
            continue
        out.append(
            {
                "video_id": vid,
                "channel_id": sn.get("channelId") or "",
                "title": sn.get("title") or "",
                "channel": sn.get("channelTitle") or "",
                "description": sn.get("description") or "",
                "published_at_raw": sn.get("publishedAt") or "",
            }
        )
    return out


def _ms_date(iso):
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.astimezone(CN_TZ).strftime("%Y-%m-%d")
    except Exception:
        return ""


def _ts_of(iso):
    try:
        return datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp()
    except Exception:
        return 0


def fetch_posts(limit=25):
    """多关键词搜索合并去重，返回规范化帖子（不含统计）。"""
    seen, out = set(), []
    for q in SEARCH_QUERIES:
        try:
            items = search_videos(q)
        except Exception:
            continue
        for it in items:
            if it["video_id"] in seen:
                continue
            seen.add(it["video_id"])
            out.append(
                {
                    "source_id": it["video_id"],
                    "title": it["title"],
                    "author": it["channel"],
                    "url": "https://www.youtube.com/watch?v=" + it["video_id"],
                    "published_at": _ms_date(it["published_at_raw"]),
                    "ts": _ts_of(it["published_at_raw"]),
                    "description": (it["description"] or "")[:500],
                }
            )
            if len(out) >= limit:
                return out
    return out
