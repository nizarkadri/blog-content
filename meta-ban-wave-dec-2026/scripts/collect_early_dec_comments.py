#!/usr/bin/env python3
"""
Fast incremental collector for:
1) r/ThreadsApp Dec 2026 ban searches (3 calls)
2) Comments on top ~150 newly discovered Dec 1-19 Meta ban threads (150 calls, skipping already-fetched posts)
"""
import concurrent.futures
import datetime
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BASE_DIR = ROOT_DIR / "data" / "raw" if (ROOT_DIR / "data" / "raw").exists() else ROOT_DIR
CMTS_JSONL = BASE_DIR / "redditapis_comments_early_dec.jsonl"
DEC_START_UTC = datetime.datetime(2026, 12, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
DEC_20_UTC = datetime.datetime(2026, 12, 20, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
DEC_END_UTC = datetime.datetime(2027, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

API_KEY = os.environ.get("REDDITAPIS_API_KEY") or (ROOT_DIR / ".env").read_text().strip().split("=", 1)[1]

_rate_lock = threading.Lock()
_file_lock = threading.Lock()
_next_allowed = 0.0
MIN_INTERVAL = 0.16  # ~6 req/s steady, avoids 429
_calls = 0


def api_get(path, params=None, retries=3):
    global _next_allowed, _calls
    url = "https://api.redditapis.com" + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        with _rate_lock:
            now = time.monotonic()
            wait = max(0.0, _next_allowed - now)
            _next_allowed = max(now, _next_allowed) + MIN_INTERVAL
        if wait > 0:
            time.sleep(wait)
        req = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {API_KEY}", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                data = json.loads(r.read().decode("utf-8", errors="replace"))
                with _rate_lock:
                    _calls += 1
                return data
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                ra = float(e.headers.get("Retry-After", "2") or 2)
                time.sleep(min(ra + 0.5, 8.0))
                continue
            if e.code in (500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(1.0 * (attempt + 1))
                continue
            return {"_error": f"HTTP {e.code}"}
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(1.0 * (attempt + 1))
                continue
            return {"_error": str(e)}
    return {"_error": "max_retries"}


def parse_ts(p):
    if p.get("created_utc") is not None:
        return float(p["created_utc"])
    c = p.get("created") or p.get("createdAt")
    if c:
        try:
            return datetime.datetime.fromisoformat(str(c).replace("Z", "+00:00")).timestamp()
        except Exception:
            return 0.0
    return 0.0


def flatten_comments(comments, post_id, subreddit):
    flat = []
    stack = list(comments or [])
    while stack:
        c = stack.pop()
        if not isinstance(c, dict):
            continue
        body = c.get("body") or c.get("text") or ""
        author = c.get("author") or "[deleted]"
        ts = parse_ts(c)
        if body and author != "AutoModerator":
            flat.append({
                "id": c.get("id"),
                "post_id": post_id,
                "parent_id": c.get("parent_id"),
                "is_submitter": bool(c.get("is_submitter")),
                "subreddit": subreddit,
                "author": author,
                "body": body,
                "score": c.get("upvotes") if c.get("upvotes") is not None else c.get("score"),
                "created": c.get("created") or "",
                "created_utc": ts,
            })
        replies = c.get("replies") or c.get("children") or []
        if isinstance(replies, list):
            stack.extend(replies)
    return flat


def main():
    t0 = time.time()
    # 1. Quick r/ThreadsApp ban check (3 calls)
    threads_posts = []
    for q in ("disabled", "suspended", "banned"):
        res = api_get("/api/reddit/search", {"subreddit": "ThreadsApp", "q": q, "sort": "new", "t": "month", "limit": 100, "include_bodies": "true"})
        for p in res.get("posts") or []:
            ts = parse_ts(p)
            if DEC_START_UTC <= ts < DEC_END_UTC:
                iso = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).isoformat().replace("+00:00", "Z")
                threads_posts.append({
                    "id": p.get("id"), "subreddit": p.get("subreddit") or "ThreadsApp",
                    "title": p.get("title") or "", "selfText": p.get("text") or "",
                    "author": p.get("author") or "[deleted]", "createdAt": iso, "created_utc": ts,
                    "score": p.get("upvotes"), "numComments": p.get("comments") or 0,
                    "linkFlairText": p.get("link_flair_text") or "", "permalink": p.get("permalink") or "",
                    "url": p.get("url") or "", "source_tag": f"threads_{q}", "provider": "redditapis",
                })
    # Append r/ThreadsApp posts into redditapis_posts_early_dec.json (non-destructive merge)
    ed_path = BASE_DIR / "redditapis_posts_early_dec.json"
    ed_posts = json.load(open(ed_path)) if ed_path.exists() else []
    by_id = {p["id"]: p for p in ed_posts if p.get("id")}
    for p in threads_posts:
        if p["id"] and p["id"] not in by_id:
            by_id[p["id"]] = p
    with open(ed_path, "w") as f:
        json.dump(list(by_id.values()), f)
    print(f"r/ThreadsApp Dec posts added: {len(threads_posts)}")

    # 2. Fetch comments on top 150 newly discovered Dec 1-19 ban threads (skipping already fetched)
    existing_cmts = json.load(open(BASE_DIR / "redditapis_comments.json"))
    already = {c.get("post_id") for c in existing_cmts if c.get("post_id")}
    # Also skip if already in CMTS_JSONL (idempotent re-runs!)
    if CMTS_JSONL.exists():
        with open(CMTS_JSONL, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    already.add(json.loads(line).get("post_id"))

    all_raw = []
    for fn in ("raw_run1.json", "raw_run2.json", "redditapis_posts.json", "redditapis_posts_early_dec.json"):
        p = BASE_DIR / fn
        if p.exists():
            all_raw.extend(json.load(open(p)))

    ban_re = re.compile(r"\b(ban|banned|suspend|suspended|disabl|disabled|cse|integrity|appeal|lawsuit|small claims|locked|meta verified|unban|reinstat)\b", re.I)
    dedicated = {"InstagramDisabledBans", "FixMyInstagram", "facebookdisabledme", "MetaLawsuits", "FilipinosBannedByMeta", "CanadiansBannedbyMeta", "BannedByMetaAI"}

    early_cands = {}
    for p in all_raw:
        pid = p.get("id")
        if not pid or pid in already:
            continue
        ts = parse_ts(p)
        if not (DEC_START_UTC <= ts < DEC_20_UTC):
            continue
        nc = int(p.get("numComments") or p.get("comments") or 0)
        if nc < 4:
            continue
        sub = p.get("subreddit") or ""
        txt = (p.get("title") or "") + " " + (p.get("selfText") or p.get("text") or "")
        if sub in dedicated or ban_re.search(txt):
            if pid not in early_cands or nc > early_cands[pid]["numComments"]:
                early_cands[pid] = {"id": pid, "subreddit": sub, "numComments": nc}

    by_sub = {}
    for p in early_cands.values():
        by_sub.setdefault(p["subreddit"], []).append(p)
    for lst in by_sub.values():
        lst.sort(key=lambda x: -x["numComments"])

    quotas = {
        "InstagramDisabledBans": 45,
        "FixMyInstagram": 35,
        "Instagram": 25,
        "facebook": 25,
        "InstagramSupport": 15,
        "facebookdisabledme": 5,
        "MetaLawsuits": 5,
    }
    selected, seen = [], set()
    for sub, q in quotas.items():
        for p in by_sub.get(sub, [])[:q]:
            if p["id"] not in seen:
                selected.append(p)
                seen.add(p["id"])
    rem = sorted([p for p in early_cands.values() if p["id"] not in seen], key=lambda x: -x["numComments"])
    for p in rem:
        if len(selected) >= 150:
            break
        selected.append(p)
        seen.add(p["id"])

    print(f"Fetching comments for {len(selected)} newly selected Dec 1-19 threads (already had {len(already)} threads)...")

    def fetch_one(p):
        res = api_get(f"/api/reddit/comments/{p['id']}", {"limit": 200, "sort": "top", "format": "normalized"})
        if "_error" in res:
            return 0
        flat = flatten_comments(res.get("comments") or [], p["id"], p["subreddit"])
        if flat:
            with _file_lock:
                with open(CMTS_JSONL, "a", encoding="utf-8") as f:
                    for item in flat:
                        f.write(json.dumps(item, ensure_ascii=False) + "\n")
        return len(flat)

    fetched_n = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        for fut in concurrent.futures.as_completed([ex.submit(fetch_one, p) for p in selected]):
            try:
                fetched_n += fut.result()
            except Exception as e:
                print(f"  [ERR] {e}")

    cmts_all = []
    if CMTS_JSONL.exists():
        with open(CMTS_JSONL, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    cmts_all.append(json.loads(line))
    with open(BASE_DIR / "redditapis_comments_early_dec.json", "w") as f:
        json.dump(cmts_all, f)

    acct = api_get("/api/account/me", {})
    print(f"DONE in {time.time()-t0:.1f}s | API calls: {_calls} | Dec 1-19 comments saved: {len(cmts_all):,} | Remaining free_reads={acct.get('reads_remaining')}, credits=${acct.get('credits_remaining')}")


if __name__ == "__main__":
    main()
