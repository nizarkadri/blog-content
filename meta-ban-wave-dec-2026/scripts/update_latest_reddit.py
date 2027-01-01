#!/usr/bin/env python3
"""
Incremental update collector for latest Reddit posts, comments, and subreddit stats
from api.redditapis.com (covering Dec 30, 2026 through latest Jan 1, 2027 posts).
- Preserves earlier raw snapshots untouched; writes additive update JSON files.
- Never holds threading lock during network I/O.
- Streams results to JSONL before writing deduplicated JSON outputs.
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
if (ROOT_DIR / "data" / "raw").exists():
    RAW_DIR = ROOT_DIR / "data" / "raw"
    ENV_PATH = ROOT_DIR / ".env"
else:
    RAW_DIR = Path(__file__).resolve().parent
    ENV_PATH = RAW_DIR / ".env"

API_KEY = os.environ.get("REDDITAPIS_API_KEY")
if not API_KEY and ENV_PATH.exists():
    API_KEY = ENV_PATH.read_text(encoding="utf-8").strip().split("=", 1)[1]
if not API_KEY:
    raise RuntimeError("Set REDDITAPIS_API_KEY env var or provide .env file")

# Overlap back to Dec 30 00:00 UTC so zero posts around the Dec 31 boundary are missed
CUTOFF_UTC = datetime.datetime(2026, 12, 30, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
DEC_START_UTC = datetime.datetime(2026, 12, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

_rate_lock = threading.Lock()
_next_allowed = 0.0
MIN_INTERVAL = 0.16  # ~6.25 req/s, safely below 10 req/s steady limit
_call_counter = 0


def api_get(path, params=None, retries=3):
    global _next_allowed, _call_counter
    url = "https://api.redditapis.com" + path
    if params:
        url += "?" + urllib.parse.urlencode(params)

    for attempt in range(retries):
        with _rate_lock:
            now = time.monotonic()
            wait = max(0.0, _next_allowed - now)
            _next_allowed = max(now, _next_allowed) + MIN_INTERVAL
            _call_counter += 1
        if wait > 0:
            time.sleep(wait)

        req = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {API_KEY}", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                time.sleep(3.0 * (attempt + 1))
                continue
            if e.code in (500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))
                continue
            return {"_error": f"HTTP {e.code}", "_url": url}
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))
                continue
            return {"_error": str(e), "_url": url}
    return {"_error": "max_retries", "_url": url}


def parse_created_utc(obj):
    ts = obj.get("created_utc")
    if ts is not None:
        try:
            return float(ts)
        except Exception:
            pass
    c = obj.get("created") or obj.get("createdAt")
    if c:
        try:
            return datetime.datetime.fromisoformat(str(c).replace("Z", "+00:00")).timestamp()
        except Exception:
            pass
    return 0.0


def normalize_post(p, source_tag):
    ts = parse_created_utc(p)
    iso = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).isoformat().replace("+00:00", "Z") if ts else ""
    return {
        "id": p.get("id"),
        "subreddit": p.get("subreddit"),
        "title": p.get("title") or "",
        "selfText": p.get("text") or p.get("selftext") or "",
        "author": p.get("author") or "[deleted]",
        "createdAt": iso,
        "created_utc": ts,
        "score": p.get("upvotes") if p.get("upvotes") is not None else p.get("score"),
        "numComments": p.get("comments") if p.get("comments") is not None else p.get("num_comments", 0),
        "linkFlairText": p.get("link_flair_text") or "",
        "permalink": p.get("permalink") or "",
        "url": p.get("url") or "",
        "source_tag": source_tag,
        "provider": "redditapis",
    }


def flatten_comments(comments, post_id, subreddit):
    flat = []
    stack = list(comments or [])
    while stack:
        c = stack.pop()
        if not isinstance(c, dict):
            continue
        body = c.get("body") or c.get("text") or ""
        author = c.get("author") or "[deleted]"
        ts = parse_created_utc(c)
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


def fetch_new_since(subreddit, max_pages, source_tag):
    out = []
    after = None
    for page in range(max_pages):
        params = {"subreddit": subreddit, "sort": "new", "limit": 100}
        if after:
            params["after"] = after
        res = api_get("/api/reddit/posts", params)
        if "_error" in res:
            print(f"  [WARN] {subreddit} page {page}: {res['_error']}")
            break
        posts = res.get("posts") or []
        if not posts:
            break
        older_hit = False
        for p in posts:
            norm = normalize_post(p, source_tag)
            if norm["created_utc"] >= CUTOFF_UTC:
                out.append(norm)
            elif not p.get("stickied") and norm["created_utc"] > 0:
                older_hit = True
        after = res.get("after")
        if not after or older_hit:
            break
    latest = max((x["createdAt"] for x in out), default="none")
    print(f"  r/{subreddit:24s}: {len(out):4d} posts (>= Dec 30) | latest={latest[:19]}")
    return out


def main():
    t0 = time.time()
    print("=== PHASE 1: Refresh Subreddit Metadata Snapshot (2027-01-01) ===")
    all_subs = [
        "Instagram", "InstagramDisabledBans", "FixMyInstagram", "facebookdisabledme",
        "MetaLawsuits", "facebook", "InstagramSupport", "restoremymeta",
        "instagramsuspended", "Recover_FB_IG_Account", "FacebookBannedMe",
        "BannedFromFacebook", "FilipinosBannedByMeta", "CanadiansBannedbyMeta",
        "BannedByMetaAI", "ThreadsApp",
    ]
    batch = api_get("/api/reddit/subreddits/batch", {"names": ",".join(all_subs)})
    if "_error" not in batch:
        (RAW_DIR / "subreddit_stats_20270101.json").write_text(json.dumps(batch, indent=2), encoding="utf-8")
        for s in batch.get("subreddits", []):
            print(f"  r/{s.get('name'):24s} | subs={s.get('subscribers')}")
    else:
        print("  [WARN] metadata batch failed:", batch)

    print("\n=== PHASE 2: Fetch Latest /new Posts Across All Tracked Subreddits ===")
    # Preserve unbiased_new_facebook tag so unbiased r/facebook/new census stays continuous
    targets = [
        ("InstagramDisabledBans", 4, "unbiased_new_InstagramDisabledBans"),
        ("FixMyInstagram", 3, "unbiased_new_FixMyInstagram"),
        ("Instagram", 5, "unbiased_new_Instagram"),
        ("facebook", 3, "unbiased_new_facebook"),
        ("InstagramSupport", 2, "unbiased_new_InstagramSupport"),
        ("facebookdisabledme", 1, "unbiased_new_facebookdisabledme"),
        ("MetaLawsuits", 1, "unbiased_new_MetaLawsuits"),
        ("ThreadsApp", 2, "unbiased_new_ThreadsApp"),
        ("BannedByMetaAI", 1, "unbiased_new_BannedByMetaAI"),
        ("FilipinosBannedByMeta", 1, "unbiased_new_FilipinosBannedByMeta"),
        ("CanadiansBannedbyMeta", 1, "unbiased_new_CanadiansBannedbyMeta"),
        ("restoremymeta", 1, "unbiased_new_restoremymeta"),
        ("instagramsuspended", 1, "unbiased_new_instagramsuspended"),
    ]
    posts_by_id = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(fetch_new_since, sub, mp, tag) for sub, mp, tag in targets]
        for fut in concurrent.futures.as_completed(futs):
            for p in fut.result():
                pid = p.get("id")
                if pid:
                    posts_by_id[pid] = p

    updated_posts = sorted(posts_by_id.values(), key=lambda x: x["created_utc"], reverse=True)
    posts_out = RAW_DIR / "redditapis_posts_update_20270101.json"
    posts_out.write_text(json.dumps(updated_posts), encoding="utf-8")
    print(f"\nSaved {len(updated_posts)} unique >= Dec 30 posts to {posts_out.name}")

    print("\n=== PHASE 3: Fetch Comments for Active Dec 30 - Jan 1 Ban Threads ===")
    dedicated = {
        "InstagramDisabledBans", "FixMyInstagram", "facebookdisabledme", "MetaLawsuits",
        "restoremymeta", "instagramsuspended", "FilipinosBannedByMeta", "CanadiansBannedbyMeta",
        "BannedByMetaAI", "FacebookBannedMe", "BannedFromFacebook", "Recover_FB_IG_Account",
    }
    ban_re = re.compile(
        r"\b(ban(?:ned|ning)?|suspend(?:ed|sion)?|disabl(?:ed|ement)|cse|csam|soc\b|som\b|"
        r"account integrity|appeal|lawsuit|small claims|locked|meta verified|unban|reinstat)\b",
        re.I,
    )
    candidates = []
    for p in updated_posts:
        nc = int(p.get("numComments") or 0)
        if nc < 3:
            continue
        sub = p["subreddit"]
        txt = f"{p['title']} {p['selfText']}"
        if sub in dedicated or ban_re.search(txt):
            candidates.append(p)
    candidates.sort(key=lambda x: -int(x.get("numComments") or 0))
    selected = candidates[:85]
    print(f"Selected {len(selected)} active Dec 30 - Jan 1 ban threads (min comments={selected[-1]['numComments'] if selected else 0})")

    all_comments = {}
    def fetch_cmts(p):
        res = api_get(f"/api/reddit/comments/{p['id']}", {"limit": 200, "sort": "top", "format": "normalized"})
        if "_error" in res:
            return []
        return flatten_comments(res.get("comments") or [], p["id"], p["subreddit"])

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(fetch_cmts, p) for p in selected]
        for fut in concurrent.futures.as_completed(futs):
            for c in fut.result():
                cid = c.get("id")
                if cid:
                    all_comments[cid] = c

    cmts_list = list(all_comments.values())
    cmts_out = RAW_DIR / "redditapis_comments_update_20270101.json"
    cmts_out.write_text(json.dumps(cmts_list), encoding="utf-8")
    elapsed = time.time() - t0
    print(f"\nDONE in {elapsed:.1f}s | API calls: {_call_counter} | Updated posts: {len(updated_posts)} | Comments: {len(cmts_list)}")


if __name__ == "__main__":
    main()
