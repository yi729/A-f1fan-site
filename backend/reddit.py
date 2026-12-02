"""Reddit r/formula1 抓取：OAuth 应用凭据换 token → new.json → 规范化返回。

Reddit 在国内被墙，ECS 经 frp 隧道访问用户本机代理（REDDIT_PROXY），
token 接口与内容接口都要走代理。凭据来自环境变量 REDDIT_CLIENT_ID /
REDDIT_CLIENT_SECRET（用户在 reddit.com/prefs/apps 注册 script 应用获得）。
"""
import os
import time
from datetime import datetime, timedelta, timezone

import requests

UA = "f1fan-site/1.0 (personal project; contact: admin@myrace.top)"
TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
BASE_URL = "https://oauth.reddit.com"
SUBREDDIT = "formula1"
FETCH_LIMIT = 25

CN_TZ = timezone(timedelta(hours=8))

_token_cache = {"value": "", "expires": 0}


def _proxies():
    p = os.environ.get("REDDIT_PROXY", "").strip()
    return {"http": p, "https": p} if p else None


def get_token():
    cid = os.environ.get("REDDIT_CLIENT_ID", "").strip()
    secret = os.environ.get("REDDIT_CLIENT_SECRET", "").strip()
    if not cid or not secret:
        raise RuntimeError("未配置 REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET")
    now = time.time()
    if _token_cache["value"] and now < _token_cache["expires"]:
        return _token_cache["value"]
    resp = requests.post(
        TOKEN_URL,
        data={"grant_type": "client_credentials"},
        auth=(cid, secret),
        headers={"User-Agent": UA},
        proxies=_proxies(),
        timeout=25,
    )
    resp.raise_for_status()
    token = (resp.json() or {}).get("access_token", "")
    if not token:
        raise RuntimeError("access_token 为空: %s" % resp.text[:200])
    _token_cache.update(value=token, expires=now + 3000)
    return token


def fetch_posts(limit=FETCH_LIMIT):
    resp = requests.get(
        "%s/r/%s/new" % (BASE_URL, SUBREDDIT),
        params={"limit": limit, "raw_json": "1"},
        headers={"User-Agent": UA, "Authorization": "bearer " + get_token()},
        proxies=_proxies(),
        timeout=25,
    )
    resp.raise_for_status()
    out = []
    for child in resp.json().get("data", {}).get("children", []):
        d = child.get("data", {})
        if d.get("stickied"):
            continue
        ts = d.get("created_utc") or 0
        out.append({
            "source_id": str(d.get("id") or ""),
            "title": (d.get("title") or "").strip(),
            "selftext": (d.get("selftext") or "").strip(),
            "author": "u/" + str(d.get("author") or "unknown"),
            "url": "https://www.reddit.com" + (d.get("permalink") or ""),
            "published_at": datetime.fromtimestamp(ts, tz=CN_TZ).strftime("%Y-%m-%d") if ts else "",
            "ts": ts,
        })
    return out
