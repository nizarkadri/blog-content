#!/usr/bin/env python3
"""
Phase 2 Full-December (Dec 1-31, 2026) deep recovery via api.redditapis.com.
Key insight from Phase 1 telemetry:
  - Broad stopwords with sort=relevance saturate quickly on high-upvote posts.
  - Medium-frequency everyday words (50-180 posts/month) with sort=new paginate
    ALL THE WAY BACK TO DEC 1, uncovering low-upvote & unflaired Dec 1-19 posts!
  - Strictly geography-neutral and ban-reason-neutral everyday vocabulary.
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
if not API_KEY:
    raise RuntimeError("Set REDDITAPIS_API_KEY env var or provide .env file")

DEC_START_UTC = datetime.datetime(2026, 12, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
DEC_END_UTC = datetime.datetime(2027, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

OUT_JSONL = RAW_DIR / "redditapis_posts_update_20270101_fulldec.jsonl"
OUT_JSON = RAW_DIR / "redditapis_posts_update_20270101_fulldec.json"

MAX_CALLS = 440  # Leaves ~200+ free reads + $0.50 credit intact for comments
MIN_INTERVAL = 0.16  # ~6 req/s steady

_rate_lock = threading.Lock()
_state_lock = threading.Lock()
_next_allowed = 0.0
_calls = 0
_errors = 0


def check_balance():
    req = urllib.request.Request(
        "https://api.redditapis.com/api/account/me",
        headers={"Authorization": f"Bearer {API_KEY}", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        d = json.loads(r.read().decode())
    return d.get("reads_remaining"), d.get("credits_remaining")


def load_all_known():
    ids = set()
    files = [
        RAW_DIR / "raw_run1.json",
        RAW_DIR / "raw_run2.json",
        RAW_DIR / "redditapis_posts.json",
        RAW_DIR / "redditapis_posts_early_dec.json",
    ] + sorted(RAW_DIR.glob("redditapis_posts_update_*.json"))
    for fp in files:
        if not fp.exists():
            continue
        try:
            for r in json.load(open(fp, encoding="utf-8")):
                if r.get("id"):
                    ids.add(r["id"])
        except Exception:
            pass
    return ids


def parse_ts(p):
    ts = p.get("created_utc")
    if ts is not None:
        try:
            return float(ts)
        except Exception:
            pass
    c = p.get("created") or p.get("createdAt")
    if c:
        try:
            return datetime.datetime.fromisoformat(str(c).replace("Z", "+00:00")).timestamp()
        except Exception:
            pass
    return 0.0


def normalize_post(p, source_tag):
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
        "source_tag": source_tag,
        "provider": "redditapis",
    }


def api_search(params, retries=3):
    global _next_allowed, _calls, _errors
    with _rate_lock:
        if _calls >= MAX_CALLS:
            return {"_budget": True}
        now = time.monotonic()
        wait = max(0.0, _next_allowed - now)
        _next_allowed = max(now, _next_allowed) + MIN_INTERVAL
        _calls += 1
    if wait > 0:
        time.sleep(wait)

    for att in range(retries):
        p = dict(params)
        if att == retries - 1 and p.get("include_bodies") == "true":
            p.pop("include_bodies", None)
        url = "https://api.redditapis.com/api/reddit/search?" + urllib.parse.urlencode(p)
        req = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {API_KEY}", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=28) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and att < retries - 1:
                time.sleep(2.5 * (att + 1))
                continue
            with _state_lock:
                _errors += 1
            return {"_error": f"HTTP {e.code}"}
        except Exception as e:
            if att < retries - 1:
                time.sleep(2.0 * (att + 1))
                continue
            with _state_lock:
                _errors += 1
            return {"_error": str(e)}
    return {"_error": "max_retries"}


def main():
    t0 = time.time()
    reads_left, creds_left = check_balance()
    print(f"Account balance before Phase 2: reads_remaining={reads_left}, credits_remaining=${creds_left}")

    # Load existing fulldec JSONL so we append cleanly and preserve Phase 1's 163 posts
    discovered = {}
    if OUT_JSONL.exists():
        for line in open(OUT_JSONL, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                pid = rec.get("id")
                if pid and (pid not in discovered or len(rec.get("selfText", "")) > len(discovered[pid].get("selfText", ""))):
                    discovered[pid] = rec
            except Exception:
                pass
    all_seen = load_all_known() | set(discovered.keys())
    print(f"Known post IDs: {len(all_seen):,} (incl. {len(discovered)} from Phase 1)")

    # Medium-frequency everyday words (strictly geography-neutral & ban-reason-neutral)
    # These match ~30-200 posts/month so sort=new paginates all the way back to Dec 1!
    idb_med_words = [
        "december", "november", "yesterday", "morning", "night", "hours", "minutes",
        "seconds", "weeks", "months", "years", "today", "tomorrow", "ago",
        "photos", "pictures", "memories", "messages", "friends", "family", "business",
        "work", "school", "college", "clients", "page", "profile", "main", "personal",
        "private", "second", "alt", "new", "old", "create", "created", "deleted",
        "iphone", "android", "phone", "laptop", "browser", "safari", "chrome", "wifi",
        "email", "gmail", "number", "code", "sms", "password", "login", "app",
        "screen", "blank", "loading", "error", "glitch", "bug", "update", "backup",
        "download", "data", "chat", "ticket", "agent", "human", "person", "support",
        "stuck", "loop", "waiting", "wait", "finally", "hope", "tired", "sad",
        "weird", "crazy", "story", "stories", "reel", "reels", "dm", "dms",
        "followers", "follow", "post", "posts", "comment", "comments", "link",
    ]
    fmi_med_words = [
        "december", "november", "yesterday", "morning", "hours", "minutes", "weeks",
        "years", "photos", "memories", "messages", "friends", "family", "business",
        "phone", "iphone", "android", "email", "gmail", "code", "login", "app",
        "screen", "error", "stuck", "waiting", "chat", "agent", "human", "support",
        "main", "alt", "new", "old", "lost", "gone", "finally", "please", "anyone",
    ]
    ig_ban_queries = [
        "banned", "disabled", "suspended", "permanently", "appeal", "locked",
        "unbanned", "reinstated", "selfie", "cse", "integrity", "meta",
    ]

    # Interleave tasks across IDB, FMI, and IG so all 3 capped subs benefit even if budget hits
    tasks = []
    # 1. r/Instagram ban queries (sort=new + sort=relevance)
    for q in ig_ban_queries:
        tasks.append(("Instagram", q, "new", "month", 4, f"fulldec2_ig_new_{q}"))
        tasks.append(("Instagram", q, "relevance", "month", 3, f"fulldec2_ig_rel_{q}"))
    # 2. r/InstagramDisabledBans medium-frequency sort=new (4 pages = ~140 posts back to Dec 1!)
    for w in idb_med_words:
        tasks.append(("InstagramDisabledBans", w, "new", "month", 4, f"fulldec2_idb_new_{w}"))
    # 3. r/FixMyInstagram medium-frequency sort=new (3 pages = ~105 posts back to Dec 1!)
    for w in fmi_med_words:
        tasks.append(("FixMyInstagram", w, "new", "month", 3, f"fulldec2_fmi_new_{w}"))

    print(f"Queued {len(tasks)} Phase-2 tasks | Budget cap={MAX_CALLS} calls | Workers=8")

    new_counts = Counter()
    jsonl_fh = open(OUT_JSONL, "a", encoding="utf-8")

    def run_task(task):
        sub, q, sort, t_win, max_pages, tag = task
        after = None
        new_t = 0
        pages_done = 0
        zero_dec_early_streak = 0

        for pg in range(max_pages):
            with _rate_lock:
                if _calls >= MAX_CALLS:
                    break
            params = {
                "subreddit": sub,
                "q": q,
                "sort": sort,
                "t": t_win,
                "limit": 35,
                "include_bodies": "true",
            }
            if after:
                params["after"] = after
            res = api_search(params)
            if "_budget" in res or "_error" in res:
                break
            pages_done += 1
            posts = res.get("posts") or []
            if not posts:
                break

            page_new = 0
            all_pre_dec = True
            min_date = "9999-99-99"
            to_write = []

            for raw in posts:
                norm = normalize_post(raw, tag)
                ts = norm["created_utc"]
                if ts >= DEC_START_UTC:
                    all_pre_dec = False
                if not (DEC_START_UTC <= ts < DEC_END_UTC):
                    continue
                dt = norm["createdAt"][:10]
                if dt < min_date:
                    min_date = dt
                pid = norm["id"]
                if not pid:
                    continue
                with _state_lock:
                    if pid not in all_seen:
                        all_seen.add(pid)
                        discovered[pid] = norm
                        to_write.append(norm)
                        page_new += 1
                        new_counts[sub] += 1
                    elif pid in discovered and len(norm["selfText"]) > len(discovered[pid].get("selfText", "")):
                        discovered[pid] = norm
                        to_write.append(norm)

            if to_write:
                with _state_lock:
                    for rec in to_write:
                        jsonl_fh.write(json.dumps(rec) + "\n")
                    jsonl_fh.flush()

            new_t += page_new
            after = res.get("after")

            if sort == "new" and all_pre_dec:
                break
            # Notice: on sort=new, page 1 might be Dec 20-31 (all known -> 0 new), while page 2-3 hit Dec 1-19!
            # So only early-stop if we ALREADY passed into Dec 1-19 (or sort != new) and got 0 new!
            target_cut = "2026-12-10" if sub == "FixMyInstagram" else "2026-12-19"
            if page_new == 0 and (sort != "new" or min_date <= target_cut):
                zero_dec_early_streak += 1
                if zero_dec_early_streak >= 2:
                    break
            elif page_new > 0:
                zero_dec_early_streak = 0
            if not after:
                break

        return (sub, q, sort, pages_done, new_t)

    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(run_task, t) for t in tasks]
        for fut in concurrent.futures.as_completed(futs):
            done += 1
            sub, q, sort, pgs, nt = fut.result()
            if nt > 0 or done % 20 == 0:
                print(
                    f"  [{done:3d}/{len(tasks)} | calls={_calls:3d}/{MAX_CALLS}] "
                    f"r/{sub[:14]:14s} q={q[:16]:16s} ({sort[:3]}) {pgs}p -> +{nt:2d} new | "
                    f"P2 NEW: IDB=+{new_counts['InstagramDisabledBans']} FMI=+{new_counts['FixMyInstagram']} IG=+{new_counts['Instagram']}"
                )
            if done % 30 == 0:
                with _state_lock:
                    snap = sorted(discovered.values(), key=lambda x: x["created_utc"], reverse=True)
                OUT_JSON.write_text(json.dumps(snap), encoding="utf-8")

    jsonl_fh.close()
    final_list = sorted(discovered.values(), key=lambda x: x["created_utc"], reverse=True)
    OUT_JSON.write_text(json.dumps(final_list), encoding="utf-8")
    reads_after, creds_after = check_balance()
    print(f"\n=== PHASE 2 COMPLETE in {time.time()-t0:.1f}s ===")
    print(f"  Calls used: {_calls} | Errors: {_errors} | Balance left: reads={reads_after}, credits=${creds_after}")
    print(f"  Phase 2 NEW posts: IDB=+{new_counts['InstagramDisabledBans']}, FMI=+{new_counts['FixMyInstagram']}, IG=+{new_counts['Instagram']}")
    print(f"  Combined fulldec file total: {len(final_list):,} unique recovered Dec 1-31 posts")


if __name__ == "__main__":
    main()
