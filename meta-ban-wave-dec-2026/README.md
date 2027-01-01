# Meta (Instagram & Facebook) Automated Ban Wave — December 2026 Dataset & Findings

Research dossier, audited Reddit datasets, collection/analysis scripts, and standalone interactive visuals investigating the **December 1–31, 2026 Meta (Instagram + Facebook) automated ban wave** (plus a live **January 1, 2027** continuation snapshot through `12:33 UTC`), staged on the `draft` branch of `nizarkadri/blog-content`.

## Headline Numbers (Complete Dec 1–31, 2026 Full-Month Floor)

- **3,983** verified Meta policy/AI ban posts across **10 active subreddits** (`5,488` deduplicated raw Dec 2026 posts; `75` pure non-ban account hacks excluded) + **16,853** Dec ban-thread comments.
- **3,238** verified unique self-reported banned Redditors (`2,553` unique ban-post authors + `685` additional unique commenters reporting their own ban; cross-sub dedup ratio = `0.765`).
- **New Year's Eve (Full 24h Dec 31) Tied the All-Time Month Peak (`229` posts) and Set a New Record on `r/InstagramDisabledBans` (`125` posts):**
  - `r/InstagramDisabledBans` (`/new` complete census): `74.1 → 109.2 posts/day` (**+47%**, Dec 31 peak `124`)
  - `r/FixMyInstagram` (`/new` complete census): `44.0 → 56.5 posts/day` (**+28%**, Dec 29 peak `61`, Dec 31 `52`)
  - `r/facebook` policy bans (`/new` complete census): `9.3 → 15.3 posts/day` (**+64%**, Dec 29 peak `18`, Dec 31 `13`; **29.7%** of all `1,001` unbiased `r/facebook/new` Dec posts were Meta policy/AI bans)
- **Jan 1, 2027 Continuation (first ~12.5h, through `12:33 UTC`):** Already **95** policy-ban posts (`~182/day` pace; `52` in `r/InstagramDisabledBans`, `27` in `r/FixMyInstagram`) from `69` unique authors (**51 brand-new** vs December), while `r/InstagramDisabledBans` gained **+150 subscribers in ~24 hours** (`29,168 → 29,318`).
- **#1 Cited Reason:** False **CSE / CSAM / SOC / SOM (Child Safety)** flags — **465 unique users (`40.9%` of users naming a reason)** and **516 posts (`40.9%` of posts naming a reason)**, overwhelmingly hitting Instagram (`380` IG-only, `115` linked IG+FB, `12` FB-only).
- **#1 Disclosed Country (even on Reddit):** **India** (`139` users, **31.9%** of `436` location-disclosed users), ahead of the **United States** (`84`, `19.3%`) and **Europe / EU combined** (`84`, `19.3%`), driven heavily by IT Rules / Grievance Appellate Committee (GAC) appeals.
- **Gender:** Only **8 / 3,238 (`0.25%`)** users self-disclosed gender (`7 Male, 1 Female`) — empirically uncollectable from Reddit text and excluded from publishable demographic claims.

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
├── README.md                                       # This index
├── FINDINGS.md                                     # Complete audited findings & methodology report
├── drafts/
│   └── meta-ai-ban-wave-dec-2026.charts-version.md # Preserved earlier 5-chart draft version
├── data/
│   ├── clean/
│   │   ├── meta_bans_dec2026_clean.csv             # 3,983 verified Meta policy/AI ban posts (complete Dec 1–31)
│   │   ├── meta_bans_jan2027_latest.csv            # 95 verified Jan 1, 2027 continuation posts (through 12:33 UTC)
│   │   ├── unique_users_dec2026.csv                # 3,238 verified unique banned Redditors (Dec 1–31 rollup)
│   │   ├── audited_summary_dec2026.json            # Full audited post-level, user-level, surge & Jan 1 metrics
│   │   └── motion_series_dec2026.json              # Reconciled Dec 1–31 cumulative daily series for charts
│   └── raw/
│       ├── raw_run1.json                           # Apify automation-lab/reddit-scraper Run 1
│       ├── raw_run2.json                           # Apify automation-lab/reddit-scraper Run 2
│       ├── redditapis_posts.json                   # RedditAPIs Phase 1–2 posts
│       ├── redditapis_posts_early_dec.json         # RedditAPIs geography-neutral Dec 1–19 backfill posts
│       ├── redditapis_posts_update_20270101.json   # RedditAPIs Jan 1 update (713 posts >= Dec 30, through Jan 1 12:33 UTC)
│       ├── redditapis_comments.json                # RedditAPIs Phase 3 comments
│       ├── redditapis_comments_early_dec.json      # RedditAPIs Dec 1–19 backfill comments
│       ├── redditapis_comments_update_20270101.json# RedditAPIs Jan 1 update (2,116 comments across 85 active threads)
│       ├── subreddit_stats.json                    # Subreddit metadata baseline (Dec 31, 2026)
│       └── subreddit_stats_20270101.json           # Subreddit metadata snapshot (Jan 1, 2027)
├── scripts/
│   ├── analyze_dataset.py                          # Full deterministic audit, CSV & motion-series generator
│   ├── update_latest_reddit.py                     # Incremental /new + comments updater via api.redditapis.com
│   ├── collect_redditapis.py                       # Initial Phase 1–3 collector
│   ├── backfill_early_dec.py                       # Geography-neutral Dec 1–19 backfill collector
│   ├── collect_early_dec_comments.py               # Dec 1–19 thread comment collector
│   ├── mine_stories.py                             # Story/quote miner across clean & raw Reddit posts
│   └── render_visuals.mjs                          # Renders the archived 5 static editorial charts + OG card
└── visuals/
    ├── meta_ban_wave_motion_studio.html            # Standalone dark 5-reel canvas motion studio (paused by default)
    ├── meta_ban_wave_web_embed.html                # Standalone dark 5-section interactive report (paused by default)
    └── charts/                                     # Archived earlier 5-chart static visuals & chart OG card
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
