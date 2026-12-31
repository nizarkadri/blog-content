#!/usr/bin/env python3
"""
Collect December 2026 Instagram + Facebook (Meta) ban wave posts & comments
from api.redditapis.com to complement Apify Run 1 & Run 2 datasets.
"""
import concurrent.futures
import datetime
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
BASE_DIR = ROOT_DIR / "data" / "raw" if (ROOT_DIR / "data" / "raw").exists() else ROOT_DIR
ENV_PATH = ROOT_DIR / ".env"
DEC_START_UTC = datetime.datetime(2026, 12, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

API_KEY = os.environ.get("REDDITAPIS_API_KEY") or ENV_PATH.read_text().strip().split("=", 1)[1]

# Simple thread-safe token bucket (never holds lock during network I/O)
_rate_lock = threading.Lock()
_next_allowed = 0.0
MIN_INTERVAL = 0.14  # ~7 req/s (safely under 10 req/s steady limit)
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
                    _call_counter += 1
                return data
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < retries - 1:
                ra = float(e.headers.get("Retry-After", "2") or 2)
                time.sleep(min(ra + 0.5, 10.0))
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


def parse_created_utc(post):
    ts = post.get("created_utc")
    if ts is not None:
        return float(ts)
    c = post.get("created") or post.get("createdAt")
    if c:
        try:
            return datetime.datetime.fromisoformat(c.replace("Z", "+00:00")).timestamp()
        except Exception:
            return 0.0
    return 0.0


def normalize_redditapis_post(p, source_tag):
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


def fetch_listing(subreddit, sort="new", t=None, max_pages=10, stop_before_dec=True, source_tag=None):
    out = []
    after = None
    tag = source_tag or f"listing_{sort}_{subreddit}"
    for page in range(max_pages):
        params = {"subreddit": subreddit, "sort": sort, "limit": 100}
        if t:
            params["t"] = t
        if after:
            params["after"] = after
        res = api_get("/api/reddit/posts", params)
        if "_error" in res:
            print(f"  [WARN] {tag} page {page}: {res['_error']}")
            break
        posts = res.get("posts") or []
        if not posts:
            break
        older_hit = False
        for p in posts:
            norm = normalize_redditapis_post(p, tag)
            if norm["created_utc"] >= DEC_START_UTC:
                out.append(norm)
            elif stop_before_dec and not p.get("stickied"):
                older_hit = True
        after = res.get("after")
        if not after or (stop_before_dec and older_hit):
            break
    print(f"  [{tag}] collected {len(out)} Dec-2026 posts")
    return out


def fetch_search(subreddit, query, sort="new", t="month", max_pages=4, source_tag=None):
    out = []
    after = None
    tag = source_tag or f"search_{subreddit}_{query[:20]}"
    for page in range(max_pages):
        params = {
            "subreddit": subreddit,
            "q": query,
            "sort": sort,
            "t": t,
            "limit": 100,
            "include_bodies": "true",
        }
        if after:
            params["after"] = after
        res = api_get("/api/reddit/search", params)
        if "_error" in res:
            print(f"  [WARN] {tag} page {page}: {res['_error']}")
            break
        posts = res.get("posts") or []
        if not posts:
            break
        for p in posts:
            norm = normalize_redditapis_post(p, tag)
            if norm["created_utc"] >= DEC_START_UTC:
                out.append(norm)
        after = res.get("after")
        if not after:
            break
    print(f"  [{tag}] collected {len(out)} Dec-2026 posts")
    return out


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


def main():
    t0 = time.time()
    print("=== PHASE 1: Subreddit Metadata Batch ===")
    all_subs = [
        "Instagram", "InstagramDisabledBans", "FixMyInstagram", "facebookdisabledme",
        "MetaLawsuits", "facebook", "InstagramSupport", "restoremymeta",
        "instagramsuspended", "Recover_FB_IG_Account", "FacebookBannedMe",
        "BannedFromFacebook", "FilipinosBannedByMeta", "CanadiansBannedbyMeta",
        "BannedByMetaAI", "ThreadsApp"
    ]
    batch = api_get("/api/reddit/subreddits/batch", {"names": ",".join(all_subs)})
    with open(BASE_DIR / "subreddit_stats.json", "w") as f:
        json.dump(batch, f, indent=2)
    for s in batch.get("subreddits", []):
        print(f"  r/{s.get('name'):24s} | subs={s.get('subscribers')} | created={str(s.get('created',''))[:10]}")

    print("\n=== PHASE 2: Facebook + Secondary Meta Ban Subreddits & Early-Dec Backfill ===")
    tasks = []
    # Unbiased /new listings for Facebook + smaller IG/Meta ban subreddits
    unbiased_subs = [
        ("facebook", 10),             # ~1000 newest posts in r/facebook to measure ban share + recent FB bans
        ("InstagramSupport", 5),
        ("restoremymeta", 3),
        ("instagramsuspended", 3),
        ("Recover_FB_IG_Account", 2),
        ("FacebookBannedMe", 2),
        ("BannedFromFacebook", 2),
        ("FilipinosBannedByMeta", 2),
        ("CanadiansBannedbyMeta", 2),
        ("BannedByMetaAI", 2),
    ]
    # Targeted searches for full-month Dec 2026 coverage on r/facebook + early-Dec backfill on high-volume IG subs
    search_jobs = [
        ("facebook", "disabled", "new", "month", 4, "search_fb_disabled"),
        ("facebook", "suspended", "new", "month", 4, "search_fb_suspended"),
        ("facebook", "banned", "new", "month", 4, "search_fb_banned"),
        ("facebook", 'CSE OR "account integrity" OR "community standards"', "new", "month", 4, "search_fb_reasons"),
        ("InstagramDisabledBans", "disabled", "new", "month", 4, "search_idb_disabled"),
        ("InstagramDisabledBans", "suspended", "new", "month", 4, "search_idb_suspended"),
        ("InstagramDisabledBans", "CSE", "new", "month", 4, "search_idb_cse"),
        ("InstagramDisabledBans", '"account integrity" OR integrity', "new", "month", 4, "search_idb_integrity"),
        ("InstagramDisabledBans", "recovered OR unbanned OR reinstated", "new", "month", 4, "search_idb_recovered"),
        ("FixMyInstagram", "CSE", "new", "month", 4, "search_fmi_cse"),
        ("FixMyInstagram", "integrity", "new", "month", 4, "search_fmi_integrity"),
        ("FixMyInstagram", "recovered OR unbanned", "new", "month", 4, "search_fmi_recovered"),
    ]
    # Top-of-month listings (span entire Dec 1-31 for high-volume subs whose /new capped out)
    top_jobs = [
        ("InstagramDisabledBans", "top", "month", 8, False, "top_month_InstagramDisabledBans"),
        ("FixMyInstagram", "top", "month", 5, False, "top_month_FixMyInstagram"),
        ("facebook", "top", "month", 3, False, "top_month_facebook"),
    ]

    collected_posts = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        futs = []
        for sub, mp in unbiased_subs:
            futs.append(ex.submit(fetch_listing, sub, "new", None, mp, True, f"unbiased_new_{sub}"))
        for sub, q, s, tf, mp, tag in search_jobs:
            futs.append(ex.submit(fetch_search, sub, q, s, tf, mp, tag))
        for sub, s, tf, mp, st, tag in top_jobs:
            futs.append(ex.submit(fetch_listing, sub, s, tf, mp, st, tag))
        for fut in concurrent.futures.as_completed(futs):
            try:
                collected_posts.extend(fut.result())
            except Exception as e:
                print(f"  [ERR] task failed: {e}")

    with open(BASE_DIR / "redditapis_posts.json", "w") as f:
        json.dump(collected_posts, f)
    print(f"\nPhase 2 complete: {len(collected_posts)} raw post rows fetched ({_call_counter} API calls so far)")

    print("\n=== PHASE 3: Fetch Comments on Top ~200 High-Engagement Dec 2026 Posts ===")
    # Merge Apify Run 1 + Run 2 + RedditAPIs posts to pick the highest-comment Meta-ban posts
    apify_r1 = json.load(open(BASE_DIR / "raw_run1.json"))
    apify_r2 = json.load(open(BASE_DIR / "raw_run2.json"))

    all_by_id = {}
    for p in apify_r1 + apify_r2:
        pid = p.get("id")
        if pid:
            all_by_id[pid] = {
                "id": pid,
                "subreddit": p.get("subreddit") or "",
                "title": p.get("title") or "",
                "selfText": p.get("selfText") or "",
                "numComments": p.get("numComments") or 0,
                "createdAt": p.get("createdAt") or "",
            }
    for p in collected_posts:
        pid = p.get("id")
        if pid and pid not in all_by_id:
            all_by_id[pid] = {
                "id": pid,
                "subreddit": p.get("subreddit") or "",
                "title": p.get("title") or "",
                "selfText": p.get("selfText") or "",
                "numComments": p.get("numComments") or 0,
                "createdAt": p.get("createdAt") or "",
            }

    # Pick balanced top-commented ban-related posts across IG + FB + Meta subs (total ~200 posts)
    import re
    ban_re = re.compile(r"\b(ban|banned|suspend|suspended|disabl|disabled|cse|integrity|appeal|lawsuit|small claims|locked|meta verified|unban|reinstat)\b", re.I)
    dedicated_subs = {"InstagramDisabledBans", "FixMyInstagram", "facebookdisabledme", "MetaLawsuits", "restoremymeta", "instagramsuspended", "FilipinosBannedByMeta", "CanadiansBannedbyMeta", "BannedByMetaAI", "FacebookBannedMe", "BannedFromFacebook", "Recover_FB_IG_Account"}

    candidates = []
    for p in all_by_id.values():
        nc = int(p.get("numComments") or 0)
        if nc < 5:
            continue
        sub = p["subreddit"]
        txt = p["title"] + " " + p["selfText"]
        if sub in dedicated_subs or ban_re.search(txt):
            candidates.append(p)

    # Sort per subreddit so every major community gets rich comment coverage
    by_sub = {}
    for p in candidates:
        by_sub.setdefault(p["subreddit"], []).append(p)
    for lst in by_sub.values():
        lst.sort(key=lambda x: -int(x.get("numComments") or 0))

    quotas = {
        "InstagramDisabledBans": 55,
        "FixMyInstagram": 45,
        "facebook": 45,
        "Instagram": 35,
        "facebookdisabledme": 20,
        "MetaLawsuits": 20,
    }
    selected = []
    seen_ids = set()
    for sub, q in quotas.items():
        for p in by_sub.get(sub, [])[:q]:
            if p["id"] not in seen_ids:
                selected.append(p)
                seen_ids.add(p["id"])
    # Fill remaining up to 230 from smaller subs
    for sub, lst in by_sub.items():
        if sub not in quotas:
            for p in lst[:10]:
                if p["id"] not in seen_ids and len(selected) < 235:
                    selected.append(p)
                    seen_ids.add(p["id"])

    print(f"Selected {len(selected)} top-commented ban posts across {len({p['subreddit'] for p in selected})} subreddits")

    all_comments = []
    def fetch_one_comments(p):
        res = api_get(f"/api/reddit/comments/{p['id']}", {"limit": 200, "sort": "top", "format": "normalized"})
        if "_error" in res:
            return []
        return flatten_comments(res.get("comments") or [], p["id"], p["subreddit"])

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(fetch_one_comments, p) for p in selected]
        for fut in concurrent.futures.as_completed(futs):
            try:
                all_comments.extend(fut.result())
            except Exception as e:
                print(f"  [ERR] comments task failed: {e}")

    with open(BASE_DIR / "redditapis_comments.json", "w") as f:
        json.dump(all_comments, f)

    elapsed = time.time() - t0
    print(f"\nDONE in {elapsed:.1f}s | Total API calls: {_call_counter} | Posts fetched: {len(collected_posts)} | Comments fetched: {len(all_comments)}")


if __name__ == "__main__":
    main()
