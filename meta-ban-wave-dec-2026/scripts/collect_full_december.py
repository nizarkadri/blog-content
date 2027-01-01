#!/usr/bin/env python3
"""
Full-December (Dec 1-31, 2026) deep recovery collector via api.redditapis.com.
Targets the only three subreddits clipped by Reddit's ~1,000-post /new cap:
  1. r/InstagramDisabledBans (Dec 1-19 gap)
  2. r/FixMyInstagram        (Dec 1-10 gap)
  3. r/Instagram             (Dec 1-31 general-sub search cap)

Strategy (strictly geography-neutral & ban-reason-neutral):
  - Full pagination across every subreddit flair (sort=new, relevance, comments)
  - Universal structural queries (self:yes, self:no) + common English function/time words
    across sort=relevance, top, comments, new
  - Uses limit=35&include_bodies=true (fast ~8-10s/page with full bodies) with fallback
  - Immediate crash-proof JSONL streaming + live saturation & per-day telemetry
"""
import concurrent.futures
import datetime
import json
import os
import sys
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

MAX_CALLS = 540  # Safely inside remaining ~880 free reads
MIN_INTERVAL = 0.22  # ~4.5 req/s to avoid 503/429 bursts

_rate_lock = threading.Lock()
_state_lock = threading.Lock()
_next_allowed = 0.0
_calls = 0
_errors = 0


def load_existing_ids():
    ids = set()
    id_has_body = set()
    files = [
        RAW_DIR / "raw_run1.json",
        RAW_DIR / "raw_run2.json",
        RAW_DIR / "redditapis_posts.json",
        RAW_DIR / "redditapis_posts_early_dec.json",
    ] + sorted(RAW_DIR.glob("redditapis_posts_update_*.json"))
    for fp in files:
        if not fp.exists() or fp.name == OUT_JSON.name:
            continue
        try:
            for r in json.load(open(fp, encoding="utf-8")):
                pid = r.get("id")
                if pid:
                    ids.add(pid)
                    if (r.get("selfText") or r.get("text") or r.get("selftext") or "").strip():
                        id_has_body.add(pid)
        except Exception:
            pass
    return ids, id_has_body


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
        # On final retry, drop include_bodies if earlier attempts timed out so we still capture metadata
        if att == retries - 1 and p.get("include_bodies") == "true":
            p.pop("include_bodies", None)
        url = "https://api.redditapis.com/api/reddit/search?" + urllib.parse.urlencode(p)
        req = urllib.request.Request(
            url,
            headers={"Authorization": f"Bearer {API_KEY}", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code == 429 and att < retries - 1:
                time.sleep(3.0 * (att + 1))
                continue
            if e.code in (500, 502, 503, 504) and att < retries - 1:
                time.sleep(2.0 * (att + 1))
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
    existing_ids, _ = load_existing_ids()
    print(f"Loaded {len(existing_ids):,} existing unique post IDs across prior snapshots.")

    # Resume safely if JSONL already exists from a prior partial run
    discovered = {}
    if OUT_JSONL.exists():
        for line in open(OUT_JSONL, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                pid = rec.get("id")
                if pid:
                    if pid not in discovered or len(rec.get("selfText", "")) > len(discovered[pid].get("selfText", "")):
                        discovered[pid] = rec
            except Exception:
                pass
        if discovered:
            print(f"Resumed {len(discovered):,} posts from existing {OUT_JSONL.name}")

    all_seen = existing_ids | set(discovered.keys())
    new_dec_counts = Counter()  # subreddit -> count of brand-new Dec 1-31 posts found in this sweep
    new_early_counts = Counter()  # subreddit -> count of brand-new Dec 1-19 (IDB/IG) or Dec 1-10 (FMI)

    # Build prioritized, strictly geography-neutral & ban-reason-neutral task list:
    # (subreddit, query, sort, t, max_pages, tag)
    tasks = []

    # --- PRIORITY 1: ALL FLAIRS ON r/InstagramDisabledBans (highest yield for Dec 1-19!) ---
    idb_flairs = [
        "Advice/Help/Recommendations",
        "Disabled",
        "Discussion",
        "Suspended",
        "Recovered",
        "Small Claims",
        "LegalShield",
    ]
    for fl in idb_flairs:
        tasks.append(("InstagramDisabledBans", f'flair:"{fl}"', "new", "month", 8, f"fulldec_idb_flair_new_{fl[:12]}"))
        tasks.append(("InstagramDisabledBans", f'flair:"{fl}"', "relevance", "month", 6, f"fulldec_idb_flair_rel_{fl[:12]}"))
        tasks.append(("InstagramDisabledBans", f'flair:"{fl}"', "comments", "month", 5, f"fulldec_idb_flair_cmt_{fl[:12]}"))
        # Include Dec 1 explicitly via t=year on sort=new for smaller flairs
        if fl != "Advice/Help/Recommendations":
            tasks.append(("InstagramDisabledBans", f'flair:"{fl}"', "top", "month", 4, f"fulldec_idb_flair_top_{fl[:12]}"))

    # --- PRIORITY 2: ALL FLAIRS ON r/FixMyInstagram (Dec 1-10 gap!) ---
    fmi_flairs = [
        "Need Advice",
        "Currently permanently disabled",
        "currently suspended",
        "Recovered Permanently Disabled",
        "Method",
        "Recovered suspended",
        "General",
        "Giving Advice",
    ]
    for fl in fmi_flairs:
        tasks.append(("FixMyInstagram", f'flair:"{fl}"', "new", "month", 6, f"fulldec_fmi_flair_new_{fl[:12]}"))
        tasks.append(("FixMyInstagram", f'flair:"{fl}"', "relevance", "month", 5, f"fulldec_fmi_flair_rel_{fl[:12]}"))
        tasks.append(("FixMyInstagram", f'flair:"{fl}"', "comments", "month", 4, f"fulldec_fmi_flair_cmt_{fl[:12]}"))

    # --- PRIORITY 3: UNIVERSAL FUNCTION/TIME WORDS ON r/InstagramDisabledBans (zero topic/country bias!) ---
    idb_words = [
        "self:yes", "self:no",
        "my", "the", "and", "for", "was", "just", "got", "not", "with", "this",
        "they", "have", "can", "how", "why", "what", "when", "still", "any", "all",
        "now", "out", "been", "from", "after", "about", "will", "would", "could",
        "there", "here", "even", "only", "some", "time", "day", "days", "week",
        "weeks", "month", "year", "years", "ago", "again", "please", "help",
        "anyone", "someone", "everyone", "thanks", "today", "yesterday", "hours",
        "minutes", "december", "november", "new", "old", "back", "lost", "gone",
        "account", "instagram", "meta", "email", "phone", "app", "photo", "link",
    ]
    for w in idb_words:
        tasks.append(("InstagramDisabledBans", w, "relevance", "month", 4, f"fulldec_idb_rel_{w}"))
    for w in idb_words[:28]:
        tasks.append(("InstagramDisabledBans", w, "comments", "month", 4, f"fulldec_idb_cmt_{w}"))
    for w in idb_words[:22]:
        tasks.append(("InstagramDisabledBans", w, "top", "month", 3, f"fulldec_idb_top_{w}"))

    # --- PRIORITY 4: UNIVERSAL FUNCTION/TIME WORDS ON r/FixMyInstagram (Dec 1-10 gap!) ---
    fmi_words = [
        "self:yes", "self:no",
        "my", "the", "and", "for", "was", "just", "got", "not", "with", "this",
        "they", "have", "can", "how", "why", "what", "still", "any", "days",
        "week", "years", "help", "back", "account", "instagram", "december", "november",
        "please", "anyone", "email", "phone", "today", "yesterday",
    ]
    for w in fmi_words:
        tasks.append(("FixMyInstagram", w, "relevance", "month", 4, f"fulldec_fmi_rel_{w}"))
    for w in fmi_words[:18]:
        tasks.append(("FixMyInstagram", w, "comments", "month", 3, f"fulldec_fmi_cmt_{w}"))

    # --- PRIORITY 5: r/Instagram BAN POSTS ACROSS ALL OF DECEMBER ---
    ig_queries = [
        'flair:"Help"', "banned", "disabled", "suspended", "permanently",
        "appeal", "locked", "unbanned", "reinstated", "selfie", "cse", "integrity",
    ]
    for q in ig_queries:
        tasks.append(("Instagram", q, "relevance", "month", 4, f"fulldec_ig_rel_{q[:12]}"))
        tasks.append(("Instagram", q, "new", "month", 4, f"fulldec_ig_new_{q[:12]}"))

    print(f"Queued {len(tasks)} search tasks | Budget cap={MAX_CALLS} calls | Workers=5")

    jsonl_fh = open(OUT_JSONL, "a", encoding="utf-8")

    def run_task(task):
        sub, q, sort, t_win, max_pages, tag = task
        after = None
        new_found_task = 0
        early_found_task = 0
        zero_streak = 0
        pages_done = 0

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
            page_early = 0
            all_pre_dec = True
            to_write = []

            for raw in posts:
                norm = normalize_post(raw, tag)
                ts = norm["created_utc"]
                if ts >= DEC_START_UTC:
                    all_pre_dec = False
                if not (DEC_START_UTC <= ts < DEC_END_UTC):
                    continue
                pid = norm["id"]
                if not pid:
                    continue
                dt = norm["createdAt"][:10]
                is_early = (dt <= "2026-12-10") if sub == "FixMyInstagram" else (dt <= "2026-12-19")
                with _state_lock:
                    is_brand_new = pid not in all_seen
                    better_body = (
                        pid in discovered
                        and len(norm["selfText"]) > len(discovered[pid].get("selfText", ""))
                    )
                    if is_brand_new:
                        all_seen.add(pid)
                        discovered[pid] = norm
                        to_write.append(norm)
                        page_new += 1
                        new_dec_counts[sub] += 1
                        if is_early:
                            page_early += 1
                            new_early_counts[sub] += 1
                    elif better_body:
                        discovered[pid] = norm
                        to_write.append(norm)

            if to_write:
                with _state_lock:
                    for rec in to_write:
                        jsonl_fh.write(json.dumps(rec) + "\n")
                    jsonl_fh.flush()

            new_found_task += page_new
            early_found_task += page_early
            after = res.get("after")

            if sort == "new" and all_pre_dec:
                break
            if page_new == 0:
                zero_streak += 1
                if zero_streak >= 2:
                    break
            else:
                zero_streak = 0
            if not after:
                break

        return (sub, q, sort, pages_done, new_found_task, early_found_task)

    completed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        futs = [ex.submit(run_task, t) for t in tasks]
        for fut in concurrent.futures.as_completed(futs):
            completed += 1
            sub, q, sort, pgs, nf, ef = fut.result()
            if nf > 0 or completed % 25 == 0:
                print(
                    f"  [{completed:3d}/{len(tasks)} | calls={_calls:3d}/{MAX_CALLS}] "
                    f"r/{sub[:14]:14s} q={q[:20]:20s} ({sort[:3]}) {pgs}p -> +{nf:2d} new (+{ef:2d} early) | "
                    f"TOT NEW: IDB=+{new_dec_counts['InstagramDisabledBans']} FMI=+{new_dec_counts['FixMyInstagram']} IG=+{new_dec_counts['Instagram']}"
                )
            # Periodic clean JSON checkpoint every 40 tasks
            if completed % 40 == 0:
                with _state_lock:
                    snapshot = sorted(discovered.values(), key=lambda x: x["created_utc"], reverse=True)
                OUT_JSON.write_text(json.dumps(snapshot), encoding="utf-8")

    jsonl_fh.close()
    final_list = sorted(discovered.values(), key=lambda x: x["created_utc"], reverse=True)
    OUT_JSON.write_text(json.dumps(final_list), encoding="utf-8")

    elapsed = time.time() - t0
    print(f"\n=== FULL-DECEMBER SWEEP DONE in {elapsed:.1f}s ===")
    print(f"  API calls used: {_calls} | Errors: {_errors}")
    print(f"  Total NEW Dec 1-31 posts recovered: {len(final_list):,}")
    for sub in ("InstagramDisabledBans", "FixMyInstagram", "Instagram"):
        print(f"    r/{sub:24s}: +{new_dec_counts[sub]:4d} new Dec posts (+{new_early_counts[sub]:4d} in capped early window)")

    # Print day-by-day recovery breakdown for discovered posts
    by_day = Counter(r["createdAt"][:10] for r in final_list)
    print("  Recovered by date (Dec 1-19):", {f"12-{d:02d}": by_day[f"2026-12-{d:02d}"] for d in range(1, 20)})


if __name__ == "__main__":
    main()
