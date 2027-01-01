# Meta (Instagram & Facebook) Automated Ban Wave — December 2026 Dataset & Findings

Research dossier, audited Reddit datasets, collection/analysis scripts, and standalone interactive visuals investigating the **December 1–31, 2026 Meta (Instagram + Facebook) automated ban wave** (staged on the `draft` branch of `nizarkadri/blog-content` ahead of article drafting).

## Headline Numbers (Audited Floor, Dec 1–31, 2026)

- **3,871** verified Meta policy/AI ban posts across **10 active subreddits** (`5,315` deduplicated raw Dec 2026 posts; `72` pure non-ban account hacks excluded) + **15,672** comments across 387 top threads.
- **3,158** verified unique self-reported banned Redditors (`2,499` unique ban-post authors + `659` additional unique commenters reporting their own ban; cross-sub dedup ratio = `0.768`).
- **Confirmed Dec 29 Surge (Unbiased `/new` Censuses Only):**
  - `r/InstagramDisabledBans`: `74.1 → 104.3 posts/day` (**+41%**, Dec 29 peak `114`)
  - `r/FixMyInstagram`: `44.0 → 57.7 posts/day` (**+31%**, Dec 29 peak `61`)
  - `r/facebook` policy bans: `9.3 → 16.5 posts/day` (**+77%**, Dec 29 peak `18`; **29.4%** of all 988 unbiased `r/facebook/new` posts in Dec 2026 were Meta policy/AI bans)
- **#1 Cited Reason:** False **CSE / CSAM / SOC / SOM (Child Safety)** flags — **450 unique users (40.8% of users naming a reason)** and **490 posts (40.6% of posts naming a reason)**, overwhelmingly hitting Instagram (`362` IG-only, `109` linked IG+FB, `11` FB-only).
- **#1 Disclosed Country (even on Reddit):** **India** (`127` users, **30.8%** of `413` location-disclosed users), ahead of the **United States** (`80`, `19.4%`) and **Europe / EU combined** (`80`, `19.4%`), driven heavily by IT Rules / Grievance Appellate Committee (GAC) appeals.
- **Gender:** Only **8 / 3,158 (0.25%)** users self-disclosed gender (`7 Male, 1 Female`) — empirically uncollectable from Reddit text and excluded from publishable demographic claims.

See **[FINDINGS.md](./FINDINGS.md)** for the complete audited report, methodology, caveats, daily timeline, country breakdown, ban reasons, and standout threads.

---

## Active Publishable Blog Post

The publish-ready article and active visuals live at the repository paths required by `scripts/build-index.mjs` and `nizarsway.com`:

- Article: **[`posts/meta-ai-ban-wave-dec-2026.md`](../posts/meta-ai-ban-wave-dec-2026.md)**
- Active media: `../images/meta-ban-no-human.webp`, `../images/meta-ban-no-human-cover.webp`, `../images/meta-ban-reasons.webp`, `../images/meta-ban-scale.webp`, `../images/meta-ban-every-6-minutes.webp`, and `../images/og/meta-ai-ban-wave-dec-2026.jpg`

---

## Directory Structure

```text
meta-ban-wave-dec-2026/
├── README.md                                  # This index
├── FINDINGS.md                                # Complete audited findings & methodology report
├── drafts/
│   └── meta-ai-ban-wave-dec-2026.charts-version.md  # Preserved earlier 5-chart draft version
├── data/
│   ├── clean/
│   │   ├── meta_bans_dec2026_clean.csv        # 3,871 verified Meta policy/AI ban posts (15 columns)
│   │   ├── unique_users_dec2026.csv           # 3,158 verified unique banned Redditors (per-user rollup)
│   │   ├── audited_summary_dec2026.json       # Full audited post-level & user-level summary metrics
│   │   └── motion_series_dec2026.json         # Reconciled Dec 1–31 cumulative daily series for charts
│   └── raw/
│       ├── raw_run1.json                      # Apify automation-lab/reddit-scraper Run 1 (843 Dec posts)
│       ├── raw_run2.json                      # Apify automation-lab/reddit-scraper Run 2 (2,370 Dec posts)
│       ├── redditapis_posts.json              # RedditAPIs Phase 1–2 posts (unbiased /new + top + searches)
│       ├── redditapis_posts_early_dec.json    # RedditAPIs geography-neutral Dec 1–19 backfill posts
│       ├── redditapis_comments.json           # RedditAPIs Phase 3 comments (top 232 threads)
│       ├── redditapis_comments_early_dec.json # RedditAPIs Dec 1–19 comments (155 newly found threads)
│       └── subreddit_stats.json               # Subreddit subscriber counts & creation dates
├── scripts/
│   ├── analyze_dataset.py                     # Full merge, dedup, incident/platform/reason/location/gender audit
│   ├── collect_redditapis.py                  # RedditAPIs Phase 1–3 collector (requires local REDDITAPIS_API_KEY)
│   ├── backfill_early_dec.py                  # Geography-neutral Dec 1–19 backfill collector
│   ├── collect_early_dec_comments.py          # Dec 1–19 thread comment collector
│   ├── mine_stories.py                        # Story/quote miner across clean & raw Dec 2026 Reddit posts
│   └── render_visuals.mjs                     # Renders the archived 5 static editorial charts + OG card
└── visuals/
    ├── meta_ban_wave_motion_studio.html       # Standalone dark 5-reel canvas motion studio (paused by default)
    ├── meta_ban_wave_web_embed.html           # Standalone dark 5-section interactive report (paused by default)
    └── charts/                                # Archived earlier 5-chart static visuals & chart OG card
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

The analysis script automatically reads from `data/raw/` and writes regenerated outputs to `data/clean/` with zero API calls or secrets required.
