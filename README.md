# nizarsway.com — Blog Content

Decoupled Markdown content and media repository for [nizarsway.com/blog](https://nizarsway.com/blog).

Cloud Run reads published posts straight from `raw.githubusercontent.com/nizarkadri/blog-content/main` — zero GitHub API rate limits, zero PATs, and zero website redeploys to publish or edit articles.

## Repository Structure

```text
posts/                  Published Markdown articles (<slug>.md)
images/                 Inline & cover images (*.webp, *.png, *.jpg)
images/og/              Optional 1200x630 JPEG Open Graph / Twitter cards (<slug>.jpg, blog-index.jpg)
scripts/build-index.mjs Zero-dependency index generator & frontmatter/image validator
index.json              Auto-generated manifest of all published posts
.github/workflows/      Regenerates index.json and triggers on-demand revalidation on push to main
```

## Branching Workflow

| Branch  | Purpose | Loaded by nizarsway.com? |
| ------- | ------- | ------------------------ |
| `main`  | Published articles & media | **Yes** (the ONLY branch read by production) |
| `draft` | Work-in-progress staging & edits | **No** |

To publish a new post:
1. Draft in `draft` (`posts/<slug>.md` + any assets in `images/`).
2. Merge or cherry-pick to `main` and push.
3. GitHub Actions validates frontmatter & image paths, regenerates `index.json` if changed, and sends an HMAC-SHA256 signed `POST` to `https://nizarsway.com/api/revalidate-blog` (when `BLOG_REVALIDATE_SECRET` is configured). Without the webhook secret, Cloud Run still picks up changes automatically within 5 minutes via Next.js ISR (`revalidate: 300`).

## Post Frontmatter & Image Conventions

```yaml
---
title: "Post Title"
seoTitle: "Plain Search Title, 60 Characters or Less"
date: 2026-12-06
slug: my-post-slug
excerpt: "One or two concise sentences shown in cards, SEO, and OG descriptions."
tags: ['AI Engineering', 'Local LLM']
coverImage: images/my-cover.webp
author: Nizar Kadri
readingTime: 7
featured: false
---
```

- **Inline images**: place images in `images/` and reference them in `posts/<slug>.md` as `![Alt text](../images/my-diagram.webp)` (so they preview cleanly on GitHub and resolve to `https://raw.githubusercontent.com/nizarkadri/blog-content/main/images/my-diagram.webp` on `nizarsway.com`).
- **Social cards (`og:image` / `twitter:image`)**: drop an optional `1200x630` JPEG at `images/og/<slug>.jpg`. If omitted, `nizarsway.com` automatically generates a dynamic 1200x630 PNG card via `app/(root)/blog/[slug]/opengraph-image.tsx`.

## Search titles (required)

Every post needs a `seoTitle`. It is the title Google and the browser tab show. The `title` stays as the headline on the page, in the blog list and on social cards, so it can be as creative as you like.

- Start with the words people type into search, such as "Gemini 4 Code Stolen" or "Error 403 access_denied".
- Keep it to 60 characters. Google cuts off longer ones.
- Promise only what the post delivers. Google may swap in its own title if yours doesn't match the page.
- Give each post a different one. Posts on the same topic should target different searches.

`scripts/build-index.mjs` stops with an error if a `seoTitle` is missing, too long or already used, and the post will not be added to the blog list until that is fixed.

## Local Validation

```bash
node scripts/build-index.mjs
node scripts/build-index.mjs --check
```

## Instant Cache Revalidation Setup

Configure the same shared secret (`BLOG_REVALIDATE_SECRET`) in:
1. **Google Cloud Run** (`portfolio-website` service environment variable / Secret Manager).
2. **GitHub Actions Repository Secrets** (`nizarkadri/blog-content` → Settings → Secrets and variables → Actions → `BLOG_REVALIDATE_SECRET`).
