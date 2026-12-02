"""虎扑 F1 赛车区抓取（bbs.hupu.com/f1）。

列表页数据在 window.$$data 内嵌 JSON 里（threads.list：tid/title/author/
createdAt），详情页正文在 __NEXT_DATA__ 的 thread.content（HTML）里。
ECS 可直连，无需代理与登录。
"""
import json
import re
import time
from datetime import datetime, timedelta, timezone

import requests

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
BASE = "https://bbs.hupu.com"
# 最新发布页（按发布时间降序），f1 为最新回复、f1-hot 为 24 小时榜
LIST_URL = BASE + "/f1-postdate"
CN_TZ = timezone(timedelta(hours=8))

_HEADERS = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"}

# 贪婪匹配：JSON 内部可能有帖子内容含 "</script>" 字样，非贪婪会提前截断
_DATA_RE = re.compile(r"window\.\$\$data=(\{.*\})\s*</script>", re.S)
_NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S
)
_TAG_RE = re.compile(r"<[^>]+>")


def _get(url, timeout=20):
    resp = requests.get(url, headers=_HEADERS, timeout=timeout)
    resp.raise_for_status()
    return resp.text


def ms_to_date(ms):
    try:
        return datetime.fromtimestamp(int(ms) / 1000, tz=CN_TZ).strftime("%Y-%m-%d")
    except Exception:
        return ""


def fetch_posts(pages=1):
    """抓最新发布列表前 N 页，返回规范化帖子（不含正文）。"""
    out = []
    for page in range(1, pages + 1):
        url = LIST_URL if page == 1 else f"{LIST_URL}-{page}"
        html = _get(url)
        m = _DATA_RE.search(html)
        if not m:
            raise RuntimeError("虎扑列表页结构变化：未找到 $$data")
        try:
            data = json.loads(m.group(1))
            # 顶层结构：topic(内含 tabs/threads) / admins / env
            items = data["topic"]["threads"]["list"]
        except (KeyError, TypeError, json.JSONDecodeError) as e:
            raise RuntimeError(f"虎扑列表页解析失败: {e}")
        for it in items:
            tid = str(it.get("tid") or "")
            if not tid:
                continue
            author = (it.get("author") or {}).get("puname") or ""
            created = it.get("createdAt")
            out.append(
                {
                    "source_id": tid,
                    "title": (it.get("title") or "").strip(),
                    "author": author,
                    "url": BASE + f"/{tid}.html",
                    "published_at": ms_to_date(created) if created else "",
                    "ts": int(created) / 1000 if created else 0,
                    "replies": it.get("replies") or 0,
                    "lights": it.get("lights") or 0,
                }
            )
        if len(items) < 50:
            break
    return out


def get_content(tid):
    """详情页正文纯文本（thread.content 去 HTML；失败返回空串，摘要退化为仅标题）。"""
    try:
        html = _get(BASE + f"/{tid}.html")
        m = _NEXT_DATA_RE.search(html)
        if not m:
            return ""
        detail = json.loads(m.group(1))["props"]["pageProps"]["detail"]
        content = (detail.get("thread") or {}).get("content") or ""
        text = _TAG_RE.sub(" ", content)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:2000]
    except Exception:
        return ""
