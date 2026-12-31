#!/usr/bin/env python3
"""
Fast, crash-proof, incremental Early-December (Dec 1-19, 2026) backfill via api.redditapis.com.
- Uses max_pages=1 (limit=100) on searches for ~3x speed & call efficiency (page 1 yields ~100/104 posts).
- Appends every response immediately to JSONL so zero data is ever lost on timeout/interruption.
- Uses strictly geography-neutral queries so country/location shares remain unbiased.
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
POSTS_JSONL = BASE_DIR / "redditapis_posts_early_dec.jsonl"
CMTS_JSONL = BASE_DIR / "redditapis_comments_early_dec.jsonl"
DEC_START_UTC = datetime.datetime(2026, 12, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
DEC_20_UTC = datetime.datetime(2026, 12, 20, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
DEC_END_UTC = datetime.datetime(2027, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

API_KEY = os.environ.get("REDDITAPIS_API_KEY") or (ROOT_DIR / ".env").read_text().strip().split("=", 1)[1]

_rate_lock = threading.Lock()
_file_lock = threading.Lock()
_next_allowed = 0.0
MIN_INTERVAL = 0.13  # ~7.5 req/s (under 10 req/s steady limit)
_call_counter = 0
MAX_CALLS_BUDGET = 330


def api_get(path, params=None, retries=3):
    global _next_allowed, _call_counter
    with _rate_lock:
        if _call_counter >= MAX_CALLS_BUDGET:
            return {"_error": "budget_reached"}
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


def parse_created_utc(post):
    ts = post.get("created_utc")
    if ts is not None:
        return float(ts)
    c = post.get("created") or post.get("createdAt")
    if c:
        try:
            return datetime.datetime.fromisoformat(str(c).replace("Z", "+00:00")).timestamp()
        except Exception:
            return 0.0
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


def append_jsonl(path, items):
    if not items:
        return
    with _file_lock:
        with open(path, "a", encoding="utf-8") as f:
            for item in items:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")


def fetch_listing(subreddit, sort="controversial", t="month", max_pages=6, stop_before_dec=False, source_tag=None):
    out = []
    after = None
    tag = source_tag or f"backfill_{sort}_{subreddit}"
    for page in range(max_pages):
        params = {"subreddit": subreddit, "sort": sort, "limit": 100}
        if t:
            params["t"] = t
        if after:
            params["after"] = after
        res = api_get("/api/reddit/posts", params)
        if "_error" in res:
            if res["_error"] != "budget_reached":
                print(f"  [WARN] {tag} p{page}: {res['_error']}")
            break
        posts = res.get("posts") or []
        if not posts:
            break
        page_dec = []
        older_hit = False
        for p in posts:
            norm = normalize_post(p, tag)
            if DEC_START_UTC <= norm["created_utc"] < DEC_END_UTC:
                page_dec.append(norm)
            elif stop_before_dec and not p.get("stickied") and norm["created_utc"] < DEC_START_UTC:
                older_hit = True
        append_jsonl(POSTS_JSONL, page_dec)
        out.extend(page_dec)
        after = res.get("after")
        if not after or (stop_before_dec and older_hit):
            break
    early = sum(1 for x in out if x["created_utc"] < DEC_20_UTC)
    print(f"  [{tag}] {len(out)} Dec posts ({early} Dec 1-19)")
    return len(out)


def fetch_search_one(subreddit, query, sort="new", t="month"):
    tag = f"backfill_s_{subreddit}_{sort}_{query[:16]}"
    params = {
        "subreddit": subreddit,
        "q": query,
        "sort": sort,
        "t": t,
        "limit": 100,
        "include_bodies": "true",
    }
    res = api_get("/api/reddit/search", params)
    if "_error" in res:
        return 0
    posts = res.get("posts") or []
    dec_posts = []
    for p in posts:
        norm = normalize_post(p, tag)
        if DEC_START_UTC <= norm["created_utc"] < DEC_END_UTC:
            dec_posts.append(norm)
    append_jsonl(POSTS_JSONL, dec_posts)
    return len(dec_posts)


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
    global MAX_CALLS_BUDGET
    t0 = time.time()
    # Fresh JSONL for this clean run
    if POSTS_JSONL.exists():
        POSTS_JSONL.unlink()
    if CMTS_JSONL.exists():
        CMTS_JSONL.unlink()

    print("=== PHASE 1+2: Listings + Single-Page Geography-Neutral Searches ===")
    listing_jobs = [
        ("InstagramSupport", "new", None, 8, True, "unbiased_new_InstagramSupport_full"),
        ("InstagramDisabledBans", "controversial", "month", 6, False, "backfill_controversial_IDB"),
        ("FixMyInstagram", "controversial", "month", 6, False, "backfill_controversial_FMI"),
        ("Instagram", "controversial", "month", 5, False, "backfill_controversial_IG"),
        ("facebook", "controversial", "month", 6, False, "backfill_controversial_FB"),
        ("InstagramSupport", "top", "month", 5, False, "backfill_top_IGSupport"),
    ]

    search_jobs = []
    # InstagramDisabledBans (Dec 1-19 gap — 1 call each = ~100 posts per term!)
    for q in [
        "appeal", "selfie", "verified", "permanently", "lawsuit", "court", "legal", "180",
        "stuck", "pending", "facebook", "threads", "business", "years", "hacked",
        "impersonation", "guidelines", "violation", "device", "email", "phone",
        "support", "agent", "ticket", "chat", "wave", "glitch", "december", "november",
        "letter", "complaint", "review", "login", "code", "passport", "memories",
        "photos", "lost", "unbanned", "reinstated", "child", "false", "wrongfully",
        "ai", "meta", "banned", "help", "days", "weeks",
        'flair:"Disabled"', 'flair:"Suspended"', 'flair:"Recovered"', 'flair:"Discussion"',
    ]:
        search_jobs.append(("InstagramDisabledBans", q, "new", "month"))
    for q in ["disabled", "suspended", "banned", "CSE", "integrity", "appeal", "account"]:
        search_jobs.append(("InstagramDisabledBans", q, "comments", "month"))
        search_jobs.append(("InstagramDisabledBans", q, "relevance", "month"))

    # FixMyInstagram (Dec 1-10 gap)
    for q in [
        "disabled", "suspended", "banned", "appeal", "permanently", "verified", "selfie",
        "180", "facebook", "stuck", "hacked", "guidelines", "support", "december", "november",
        "court", "legal", "letter", "review", "years", "business", "device", "lawsuit",
        "child", "meta", "help", "days", "weeks", "email",
    ]:
        search_jobs.append(("FixMyInstagram", q, "new", "month"))
    for q in ["disabled", "suspended", "banned", "CSE", "appeal"]:
        search_jobs.append(("FixMyInstagram", q, "comments", "month"))
        search_jobs.append(("FixMyInstagram", q, "relevance", "month"))

    # Instagram (Dec 1-13 gap)
    for q in [
        "banned", "appeal", "permanently", "verified", "CSE", "integrity", "locked",
        "180", "wrongfully", "guidelines", "hacked", "disabled", "suspended",
    ]:
        search_jobs.append(("Instagram", q, "new", "month"))
    for q in ["disabled", "suspended", "banned"]:
        search_jobs.append(("Instagram", q, "comments", "month"))
        search_jobs.append(("Instagram", q, "top", "month"))

    # Facebook + ThreadsApp
    for q in ["CSE", "integrity", "permanently", "appeal", "verified", "180", "lawsuit", "wrongfully"]:
        search_jobs.append(("facebook", q, "new", "month"))
    for q in ["disabled", "suspended", "banned"]:
        search_jobs.append(("ThreadsApp", q, "new", "month"))

    MAX_CALLS_BUDGET = 195  # Listings (~35) + ~155 single-page searches

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(fetch_listing, *job) for job in listing_jobs]
        for sub, q, s, tf in search_jobs:
            futs.append(ex.submit(fetch_search_one, sub, q, s, tf))
        done_searches = 0
        for fut in concurrent.futures.as_completed(futs):
            try:
                fut.result()
                done_searches += 1
            except Exception as e:
                print(f"  [ERR] {e}")

    # Deduplicate JSONL -> clean JSON
    dedup_new = {}
    if POSTS_JSONL.exists():
        with open(POSTS_JSONL, encoding="utf-8") as f:
            for line in f:
                p = json.loads(line)
                pid = p.get("id")
                if pid:
                    if pid not in dedup_new or len(p.get("selfText", "")) > len(dedup_new[pid].get("selfText", "")):
                        dedup_new[pid] = p
    new_posts_list = list(dedup_new.values())
    with open(BASE_DIR / "redditapis_posts_early_dec.json", "w") as f:
        json.dump(new_posts_list, f)

    early_cnt = sum(1 for x in new_posts_list if x["created_utc"] < DEC_20_UTC)
    print(f"\nPhase 1+2 done in {time.time()-t0:.1f}s | calls={_call_counter} | unique Dec posts={len(new_posts_list)} ({early_cnt} from Dec 1-19)")

    # PHASE 3: Fetch comments on top ~140 newly discovered Dec 1-19 ban threads!
    print("\n=== PHASE 3: Comments on Top Newly Discovered Dec 1-19 Threads ===")
    MAX_CALLS_BUDGET = _call_counter + 145

    existing_comments = json.load(open(BASE_DIR / "redditapis_comments.json"))
    already_fetched_post_ids = {c.get("post_id") for c in existing_comments if c.get("post_id")}

    existing_all = []
    for fn in ("raw_run1.json", "raw_run2.json", "redditapis_posts.json"):
        p = BASE_DIR / fn
        if p.exists():
            existing_all.extend(json.load(open(p)))

    early_by_id = {}
    ban_re = re.compile(r"\b(ban|banned|suspend|suspended|disabl|disabled|cse|integrity|appeal|lawsuit|small claims|locked|meta verified|unban|reinstat)\b", re.I)
    dedicated = {"InstagramDisabledBans", "FixMyInstagram", "facebookdisabledme", "MetaLawsuits", "FilipinosBannedByMeta", "CanadiansBannedbyMeta", "BannedByMetaAI"}

    for p in existing_all + new_posts_list:
        pid = p.get("id")
        if not pid or pid in already_fetched_post_ids:
            continue
        ts = parse_created_utc(p)
        if not (DEC_START_UTC <= ts < DEC_20_UTC):
            continue
        nc = int(p.get("numComments") or p.get("comments") or 0)
        if nc < 4:
            continue
        sub = p.get("subreddit") or ""
        txt = (p.get("title") or "") + " " + (p.get("selfText") or p.get("text") or "")
        if sub in dedicated or ban_re.search(txt):
            if pid not in early_by_id or nc > early_by_id[pid]["numComments"]:
                early_by_id[pid] = {"id": pid, "subreddit": sub, "numComments": nc, "created_utc": ts}

    by_sub = {}
    for p in early_by_id.values():
        by_sub.setdefault(p["subreddit"], []).append(p)
    for lst in by_sub.values():
        lst.sort(key=lambda x: -x["numComments"])

    quotas = {
        "InstagramDisabledBans": 45,
        "FixMyInstagram": 35,
        "Instagram": 25,
        "facebook": 20,
        "InstagramSupport": 10,
        "facebookdisabledme": 5,
        "MetaLawsuits": 5,
    }
    selected = []
    seen = set()
    for sub, q in quotas.items():
        for p in by_sub.get(sub, [])[:q]:
            if p["id"] not in seen:
                selected.append(p)
                seen.add(p["id"])
    rem = sorted([p for p in early_by_id.values() if p["id"] not in seen], key=lambda x: -x["numComments"])
    for p in rem:
        if len(selected) >= 140:
            break
        selected.append(p)
        seen.add(p["id"])

    print(f"Fetching comments for {len(selected)} newly selected Dec 1-19 threads...")

    def fetch_c(p):
        res = api_get(f"/api/reddit/comments/{p['id']}", {"limit": 200, "sort": "top", "format": "normalized"})
        if "_error" in res:
            return 0
        flat = flatten_comments(res.get("comments") or [], p["id"], p["subreddit"])
        append_jsonl(CMTS_JSONL, flat)
        return len(flat)

    total_new_cmts = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(fetch_c, p) for p in selected]
        for fut in concurrent.futures.as_completed(futs):
            try:
                total_new_cmts += fut.result()
            except Exception as e:
                print(f"  [ERR] cmt: {e}")

    cmts_list = []
    if CMTS_JSONL.exists():
        with open(CMTS_JSONL, encoding="utf-8") as f:
            for line in f:
                cmts_list.append(json.loads(line))
    with open(BASE_DIR / "redditapis_comments_early_dec.json", "w") as f:
        json.dump(cmts_list, f)

    MAX_CALLS_BUDGET += 5
    acct = api_get("/api/account/me", {})
    print(f"\nDONE in {time.time()-t0:.1f}s | API calls: {_call_counter} | New unique posts: {len(new_posts_list)} | New Dec 1-19 comments: {len(cmts_list)}")
    print(f"Remaining account status: reads_remaining={acct.get('reads_remaining')}, credits=${acct.get('credits_remaining')}")


if __name__ == "__main__":
    main()
