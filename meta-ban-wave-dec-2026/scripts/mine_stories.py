import csv, json, re
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parent.parent
raw_dir = root / "data" / "raw"
clean_dir = root / "data" / "clean"
rows = list(csv.DictReader(open(clean_dir / "meta_bans_dec2026_clean.csv", encoding="utf-8")))

raw_by_id = {}
raw_files = [raw_dir / fn for fn in ["raw_run1.json", "raw_run2.json", "redditapis_posts.json", "redditapis_posts_early_dec.json"]] + sorted(raw_dir.glob("redditapis_posts_update_*.json"))
for fp in raw_files:
    for r in json.load(open(fp, encoding="utf-8")):
        pid = r.get("id")
        if pid:
            txt = (r.get("selfText") or r.get("text") or r.get("selftext") or "").strip()
            if pid not in raw_by_id or len(txt) > len(raw_by_id[pid].get("body", "")):
                raw_by_id[pid] = {
                    "id": pid,
                    "subreddit": r.get("subreddit"),
                    "title": (r.get("title") or "").strip(),
                    "body": txt,
                    "author": r.get("author"),
                    "score": int(float(r.get("score") or r.get("upvotes") or 0)),
                    "numComments": int(float(r.get("numComments") or r.get("comments") or 0)),
                    "url": r.get("url") or "",
                }

def body_of(r):
    return raw_by_id.get(r["id"], {}).get("body", "")

def snip(s, n=320):
    return re.sub(r"\s+", " ", s).strip()[:n]

print("=== TOP 12 BY SCORE ===")
for r in sorted(rows, key=lambda x: int(float(x["score"] or 0)), reverse=True)[:12]:
    print(f"[{r['date']}] r/{r['subreddit']} (score={r['score']}, cmts={r['numComments']}) | {r['title']}")
    print(f"  -> {snip(body_of(r), 260)}\n")

print("=== TOP 10 CSE / CHILD SAFETY POSTS ===")
cse = [r for r in rows if "CSE / CSAM" in r["reasons"]]
for r in sorted(cse, key=lambda x: int(float(x["numComments"] or 0)) + int(float(x["score"] or 0)), reverse=True)[:10]:
    print(f"[{r['date']}] r/{r['subreddit']} (score={r['score']}, cmts={r['numComments']}) | {r['title']}")
    print(f"  -> {snip(body_of(r), 320)}\n")

print("=== TOP 12 LEGAL / REGULATORY POSTS ===")
leg_re = re.compile(r"\b(small claims|legalshield|gac\b|opc\b|pipeda|dsa\b|appeals centre|attorney general|consumer court|lawsuit|sue meta|demand letter)\b", re.I)
leg = [r for r in rows if r["subreddit"] == "MetaLawsuits" or leg_re.search(r["title"] + " " + body_of(r))]
for r in sorted(leg, key=lambda x: int(float(x["numComments"] or 0)) + int(float(x["score"] or 0)), reverse=True)[:12]:
    print(f"[{r['date']}] r/{r['subreddit']} (score={r['score']}, cmts={r['numComments']}) | {r['title']}")
    print(f"  -> {snip(body_of(r), 300)}\n")

print("=== SAMPLE RE-BANNED AFTER RECOVERY POSTS ===")
reban_re = re.compile(r"\b(re-?banned|banned again|suspended again|disabled again)\b", re.I)
reb = [r for r in rows if reban_re.search(r["title"] + " " + body_of(r))]
for r in sorted(reb, key=lambda x: int(float(x["numComments"] or 0)) + int(float(x["score"] or 0)), reverse=True)[:6]:
    print(f"[{r['date']}] r/{r['subreddit']} (score={r['score']}, cmts={r['numComments']}) | {r['title']}")
    print(f"  -> {snip(body_of(r), 260)}\n")

# Check daily CSE share across early vs late Dec
print("=== WEEKLY CSE SHARE AMONG NAMED REASONS ===")
for label, d1, d2 in [("Dec 1-7", "2026-12-01", "2026-12-07"), ("Dec 8-14", "2026-12-08", "2026-12-14"), ("Dec 15-21", "2026-12-15", "2026-12-21"), ("Dec 22-31", "2026-12-22", "2026-12-31")]:
    sub_r = [r for r in rows if d1 <= r["date"] <= d2]
    named = [r for r in sub_r if r["reasons"].strip()]
    cse_w = [r for r in named if "CSE / CSAM" in r["reasons"]]
    both_w = [r for r in sub_r if "Both" in r["platform"]]
    print(f"  {label}: total={len(sub_r)}, named={len(named)}, cse={len(cse_w)} ({len(cse_w)/max(len(named),1)*100:.1f}% of named), linked_cascade={len(both_w)} ({len(both_w)/max(len(sub_r),1)*100:.1f}%)")
