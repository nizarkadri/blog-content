# Meta (Instagram & Facebook) Automated Ban Wave — December 2026 Dataset & Findings

Research dossier, audited Reddit datasets, collection/analysis scripts, and standalone interactive visuals investigating the **December 1–31, 2026 Meta (Instagram + Facebook) automated ban wave** (plus a live **January 1, 2027** continuation snapshot through `12:33 UTC`), staged on the `draft` branch of `nizarkadri/blog-content`.

## Headline Numbers (Full-December Deep Recovery, Dec 1–31, 2026)

- **4,442** verified Meta policy/AI ban posts across **10 active subreddits** (`6,041` deduplicated raw Dec 2026 posts; `82` pure non-ban account hacks excluded) + **17,570** Dec ban-thread comments (`2,322` posts in Dec 1–19; `2,120` in Dec 20–31 — capturing an estimated **~90–95%** of all December Reddit ban posts directly).
- **3,469** verified unique self-reported banned Redditors (`2,778` unique ban-post authors + `691` additional unique commenters reporting their own ban; cross-sub dedup ratio = `0.754`).
- **Sustained Dec 29–31 Surge (Complete Unbiased `/new` Censuses):**
  - `r/InstagramDisabledBans`: `74.1 → 109.2 posts/day` (**+47%**, New Year's Eve peak `124` `/new` / `125` total; `2,016` Dec posts total)
  - `r/FixMyInstagram`: `44.0 → 56.5 posts/day` (**+28%**, Dec 29 peak `61`, Dec 31 `52`; `1,228` Dec posts total)
  - `r/facebook` policy bans: `9.3 → 15.3 posts/day` (**+64%**, Dec 29 peak `18`, Dec 31 `13`; **29.7%** of all `1,001` unbiased `r/facebook/new` Dec posts were Meta policy/AI bans)
  - Combined daily plateau: **Dec 29 (`232`) → Dec 30 (`216`) → Dec 31 (`229`)**, following a Wave 2 spike of **`169`** on Dec 14.
- **Jan 1, 2027 Continuation (first ~12.5h, through `12:33 UTC`):** Already **95** policy-ban posts (`~182/day` pace; `52` in `r/InstagramDisabledBans`, `27` in `r/FixMyInstagram`) from `69` unique authors (**50 brand-new** vs December), while `r/InstagramDisabledBans` gained **+150 subscribers in ~24 hours** (`29,168 → 29,318`).
- **#1 Cited Reason:** False **CSE / CSAM / SOC / SOM (Child Safety)** flags — **498 unique users (`40.9%` of `1,217` users naming a reason)** and **562 posts (`40.5%` of `1,388` posts naming a reason)**, overwhelmingly hitting Instagram (`420` IG-only, `121` linked IG+FB, `12` FB-only).
- **#1 Disclosed Country (even on Reddit):** **India** (`144` users, **31.2%** of `461` location-disclosed users), ahead of **Europe / EU combined** (`90`, `19.5%`) and the **United States** (`86`, `18.7%`), followed by **Australia** (`39`, `8.5%`), **Canada** (`36`, `7.8%`), and the **UK** (`30`, `6.5%`).
- **Gender:** Only **8 / 3,469 (`0.23%`)** users self-disclosed gender (`7 Male, 1 Female`) — empirically uncollectable from Reddit text and excluded from publishable demographic claims.

See **[FINDINGS.md](./FINDINGS.md)** for the complete audited report, daily table, methodology, caveats, Jan 1 continuation, and standout threads.

---

## Active Publishable Blog Post

The publish-ready article and active visuals live at the repository paths required by `scripts/build-index.mjs` and `nizarsway.com`:

- Article: **[`posts/meta-ai-ban-wave-dec-2026.md`](../posts/meta-ai-ban-wave-dec-2026.md)**
- Active media: `../images/meta-ban-no-human.webp`, `../images/meta-ban-no-human-cover.webp`, `../images/meta-ban-reasons.webp`, `../images/meta-ban-scale.webp`, `../images/meta-ban-every-6-minutes.webp`, and `../images/og/meta-ai-ban-wave-dec-2026.jpg`

---

## Directory Structure

```text
meta-ban-wave-dec-2026/
├── README.md                                          # This index
├── FINDINGS.md                                        # Complete audited findings & methodology report
├── drafts/
│   └── meta-ai-ban-wave-dec-2026.charts-version.md    # Preserved earlier 5-chart draft version
├── data/
│   ├── clean/
│   │   ├── meta_bans_dec2026_clean.csv                # 4,442 verified Meta policy/AI ban posts (complete Dec 1–31)
│   │   ├── meta_bans_jan2027_latest.csv               # 95 verified Jan 1, 2027 continuation posts (through 12:33 UTC)
│   │   ├── unique_users_dec2026.csv                   # 3,469 verified unique banned Redditors (Dec 1–31 rollup)
│   │   ├── audited_summary_dec2026.json               # Full audited post-level, user-level, surge & Jan 1 metrics
│   │   └── motion_series_dec2026.json                 # Reconciled Dec 1–31 cumulative daily series for charts
│   └── raw/
│       ├── raw_run1.json                              # Apify automation-lab/reddit-scraper Run 1
│       ├── raw_run2.json                              # Apify automation-lab/reddit-scraper Run 2
│       ├── redditapis_posts.json                      # RedditAPIs Phase 1–2 posts
│       ├── redditapis_posts_early_dec.json            # RedditAPIs initial Dec 1–19 backfill posts
│       ├── redditapis_posts_update_20270101.json      # RedditAPIs Jan 1 update (713 posts >= Dec 30, through Jan 1 12:33 UTC)
│       ├── redditapis_posts_update_20270101_fulldec.json    # Deep full-Dec recovery (+553 brand-new Dec 1–19 posts)
│       ├── redditapis_comments.json                   # RedditAPIs Phase 3 comments
│       ├── redditapis_comments_early_dec.json         # RedditAPIs initial Dec 1–19 backfill comments
│       ├── redditapis_comments_update_20270101.json   # RedditAPIs Jan 1 update (2,116 comments across 85 active threads)
│       ├── redditapis_comments_update_20270101_fulldec.json # Deep full-Dec recovery (+796 comments across 65 threads)
│       ├── subreddit_stats.json                       # Subreddit metadata baseline (Dec 31, 2026)
│       └── subreddit_stats_20270101.json              # Subreddit metadata snapshot (Jan 1, 2027)
├── scripts/
│   ├── analyze_dataset.py                             # Full deterministic audit, CSV & motion-series generator
│   ├── update_latest_reddit.py                        # Incremental /new + comments updater via api.redditapis.com
│   ├── collect_full_december.py                       # Full-Dec flair & structural recovery sweep (Phase 1)
│   ├── collect_full_december_p2.py                    # Full-Dec medium-frequency sort=new recovery sweep (Phase 2)
│   ├── collect_full_december_p3.py                    # Full-Dec FMI tail sweep + new-thread comments (Phase 3)
│   ├── collect_redditapis.py                          # Initial Phase 1–3 collector
│   ├── backfill_early_dec.py                          # Initial geography-neutral Dec 1–19 backfill collector
│   ├── collect_early_dec_comments.py                  # Initial Dec 1–19 thread comment collector
│   ├── mine_stories.py                                # Story/quote miner across clean & raw Reddit posts
│   └── render_visuals.mjs                             # Renders the archived 5 static editorial charts + OG card
└── visuals/
    ├── meta_ban_wave_motion_studio.html               # Standalone dark 5-reel canvas motion studio (paused by default)
    ├── meta_ban_wave_web_embed.html                   # Standalone dark 5-section interactive report (paused by default)
    └── charts/                                        # Archived earlier 5-chart static visuals & chart OG card
        ├── meta-ai-ban-wave-hero.webp
        ├── meta-ai-appeal-loop.webp
        ├── meta-ban-reasons-chart.webp
        ├── meta-dec2026-surge-chart.webp
        ├── meta-ban-patterns-cascade-geo.webp
        └── meta-ai-ban-wave-dec-2026-og-charts.jpg
```

## Reproducing the Audit Locally

```bash
python3 meta-ban-wave-dec-2026/scripts/analyze_dataset.py
```

The analysis script auto-discovers all raw snapshots and incremental `redditapis_*_update_*.json` files in `data/raw/` and deterministically regenerates all five files in `data/clean/` with zero API calls or secrets required.
