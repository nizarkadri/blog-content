#!/usr/bin/env python3
"""
Phase 3:
  1) Consolidate Phase 1 + 2 fulldec JSONL -> JSON
  2) Finish remaining r/FixMyInstagram Dec 1-10 medium-frequency sort=new sweep (~39 words)
     plus last 8 IDB words (story, stories, reels, dm, dms, followers, post, comments)
  3) Fetch comments on top ~65 newly discovered Dec 1-19 ban threads (numComments >= 5)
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
from collections import Counter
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

DEC_START_UTC = datetime.datetime(2026, 12, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
DEC_END_UTC = datetime.datetime(2027, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

POSTS_JSONL = RAW_DIR / "redditapis_posts_update_20270101_fulldec.jsonl"
POSTS_JSON = RAW_DIR / "redditapis_posts_update_20270101_fulldec.json"
CMTS_JSON = RAW_DIR / "redditapis_comments_update_20270101_fulldec.json"

_rate_lock = threading.Lock()
_state_lock = threading.Lock()
_next_allowed = 0.0
_calls = 0


def api_get(path, params=None, retries=3):
    global _next_allowed, _calls
    with _rate_lock:
        now = time.monotonic()
        wait = max(0.0, _next_allowed - now)
        _next_allowed = max(now, _next_allowed) + 0.16
        _calls += 1
    if wait > 0:
        time.sleep(wait)

    for att in range(retries):
        p = dict(params or {})
        if att == retries - 1 and p.get("include_bodies") == "true":
            p.pop("include_bodies", None)
        url = "https://api.redditapis.com" + path
        if p:
            url += "?" + urllib.parse.urlencode(p)
        req = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {API_KEY}", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=28) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and att < retries - 1:
                time.sleep(2.0 * (att + 1))
                continue
            return {"_error": f"HTTP {e.code}"}
        except Exception as e:
            if att < retries - 1:
                time.sleep(2.0 * (att + 1))
                continue
            return {"_error": str(e)}
    return {"_error": "max_retries"}


def parse_ts(obj):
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


def normalize_post(p, tag):
    ts = parse_ts(p)
    iso = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).isoformat().replace("+00:00", "Z") if ts else ""
    return {
        "id": p.get("id"),
        "subreddit": p.get("subreddit") or "",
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
        "source_tag": tag,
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
    # Load existing discovered posts from JSONL
    discovered = {}
    if POSTS_JSONL.exists():
        for line in open(POSTS_JSONL, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            pid = r.get("id")
            if pid and (pid not in discovered or len(r.get("selfText", "")) > len(discovered[pid].get("selfText", ""))):
                discovered[pid] = r

    # Load all prior post IDs
    prior_ids = set()
    for fp in [
        RAW_DIR / "raw_run1.json",
        RAW_DIR / "raw_run2.json",
        RAW_DIR / "redditapis_posts.json",
        RAW_DIR / "redditapis_posts_early_dec.json",
        RAW_DIR / "redditapis_posts_update_20270101.json",
    ]:
        if fp.exists():
            for r in json.load(open(fp, encoding="utf-8")):
                if r.get("id"):
                    prior_ids.add(r["id"])

    all_seen = prior_ids | set(discovered.keys())
    print(f"Starting Phase 3 | Phase 1+2 recovered={len(discovered):,} | Total known={len(all_seen):,}")

    # Sweep remaining FMI Dec 1-10 words + tail IDB words
    fmi_words = [
        "december", "november", "yesterday", "morning", "hours", "minutes", "weeks",
        "years", "photos", "memories", "messages", "friends", "family", "business",
        "phone", "iphone", "android", "email", "gmail", "code", "login", "app",
        "screen", "error", "stuck", "waiting", "chat", "agent", "human", "support",
        "main", "alt", "new", "old", "lost", "gone", "finally", "please", "anyone",
    ]
    tail_idb = ["story", "stories", "reels", "dm", "dms", "followers", "follow", "comments", "link"]

    tasks = [("FixMyInstagram", w, 3, f"fulldec3_fmi_new_{w}") for w in fmi_words] + [
        ("InstagramDisabledBans", w, 4, f"fulldec3_idb_new_{w}") for w in tail_idb
    ]

    new_p3 = Counter()
    jsonl_fh = open(POSTS_JSONL, "a", encoding="utf-8")

    def run_search_task(t):
        sub, q, max_pages, tag = t
        after = None
        zero_streak = 0
        found = 0
        for _ in range(max_pages):
            params = {
                "subreddit": sub, "q": q, "sort": "new", "t": "month",
                "limit": 35, "include_bodies": "true",
            }
            if after:
                params["after"] = after
            res = api_get("/api/reddit/search", params)
            if "_error" in res:
                break
            posts = res.get("posts") or []
            if not posts:
                break
            page_new = 0
            all_pre = True
            min_dt = "9999-99-99"
            to_write = []
            for raw in posts:
                norm = normalize_post(raw, tag)
                ts = norm["created_utc"]
                if ts >= DEC_START_UTC:
                    all_pre = False
                if not (DEC_START_UTC <= ts < DEC_END_UTC):
                    continue
                dt = norm["createdAt"][:10]
                if dt < min_dt:
                    min_dt = dt
                pid = norm["id"]
                if not pid:
                    continue
                with _state_lock:
                    if pid not in all_seen:
                        all_seen.add(pid)
                        discovered[pid] = norm
                        to_write.append(norm)
                        page_new += 1
                        new_p3[sub] += 1
                    elif pid in discovered and len(norm["selfText"]) > len(discovered[pid].get("selfText", "")):
                        discovered[pid] = norm
                        to_write.append(norm)
            if to_write:
                with _state_lock:
                    for rec in to_write:
                        jsonl_fh.write(json.dumps(rec) + "\n")
                    jsonl_fh.flush()
            found += page_new
            after = res.get("after")
            if all_pre or not after:
                break
            cut = "2026-12-10" if sub == "FixMyInstagram" else "2026-12-19"
            if page_new == 0 and min_dt <= cut:
                zero_streak += 1
                if zero_streak >= 2:
                    break
            elif page_new > 0:
                zero_streak = 0
        return (sub, q, found)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(run_search_task, t) for t in tasks]
        done = 0
        for fut in concurrent.futures.as_completed(futs):
            done += 1
            sub, q, nf = fut.result()
            if nf > 0 or done % 15 == 0:
                print(f"  [P3 {done:2d}/{len(tasks)} | calls={_calls}] r/{sub[:14]:14s} q={q:12s} -> +{nf} | P3 NEW: FMI=+{new_p3['FixMyInstagram']} IDB=+{new_p3['InstagramDisabledBans']}")

    jsonl_fh.close()
    final_posts = sorted(discovered.values(), key=lambda x: x["created_utc"], reverse=True)
    POSTS_JSON.write_text(json.dumps(final_posts), encoding="utf-8")
    print(f"\nSaved {len(final_posts):,} total recovered Dec 1-31 posts to {POSTS_JSON.name}")

    # Phase 3B: Fetch comments for top newly discovered ban threads not already in comment files
    already_cmt_posts = set()
    for cf in (
        RAW_DIR / "redditapis_comments.json",
        RAW_DIR / "redditapis_comments_early_dec.json",
        RAW_DIR / "redditapis_comments_update_20270101.json",
    ):
        if cf.exists():
            for c in json.load(open(cf, encoding="utf-8")):
                if c.get("post_id"):
                    already_cmt_posts.add(c["post_id"])

    ban_re = re.compile(r"\b(ban(?:ned|ning)?|suspend(?:ed|sion)?|disabl(?:ed|ement)|cse|csam|soc\b|som\b|integrity|appeal|locked|selfie|meta verified|unban|reinstat)\b", re.I)
    cands = []
    for p in final_posts:
        if p["id"] in already_cmt_posts:
            continue
        nc = int(p.get("numComments") or 0)
        if nc < 5:
            continue
        if p["subreddit"] in ("InstagramDisabledBans", "FixMyInstagram") or ban_re.search(f"{p['title']} {p['selfText']}"):
            cands.append(p)
    cands.sort(key=lambda x: -int(x.get("numComments") or 0))
    selected = cands[:65]
    print(f"\n=== Fetching comments on top {len(selected)} newly discovered Dec threads ===")

    cmts_by_id = {}
    def fetch_cmts(p):
        res = api_get(f"/api/reddit/comments/{p['id']}", {"limit": 200, "sort": "top", "format": "normalized"})
        if "_error" in res:
            return []
        return flatten_comments(res.get("comments") or [], p["id"], p["subreddit"])

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        for fut in concurrent.futures.as_completed([ex.submit(fetch_cmts, p) for p in selected]):
            for c in fut.result():
                if c.get("id"):
                    cmts_by_id[c["id"]] = c

    cmts_list = list(cmts_by_id.values())
    CMTS_JSON.write_text(json.dumps(cmts_list), encoding="utf-8")

    # Check final account balance
    acct = api_get("/api/account/me")
    print(f"\n=== PHASE 3 DONE in {time.time()-t0:.1f}s ===")
    print(f"  Phase 3 API calls: {_calls} | Comments fetched: {len(cmts_list):,}")
    print(f"  Remaining RedditAPIs balance: reads={acct.get('reads_remaining')}, credits=${acct.get('credits_remaining')}")


if __name__ == "__main__":
    main()
