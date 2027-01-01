import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';
import sharp from 'sharp';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const DOSSIER_ROOT = path.resolve(__dirname, '..');
const SUMMARY_PATH = path.join(DOSSIER_ROOT, 'data/clean/audited_summary_dec2026.json');
const IMG_DIR = path.join(DOSSIER_ROOT, 'visuals/charts');
const OG_DIR = path.join(DOSSIER_ROOT, 'visuals/charts');
const SLUG = 'meta-ai-ban-wave-dec-2026';

const summary = JSON.parse(fs.readFileSync(SUMMARY_PATH, 'utf8'));

const FONT_LINK = `
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700;800&family=Geist+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
`;

const BASE_CSS = `
  * { box-sizing: border-box; margin: 0; padding: 0; }
  :root {
    --canvas: #e5f3fc;
    --ink: #0e2238;
    --ink-2: #3b4f66;
    --ink-soft: #5b6d82;
    --blue: #1b6eb5;
    --blue-soft: #d4e8f8;
    --coral: #c8462c;
    --coral-bg: #fde9e4;
    --coral-border: #d97a63;
    --amber: #b87412;
    --amber-bg: #fdf4e3;
    --amber-border: #d49b3a;
    --green: #1e7a52;
    --green-bg: #e4f5ec;
    --green-border: #3d9a70;
    --card: #ffffff;
    --line: rgba(14, 34, 56, 0.14);
    --line-strong: rgba(14, 34, 56, 0.24);
  }
  html, body {
    width: 100%;
    height: 100%;
    background: var(--canvas);
    color: var(--ink);
    font-family: 'Geist', 'Segoe UI', system-ui, sans-serif;
    -webkit-font-smoothing: antialiased;
    overflow: hidden;
  }
  .mono { font-family: 'Geist Mono', ui-monospace, monospace; font-variant-numeric: tabular-nums; }
`;

function wrapHtml(width, height, bodyHtml, extraCss = '') {
  return `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
${FONT_LINK}
<style>
${BASE_CSS}
body { width: ${width}px; height: ${height}px; position: relative; }
${extraCss}
</style>
</head>
<body>${bodyHtml}</body>
</html>`;
}

// ---------------------------------------------------------------------------
// 1. HERO (1600x900) & OG CARD (1200x630) — matches uncensored-doesnt-mean-private.webp
// ---------------------------------------------------------------------------
function buildHeroHtml(isOg = false) {
  const w = isOg ? 1200 : 1600;
  const h = isOg ? 630 : 900;
  const scale = isOg ? 0.72 : 1;
  return wrapHtml(
    w,
    h,
    `
    <div class="stage">
      <div class="left">
        <div class="eyebrow mono">DEC 2026 DATA AUDIT · 3,871 BAN REPORTS</div>
        <h1>
          Banned by<br/>
          an AI.<br/>
          <span class="accent">No human left<br/>to call.</span>
        </h1>
        <p class="sub">
          Automated child-safety flags, instant rejections,<br/>
          and ten-year accounts wiped out in seconds.
        </p>
      </div>
      <div class="right">
        <svg viewBox="0 0 680 680" width="${Math.round(640 * scale)}" height="${Math.round(640 * scale)}" xmlns="http://www.w3.org/2000/svg">
          <!-- Soft grounding shadow -->
          <ellipse cx="350" cy="610" rx="220" ry="20" fill="#0e2238" opacity="0.08"/>

          <!-- Disconnected support cord looping from right edge -->
          <path d="M 480 495 C 555 495, 575 430, 560 390 C 545 352, 585 320, 628 332" fill="none" stroke="#0e2238" stroke-width="8" stroke-linecap="round"/>
          <!-- Cut spark marks -->
          <line x1="636" y1="316" x2="650" y2="306" stroke="#c8462c" stroke-width="5" stroke-linecap="round"/>
          <line x1="642" y1="335" x2="660" y2="338" stroke="#c8462c" stroke-width="5" stroke-linecap="round"/>
          <line x1="634" y1="352" x2="646" y2="365" stroke="#c8462c" stroke-width="5" stroke-linecap="round"/>

          <!-- Account profile card (left/back) -->
          <g transform="translate(18, 155)">
            <rect x="0" y="0" width="310" height="410" rx="28" fill="#ffffff" stroke="#0e2238" stroke-width="7"/>
            <!-- Top header bar -->
            <circle cx="54" cy="58" r="25" fill="#d4e8f8" stroke="#1b6eb5" stroke-width="4"/>
            <circle cx="54" cy="51" r="8.5" fill="#1b6eb5"/>
            <path d="M 38 73 C 41 62, 67 62, 70 73" fill="#1b6eb5"/>
            <rect x="94" y="42" width="142" height="14" rx="7" fill="#0e2238"/>
            <rect x="94" y="66" width="96" height="10" rx="5" fill="#9fb6ca"/>

            <!-- 3x2 Photo grid (10 years of photos) -->
            <rect x="26" y="108" width="78" height="72" rx="10" fill="#d4e8f8"/>
            <rect x="116" y="108" width="78" height="72" rx="10" fill="#e5f3fc"/>
            <rect x="206" y="108" width="78" height="72" rx="10" fill="#cfe5f7"/>
            <rect x="26" y="192" width="78" height="72" rx="10" fill="#e5f3fc"/>
            <rect x="116" y="192" width="78" height="72" rx="10" fill="#cfe5f7"/>
            <rect x="206" y="192" width="78" height="72" rx="10" fill="#d4e8f8"/>

            <!-- Subtle horizon shapes in tiles -->
            <circle cx="48" cy="132" r="9" fill="#1b6eb5" opacity="0.35"/>
            <path d="M 26 172 L 56 146 L 82 166 L 104 154 L 104 180 L 26 180 Z" fill="#1b6eb5" opacity="0.22"/>
            <circle cx="232" cy="218" r="10" fill="#1b6eb5" opacity="0.35"/>
            <path d="M 206 254 L 240 226 L 284 258 L 284 264 L 206 264 Z" fill="#1b6eb5" opacity="0.22"/>

            <!-- Diagonal DISABLED stamp across profile (positioned clear of monolith) -->
            <g transform="translate(142, 195) rotate(-13)">
              <rect x="-118" y="-32" width="236" height="64" rx="12" fill="#fde9e4" stroke="#c8462c" stroke-width="5"/>
              <text x="0" y="9" text-anchor="middle" font-family="Geist, sans-serif" font-weight="800" font-size="25" letter-spacing="1.8" fill="#c8462c">DISABLED</text>
            </g>

            <!-- Bottom rejected appeal pill inside card (kept fully visible left of monolith) -->
            <rect x="24" y="294" width="258" height="86" rx="16" fill="#fde9e4" stroke="#d97a63" stroke-width="3"/>
            <circle cx="50" cy="324" r="11" fill="#c8462c"/>
            <line x1="45" y1="319" x2="55" y2="329" stroke="#ffffff" stroke-width="3" stroke-linecap="round"/>
            <line x1="55" y1="319" x2="45" y2="329" stroke="#ffffff" stroke-width="3" stroke-linecap="round"/>
            <text x="72" y="329" font-family="Geist, sans-serif" font-weight="700" font-size="18" fill="#0e2238">Appeal rejected</text>
            <text x="40" y="361" font-family="Geist Mono, monospace" font-weight="600" font-size="14.5" fill="#9a311c">Auto-closed · No review</text>
          </g>

          <!-- AI Moderator monolith (right/front — echoes the navy server-with-eyes from uncensored post!) -->
          <g transform="translate(318, 82)">
            <rect x="0" y="0" width="246" height="476" rx="34" fill="#0f2842"/>
            <!-- Feet -->
            <rect x="34" y="472" width="44" height="20" rx="8" fill="#0f2842"/>
            <rect x="168" y="472" width="44" height="20" rx="8" fill="#0f2842"/>

            <!-- Top bay: Watching AI eyes -->
            <rect x="22" y="24" width="202" height="132" rx="18" fill="#183b5e"/>
            <!-- Status LEDs -->
            <circle cx="176" cy="46" r="6" fill="#e86f51"/>
            <circle cx="198" cy="46" r="6" fill="#f0b65a"/>
            <!-- Eyes looking left at the user card -->
            <circle cx="88" cy="96" r="24" fill="#ffffff"/>
            <circle cx="144" cy="96" r="24" fill="#ffffff"/>
            <circle cx="79" cy="96" r="10" fill="#0e2238"/>
            <circle cx="135" cy="96" r="10" fill="#0e2238"/>

            <!-- Middle bay: Classifier score bar -->
            <rect x="22" y="174" width="202" height="128" rx="18" fill="#183b5e"/>
            <text x="42" y="210" font-family="Geist Mono, monospace" font-size="14" font-weight="600" fill="#8fb8de">CLASSIFIER</text>
            <rect x="42" y="226" width="162" height="16" rx="8" fill="#0f2842"/>
            <rect x="42" y="226" width="144" height="16" rx="8" fill="#e05a3f"/>
            <text x="42" y="274" font-family="Geist Mono, monospace" font-size="15" font-weight="700" fill="#fde9e4">FLAG: AUTO-BAN</text>

            <!-- Bottom bay: Human support = 0 -->
            <rect x="22" y="320" width="202" height="132" rx="18" fill="#183b5e"/>
            <text x="42" y="356" font-family="Geist Mono, monospace" font-size="14" font-weight="600" fill="#8fb8de">HUMAN REVIEW</text>
            <rect x="42" y="374" width="162" height="52" rx="12" fill="#0f2842" stroke="#365e85" stroke-width="2"/>
            <circle cx="68" cy="400" r="8" fill="#c8462c"/>
            <text x="88" y="406" font-family="Geist Mono, monospace" font-size="16" font-weight="700" fill="#ffffff">OFFLINE</text>
          </g>
        </svg>
      </div>
    </div>
    `,
    `
    .stage {
      width: 100%; height: 100%;
      display: flex; align-items: center; justify-content: space-between;
      padding: ${isOg ? '48px 56px' : '64px 86px'};
      gap: ${isOg ? '24px' : '40px'};
    }
    .left {
      display: flex; flex-direction: column; gap: ${isOg ? '18px' : '24px'};
      max-width: ${isOg ? '560px' : '740px'};
    }
    .eyebrow {
      font-size: ${isOg ? '14px' : '18px'};
      font-weight: 600;
      letter-spacing: 0.08em;
      color: var(--ink-soft);
    }
    h1 {
      font-size: ${isOg ? '68px' : '92px'};
      font-weight: 800;
      line-height: 1.03;
      letter-spacing: -0.04em;
      color: var(--ink);
    }
    h1 .accent { color: var(--blue); }
    .sub {
      font-size: ${isOg ? '22px' : '29px'};
      line-height: 1.42;
      font-weight: 400;
      color: var(--ink-2);
    }
    .right {
      display: flex; align-items: center; justify-content: center; flex: none;
    }
    `
  );
}

// ---------------------------------------------------------------------------
// 2. APPEAL LOOP DIAGRAM (1600x900) — matches rented-gpu-prompt-plain-text.webp
// ---------------------------------------------------------------------------
function buildAppealLoopHtml() {
  const o = summary.outcomes;
  return wrapHtml(
    1600,
    900,
    `
    <div class="wrap">
      <div class="head">
        <h1>Inside Meta’s automated appeal loop</h1>
        <p class="subtitle">Signals reported across 3,871 verified December 2026 ban posts (multi-label; one post can mention several stages)</p>
      </div>

      <div class="top-flow">
        <!-- Step 1 -->
        <div class="node">
          <div class="icon-box">
            <svg width="78" height="78" viewBox="0 0 80 80" fill="none">
              <rect x="14" y="10" width="52" height="60" rx="10" fill="#fff" stroke="#0e2238" stroke-width="4.5"/>
              <circle cx="40" cy="34" r="10" fill="#d4e8f8" stroke="#1b6eb5" stroke-width="3.5"/>
              <rect x="24" y="52" width="32" height="7" rx="3.5" fill="#c8462c"/>
            </svg>
          </div>
          <div class="node-title">AI flags your account</div>
          <div class="node-sub">No post or evidence shown</div>
        </div>

        <div class="arrow">
          <svg width="68" height="28" viewBox="0 0 68 28"><line x1="2" y1="14" x2="54" y2="14" stroke="#0e2238" stroke-width="4" stroke-linecap="round"/><polygon points="52,5 66,14 52,23" fill="#0e2238"/></svg>
        </div>

        <!-- Step 2 -->
        <div class="node">
          <div class="icon-box">
            <svg width="78" height="78" viewBox="0 0 80 80" fill="none">
              <rect x="10" y="18" width="60" height="44" rx="10" fill="#fff" stroke="#1b6eb5" stroke-width="4.5"/>
              <circle cx="30" cy="38" r="9" fill="#d4e8f8" stroke="#1b6eb5" stroke-width="3"/>
              <line x1="46" y1="33" x2="60" y2="33" stroke="#1b6eb5" stroke-width="3.5" stroke-linecap="round"/>
              <line x1="46" y1="44" x2="57" y2="44" stroke="#8fb8de" stroke-width="3.5" stroke-linecap="round"/>
            </svg>
          </div>
          <div class="node-title">Video selfie &amp; ID</div>
          <div class="node-sub"><strong class="mono">${o['Video Selfie / ID Verification']}</strong> posts (10.3%)</div>
        </div>

        <div class="arrow">
          <svg width="68" height="28" viewBox="0 0 68 28"><line x1="2" y1="14" x2="54" y2="14" stroke="#0e2238" stroke-width="4" stroke-linecap="round"/><polygon points="52,5 66,14 52,23" fill="#0e2238"/></svg>
        </div>

        <!-- Big Box: Automated Review -->
        <div class="machine-box">
          <div class="machine-head">
            <div class="machine-title">Automated review — no human in the loop</div>
            <div class="machine-sub">What happens next inside the app</div>
          </div>
          <div class="inner-grid">
            <div class="inner-card coral">
              <div class="ic-top">
                <span class="ic-label">Instant rejection</span>
                <span class="ic-num mono">${o['Instant / Auto-Rejected (Perm Disabled)']}</span>
              </div>
              <div class="ic-desc">13.1% · “Permanently disabled” in seconds or minutes</div>
            </div>
            <div class="inner-card amber">
              <div class="ic-top">
                <span class="ic-label">Stuck in limbo</span>
                <span class="ic-num mono">${o['Stuck in Review / Waiting']}</span>
              </div>
              <div class="ic-desc">8.9% · “180 days” countdown with zero status updates</div>
            </div>
            <div class="inner-card coral">
              <div class="ic-top">
                <span class="ic-label">Re-banned after recovery</span>
                <span class="ic-num mono">${o['Re-banned After Recovery']}</span>
              </div>
              <div class="ic-desc">2.7% · Reinstated by email, then wiped again</div>
            </div>
            <div class="inner-card green">
              <div class="ic-top">
                <span class="ic-label">Recovered / discussing paths</span>
                <span class="ic-num mono">${o['Recovered / Reinstated']}</span>
              </div>
              <div class="ic-desc">16.7% · Often only after outside escalation</div>
            </div>
          </div>
        </div>
      </div>

      <div class="bottom">
        <h2>Where people go when the appeal button dead-ends</h2>
        <div class="bottom-grid">
          <div class="b-card amber-b">
            <div class="b-head">
              <strong>Pay Meta Verified</strong>
              <span class="b-badge mono">${o['Paid Meta Verified Support']} posts · 11.3%</span>
            </div>
            <p>Paying the company that banned you just to open a support chat — often answered with scripted loops.</p>
          </div>
          <div class="b-card coral-b">
            <div class="b-head">
              <strong>Legal escalation</strong>
              <span class="b-badge mono">${o['Legal Escalation (Small Claims / AG / LegalShield)']} posts · 4.4%</span>
            </div>
            <p>Small claims court filings, LegalShield demand letters, and State Attorney General consumer complaints.</p>
          </div>
          <div class="b-card blue-b">
            <div class="b-head">
              <strong>Regulators</strong>
              <span class="b-badge mono">${o['Regulatory (EU DSA / GDPR / OPC / OAIC / India Grievance)']} posts · 3.2%</span>
            </div>
            <p>India’s GAC portal, EU DSA out-of-court appeals, GDPR filings, and Canada’s Privacy Commissioner.</p>
          </div>
        </div>
      </div>
    </div>
    `,
    `
    .wrap {
      width: 100%; height: 100%;
      padding: 58px 74px 52px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .head h1 { font-size: 46px; font-weight: 800; letter-spacing: -0.035em; line-height: 1.1; }
    .subtitle { margin-top: 10px; font-size: 21px; color: var(--ink-soft); }

    .top-flow {
      display: flex; align-items: center; justify-content: space-between; gap: 16px;
      margin-top: 8px;
    }
    .node {
      width: 220px; flex: none;
      display: flex; flex-direction: column; align-items: center; text-align: center; gap: 10px;
    }
    .icon-box {
      width: 112px; height: 112px; border-radius: 24px;
      background: rgba(255,255,255,0.72); border: 2px solid var(--line);
      display: flex; align-items: center; justify-content: center;
    }
    .node-title { font-size: 22px; font-weight: 700; color: var(--ink); line-height: 1.2; }
    .node-sub { font-size: 18px; color: var(--ink-soft); line-height: 1.3; }
    .node-sub strong { color: var(--blue); font-weight: 700; }
    .arrow { flex: none; display: flex; align-items: center; margin-bottom: 44px; }

    .machine-box {
      flex: 1;
      background: var(--card);
      border: 3.5px solid var(--ink);
      border-radius: 26px;
      padding: 26px 28px 28px;
    }
    .machine-title { font-size: 25px; font-weight: 800; letter-spacing: -0.02em; color: var(--ink); }
    .machine-sub { font-size: 18px; font-weight: 600; color: var(--coral); margin-top: 4px; margin-bottom: 18px; }
    .inner-grid {
      display: grid; grid-template-columns: 1fr 1fr; gap: 14px;
    }
    .inner-card {
      border-radius: 16px; padding: 16px 18px;
      display: flex; flex-direction: column; gap: 6px;
    }
    .inner-card.coral { background: var(--coral-bg); }
    .inner-card.amber { background: var(--amber-bg); }
    .inner-card.green { background: var(--green-bg); }
    .ic-top { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; }
    .ic-label { font-size: 19px; font-weight: 700; color: var(--ink); }
    .ic-num { font-size: 22px; font-weight: 800; color: var(--ink); }
    .inner-card.coral .ic-num { color: var(--coral); }
    .inner-card.amber .ic-num { color: var(--amber); }
    .inner-card.green .ic-num { color: var(--green); }
    .ic-desc { font-size: 16px; color: var(--ink-2); line-height: 1.35; }

    .bottom h2 { font-size: 29px; font-weight: 800; letter-spacing: -0.025em; margin-bottom: 16px; }
    .bottom-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; }
    .b-card {
      background: var(--card); border-radius: 18px; padding: 20px 22px;
      border: 2.5px solid var(--coral-border);
      display: flex; flex-direction: column; gap: 10px;
    }
    .b-card.amber-b { border-color: var(--amber-border); }
    .b-card.coral-b { border-color: var(--coral-border); }
    .b-card.blue-b { border-color: #4f94cf; }
    .b-head { display: flex; align-items: baseline; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
    .b-card strong { font-size: 22px; font-weight: 800; color: var(--ink); }
    .b-badge { font-size: 15px; font-weight: 700; color: var(--ink-soft); }
    .b-card.coral-b .b-badge { color: var(--coral); }
    .b-card.amber-b .b-badge { color: var(--amber); }
    .b-card.blue-b .b-badge { color: var(--blue); }
    .b-card p { font-size: 17px; color: var(--ink-2); line-height: 1.42; }
    `
  );
}

// ---------------------------------------------------------------------------
// 3. CITED BAN REASONS BAR CHART (1600x900) — matches uncensored-models-refusal-rates.webp
// ---------------------------------------------------------------------------
function buildReasonsChartHtml() {
  // Authoritative unique-user figures from FINDINGS.md Section 5 (n = 1,103 named users)
  const items = [
    { label: 'Child safety (CSE / CSAM / SOC / SOM)', count: 450, pct: 40.8, highlight: true },
    { label: 'Community Guidelines (generic)', count: 279, pct: 25.3 },
    { label: 'Account hacked → triggered Meta ban', count: 174, pct: 15.8 },
    { label: 'Account Integrity / Authenticity', count: 173, pct: 15.7 },
    { label: 'Linked account / device cascade', count: 138, pct: 12.5 },
    { label: 'Spam / automation / 3rd-party apps', count: 111, pct: 10.1 },
    { label: 'Impersonation / fraud / deception', count: 93, pct: 8.4 },
    { label: 'Underage / age flag', count: 36, pct: 3.3 },
  ];
  const maxPct = 44;

  const rowsHtml = items
    .map((it) => {
      const w = ((it.pct / maxPct) * 100).toFixed(1);
      return `
      <div class="row ${it.highlight ? 'is-hi' : ''}">
        <div class="r-label">${it.label}</div>
        <div class="r-track">
          <div class="r-bar" style="width: ${w}%;"></div>
          <div class="r-val mono"><strong>${it.pct.toFixed(1)}%</strong> <span>(${it.count})</span></div>
        </div>
      </div>`;
    })
    .join('');

  return wrapHtml(
    1600,
    900,
    `
    <div class="wrap">
      <div class="head">
        <h1>2 in 5 people who got a reason were accused of child abuse</h1>
        <p class="subtitle">Share of 1,103 unique Redditors in December 2026 who named Meta’s cited ban reason (multi-label)</p>
      </div>

      <div class="chart">
        ${rowsHtml}
      </div>

      <div class="callout">
        <strong>Overwhelmingly an Instagram flag:</strong> 362 IG-only and 109 linked IG &amp; FB posts cited CSE — vs. just 11 Facebook-only.
      </div>

      <div class="source">
        Source: Audited December 2026 Reddit dataset (3,871 verified policy-ban posts, 3,158 unique users). The other 65.1% received vague lockouts or posted screenshots without a named reason.
      </div>
    </div>
    `,
    `
    .wrap {
      width: 100%; height: 100%;
      padding: 58px 82px 48px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .head h1 { font-size: 46px; font-weight: 800; letter-spacing: -0.035em; line-height: 1.1; }
    .subtitle { margin-top: 10px; font-size: 22px; color: var(--ink-soft); }

    .chart {
      display: flex; flex-direction: column; gap: 0;
      margin: 12px 0;
    }
    .row {
      display: grid; grid-template-columns: 440px 1fr; align-items: center; gap: 24px;
    }
    .r-label {
      text-align: right; font-size: 21px; font-weight: 600; color: var(--ink);
    }
    .row.is-hi .r-label { font-weight: 800; color: var(--coral); }
    .r-track {
      border-left: 2px solid var(--line-strong);
      padding: 10px 0;
      display: flex; align-items: center; gap: 16px;
    }
    .r-bar {
      height: 38px;
      border-radius: 0 9px 9px 0;
      background: var(--blue);
    }
    .row.is-hi .r-bar { background: var(--coral); }
    .r-val {
      font-size: 21px; color: var(--ink); white-space: nowrap;
    }
    .r-val strong { font-weight: 800; }
    .row.is-hi .r-val strong { color: var(--coral); }
    .r-val span { color: var(--ink-soft); font-size: 18px; font-weight: 500; }

    .callout {
      background: var(--coral-bg);
      border: 2.5px solid var(--coral-border);
      border-radius: 16px;
      padding: 20px 28px;
      text-align: center;
      font-size: 21px;
      color: var(--ink);
    }
    .callout strong { color: var(--coral); font-weight: 800; }
    .source {
      font-size: 16.5px; color: var(--ink-soft); line-height: 1.4;
    }
    `
  );
}

// ---------------------------------------------------------------------------
// 4. DECEMBER 2026 DAILY SURGE CHART (1600x900)
// ---------------------------------------------------------------------------
function buildSurgeChartHtml() {
  const days = [];
  for (let d = 1; d <= 31; d++) {
    const key = `2026-12-${String(d).padStart(2, '0')}`;
    days.push({ day: d, total: summary.daily_counts[key].total });
  }

  const svgW = 1430;
  const svgH = 385;
  const padL = 62;
  const padR = 24;
  const padT = 56;
  const padB = 48;
  const plotW = svgW - padL - padR;
  const plotH = svgH - padT - padB;
  const maxVal = 250;
  const step = plotW / days.length;
  const barW = Math.floor(step * 0.68);

  const gridLines = [0, 50, 100, 150, 200, 250]
    .map((v) => {
      const y = (padT + plotH - (v / maxVal) * plotH).toFixed(1);
      return `
        <line x1="${padL}" y1="${y}" x2="${svgW - padR}" y2="${y}" stroke="#0e2238" stroke-opacity="${v === 0 ? '0.26' : '0.09'}" stroke-width="${v === 0 ? 1.8 : 1}"/>
        <text x="${padL - 12}" y="${Number(y) + 5}" text-anchor="end" font-family="Geist Mono, monospace" font-size="14" fill="#5b6d82">${v}</text>
      `;
    })
    .join('');

  const bars = days
    .map((item, i) => {
      const x = padL + i * step + (step - barW) / 2;
      const bh = (item.total / maxVal) * plotH;
      const y = padT + plotH - bh;
      let fill = '#1b6eb5';
      let opacity = '0.88';
      if (item.day === 29 || item.day === 30) {
        fill = '#c8462c';
        opacity = '1';
      } else if (item.day === 27 || item.day === 28) {
        fill = '#d96b4d';
        opacity = '0.95';
      } else if (item.day === 31) {
        fill = '#7d98b3';
        opacity = '0.78';
      } else if (item.day === 14) {
        fill = '#15548d';
        opacity = '1';
      }
      const showLabel = [1, 5, 10, 14, 20, 25, 29, 31].includes(item.day);
      const xCenter = x + barW / 2;
      return `
        <rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barW}" height="${bh.toFixed(1)}" rx="5" fill="${fill}" fill-opacity="${opacity}"/>
        ${
          showLabel
            ? `<text x="${xCenter.toFixed(1)}" y="${svgH - 16}" text-anchor="middle" font-family="Geist Mono, monospace" font-size="14" font-weight="${item.day === 29 ? '700' : '500'}" fill="${item.day === 29 ? '#c8462c' : '#5b6d82'}">Dec ${item.day}${item.day === 31 ? '*' : ''}</text>`
            : ''
        }
      `;
    })
    .join('');

  const xOf = (day) => padL + (day - 1) * step + step / 2;
  const yOf = (val) => padT + plotH - (val / maxVal) * plotH;

  const annotations = `
    <!-- Dec 14 spike -->
    <line x1="${xOf(14).toFixed(1)}" y1="${(yOf(141) - 8).toFixed(1)}" x2="${xOf(14).toFixed(1)}" y2="${(yOf(141) - 38).toFixed(1)}" stroke="#15548d" stroke-width="2"/>
    <rect x="${(xOf(14) - 86).toFixed(1)}" y="${(yOf(141) - 70).toFixed(1)}" width="172" height="32" rx="8" fill="#ffffff" stroke="#1b6eb5" stroke-width="1.8"/>
    <text x="${xOf(14).toFixed(1)}" y="${(yOf(141) - 49).toFixed(1)}" text-anchor="middle" font-family="Geist, sans-serif" font-size="15" font-weight="700" fill="#0e2238">Dec 14: 141 posts</text>

    <!-- Dec 20 /new cap transition subtle marker -->
    <line x1="${xOf(20).toFixed(1)}" y1="${padT}" x2="${xOf(20).toFixed(1)}" y2="${padT + plotH}" stroke="#5b6d82" stroke-dasharray="5 5" stroke-opacity="0.45" stroke-width="1.5"/>
    <text x="${(xOf(20) + 8).toFixed(1)}" y="${padT + 18}" font-family="Geist Mono, monospace" font-size="13" fill="#5b6d82">Full uncapped /new window →</text>

    <!-- Dec 29 Peak callout -->
    <line x1="${xOf(29).toFixed(1)}" y1="${(yOf(229) - 6).toFixed(1)}" x2="${xOf(29).toFixed(1)}" y2="${(yOf(229) - 24).toFixed(1)}" stroke="#c8462c" stroke-width="2.5"/>
    <rect x="${(xOf(29) - 188).toFixed(1)}" y="${(yOf(229) - 60).toFixed(1)}" width="234" height="36" rx="9" fill="#c8462c"/>
    <text x="${(xOf(29) - 71).toFixed(1)}" y="${(yOf(229) - 36).toFixed(1)}" text-anchor="middle" font-family="Geist, sans-serif" font-size="16" font-weight="800" fill="#ffffff">Dec 29 peak: 229 posts</text>
  `;

  return wrapHtml(
    1600,
    900,
    `
    <div class="wrap">
      <div class="head">
        <h1>The December ban wave peaked on December 29</h1>
        <p class="subtitle">Daily verified Meta policy-ban posts across 10 subreddits (Dec 1–31, 2026; N = 3,871)</p>
      </div>

      <div class="chart-card">
        <svg viewBox="0 0 ${svgW} ${svgH}" width="100%" height="auto">
          ${gridLines}
          ${bars}
          ${annotations}
        </svg>
      </div>

      <div class="surge-strip">
        <div class="strip-label">
          <div class="sl-title">Measured strictly inside complete, uncapped <span class="mono">/new</span> feeds</div>
          <div class="sl-sub">All three independent subreddits peaked on the exact same day: Dec 29</div>
        </div>
        <div class="kpis">
          <div class="kpi">
            <div class="kpi-sub mono">r/InstagramDisabledBans</div>
            <div class="kpi-val mono">+41%</div>
            <div class="kpi-meta">74.1 → 104.3/day · peak 114</div>
          </div>
          <div class="kpi">
            <div class="kpi-sub mono">r/FixMyInstagram</div>
            <div class="kpi-val mono">+31%</div>
            <div class="kpi-meta">44.0 → 57.7/day · peak 61</div>
          </div>
          <div class="kpi">
            <div class="kpi-sub mono">r/facebook (policy bans)</div>
            <div class="kpi-val mono">+77%</div>
            <div class="kpi-meta">9.3 → 16.5/day · peak 18</div>
          </div>
        </div>
      </div>

      <div class="source">
        *Dec 31 is a partial day at snapshot capture. Early Dec (1–19) in r/InstagramDisabledBans is partially under-captured by Reddit’s ~1,000-post /new cap (~5,150–5,250 uncapped posts).
      </div>
    </div>
    `,
    `
    .wrap {
      width: 100%; height: 100%;
      padding: 54px 74px 44px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .head h1 { font-size: 46px; font-weight: 800; letter-spacing: -0.035em; line-height: 1.1; }
    .subtitle { margin-top: 8px; font-size: 21px; color: var(--ink-soft); }

    .chart-card {
      background: var(--card);
      border: 2px solid var(--line);
      border-radius: 22px;
      padding: 18px 20px 10px;
    }

    .surge-strip {
      display: grid; grid-template-columns: 360px 1fr; gap: 22px; align-items: center;
      background: rgba(255,255,255,0.68);
      border: 2px solid var(--line);
      border-radius: 20px;
      padding: 20px 24px;
    }
    .sl-title { font-size: 20px; font-weight: 800; color: var(--ink); line-height: 1.25; }
    .sl-sub { font-size: 16.5px; color: var(--ink-soft); margin-top: 6px; line-height: 1.35; }
    .kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; }
    .kpi {
      background: var(--card);
      border: 2px solid var(--coral-border);
      border-radius: 14px;
      padding: 14px 18px;
    }
    .kpi-sub { font-size: 14px; font-weight: 700; color: var(--ink-soft); }
    .kpi-val { font-size: 34px; font-weight: 800; color: var(--coral); line-height: 1.15; margin: 4px 0; }
    .kpi-meta { font-size: 15px; color: var(--ink-2); }

    .source { font-size: 16px; color: var(--ink-soft); line-height: 1.4; }
    `
  );
}

// ---------------------------------------------------------------------------
// 5. PATTERNS: ACCOUNTS CENTER CASCADE + GLOBAL GEOGRAPHY (1600x900)
// ---------------------------------------------------------------------------
function buildPatternsHtml() {
  const geos = [
    { name: 'India', count: 127, pct: 30.8, hi: true },
    { name: 'United States', count: 80, pct: 19.4 },
    { name: 'Europe / EU (excl. UK)', count: 80, pct: 19.4 },
    { name: 'Canada', count: 34, pct: 8.2 },
    { name: 'Australia', count: 33, pct: 8.0 },
    { name: 'United Kingdom', count: 26, pct: 6.3 },
    { name: 'Philippines', count: 18, pct: 4.4 },
  ];
  const geoBars = geos
    .map((g) => {
      const w = ((g.pct / 34) * 100).toFixed(1);
      return `
      <div class="g-row ${g.hi ? 'g-hi' : ''}">
        <div class="g-name">${g.name}</div>
        <div class="g-track">
          <div class="g-bar" style="width:${w}%"></div>
          <div class="g-val mono"><strong>${g.count}</strong> <span>(${g.pct.toFixed(1)}%)</span></div>
        </div>
      </div>`;
    })
    .join('');

  return wrapHtml(
    1600,
    900,
    `
    <div class="wrap">
      <div class="head">
        <h1>One Instagram flag knocks down linked accounts — worldwide</h1>
        <p class="subtitle">Platform blast radius across 3,871 posts (left) and self-disclosed geography among 413 unique users (right)</p>
      </div>

      <div class="panels">
        <!-- Left Panel: Platform + Accounts Center Cascade -->
        <div class="panel">
          <h2>Platform blast radius</h2>
          <p class="p-sub">Nearly 1 in 6 ban reports describes a linked-account domino cascade.</p>

          <!-- Stacked proportional bar -->
          <div class="stack-bar">
            <div class="seg s-ig" style="width: 75.0%"><span>75.0%</span></div>
            <div class="seg s-both" style="width: 16.5%"><span>16.5%</span></div>
            <div class="seg s-fb" style="width: 7.4%"></div>
            <div class="seg s-oth" style="width: 1.1%"></div>
          </div>

          <div class="legend">
            <div class="leg-item"><i class="dot d-ig"></i><span><strong>Instagram only</strong></span><span class="mono val">2,902 (75.0%)</span></div>
            <div class="leg-item"><i class="dot d-both"></i><span><strong>Both IG &amp; FB wiped together</strong></span><span class="mono val coral">639 (16.5%)</span></div>
            <div class="leg-item"><i class="dot d-fb"></i><span><strong>Facebook only</strong></span><span class="mono val">286 (7.4%)</span></div>
            <div class="leg-item"><i class="dot d-oth"></i><span><strong>Meta (unspecified)</strong></span><span class="mono val">44 (1.1%)</span></div>
          </div>

          <!-- Domino mini-diagram -->
          <div class="domino">
            <div class="d-box d-flag">
              <div class="d-title">1 AI flag</div>
              <div class="d-sub">Instagram</div>
            </div>
            <div class="d-arr">→</div>
            <div class="d-box d-hub">
              <div class="d-title">Accounts Center</div>
              <div class="d-sub">Shared link / device</div>
            </div>
            <div class="d-arr">→</div>
            <div class="d-targets">
              <span>Facebook</span>
              <span>Messenger</span>
              <span>Threads &amp; Quest</span>
            </div>
          </div>

          <div class="mini-note">
            In an unbiased full-month census of general <strong>r/facebook</strong> (988 posts), <strong>29.4%</strong> were Meta policy/AI bans (+4.0% pure hacks = <strong>1 in 3 posts</strong>).
          </div>
        </div>

        <!-- Right Panel: Disclosed Geography -->
        <div class="panel">
          <h2>Where disclosed victims posted from</h2>
          <p class="p-sub">India leads even on English-heavy Reddit, driven by GAC appeal threads.</p>
          <div class="geo-list">
            ${geoBars}
          </div>
          <div class="mini-note blue-note">
            <strong>Data hygiene:</strong> Strict self-disclosure audit (413 / 3,158 users). False location cues like “Meta Ireland” and “Menlo Park” were stripped. Gender was disclosed by only 8 users (0.25%) — too sparse to report.
          </div>
        </div>
      </div>

      <div class="source">
        Source: Audited Dec 2026 Reddit dataset (3,871 policy-ban posts, 3,158 unique users across 10 subreddits). Other disclosed regions: Latin America (33), Southeast Asia (32), Middle East (10).
      </div>
    </div>
    `,
    `
    .wrap {
      width: 100%; height: 100%;
      padding: 54px 74px 44px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .head h1 { font-size: 44px; font-weight: 800; letter-spacing: -0.035em; line-height: 1.1; }
    .subtitle { margin-top: 8px; font-size: 20px; color: var(--ink-soft); }

    .panels {
      display: grid; grid-template-columns: 1fr 1fr; gap: 28px;
      flex: 1; margin: 20px 0 14px;
    }
    .panel {
      background: var(--card);
      border: 2px solid var(--line);
      border-radius: 22px;
      padding: 28px 30px;
      display: flex; flex-direction: column; justify-content: space-between;
    }
    .panel h2 { font-size: 26px; font-weight: 800; letter-spacing: -0.02em; }
    .p-sub { font-size: 17.5px; color: var(--ink-soft); margin-top: 4px; }

    .stack-bar {
      display: flex; height: 46px; border-radius: 12px; overflow: hidden;
      gap: 3px; margin: 18px 0 14px;
    }
    .seg { display: flex; align-items: center; justify-content: center; color: #fff; font-weight: 800; font-size: 16px; }
    .s-ig { background: var(--blue); }
    .s-both { background: var(--coral); }
    .s-fb { background: #6b8eb2; }
    .s-oth { background: #b5c6d6; }

    .legend { display: flex; flex-direction: column; gap: 9px; margin-bottom: 16px; }
    .leg-item { display: flex; align-items: center; gap: 10px; font-size: 17px; }
    .leg-item .val { margin-left: auto; font-weight: 700; color: var(--ink); }
    .leg-item .val.coral { color: var(--coral); }
    .dot { width: 13px; height: 13px; border-radius: 4px; flex: none; }
    .d-ig { background: var(--blue); }
    .d-both { background: var(--coral); }
    .d-fb { background: #6b8eb2; }
    .d-oth { background: #b5c6d6; }

    .domino {
      display: flex; align-items: center; justify-content: space-between; gap: 10px;
      background: #f4f9fd; border: 2px solid var(--line); border-radius: 16px;
      padding: 16px 18px; margin-bottom: 14px;
    }
    .d-box {
      padding: 12px 14px; border-radius: 12px; text-align: center; flex: 1;
    }
    .d-flag { background: var(--coral-bg); border: 2px solid var(--coral-border); }
    .d-hub { background: var(--amber-bg); border: 2px solid var(--amber-border); }
    .d-title { font-size: 16px; font-weight: 800; color: var(--ink); }
    .d-sub { font-size: 14px; color: var(--ink-2); margin-top: 2px; }
    .d-arr { font-size: 24px; font-weight: 800; color: var(--coral); }
    .d-targets { display: flex; flex-direction: column; gap: 6px; flex: 1; }
    .d-targets span {
      background: var(--coral-bg); border: 1.5px solid var(--coral-border);
      border-radius: 8px; padding: 5px 10px; text-align: center;
      font-size: 14.5px; font-weight: 700; color: var(--ink);
    }

    .geo-list { display: flex; flex-direction: column; gap: 0; margin: 14px 0; }
    .g-row { display: grid; grid-template-columns: 195px 1fr; align-items: center; gap: 14px; }
    .g-name { text-align: right; font-size: 17.5px; font-weight: 600; color: var(--ink); }
    .g-row.g-hi .g-name { font-weight: 800; color: var(--coral); }
    .g-track {
      border-left: 2px solid var(--line-strong);
      padding: 8px 0;
      display: flex; align-items: center; gap: 10px;
    }
    .g-bar { height: 28px; border-radius: 0 7px 7px 0; background: var(--blue); }
    .g-row.g-hi .g-bar { background: var(--coral); }
    .g-val { font-size: 17px; white-space: nowrap; }
    .g-row.g-hi .g-val strong { color: var(--coral); }
    .g-val span { color: var(--ink-soft); font-size: 15px; }

    .mini-note {
      background: var(--amber-bg);
      border: 1.8px solid var(--amber-border);
      border-radius: 13px;
      padding: 13px 16px;
      font-size: 15.5px; line-height: 1.42; color: var(--ink-2);
    }
    .mini-note strong { color: var(--ink); }
    .mini-note.blue-note {
      background: #edf6fc;
      border-color: #7eb2dc;
    }

    .source { font-size: 16px; color: var(--ink-soft); line-height: 1.38; }
    `
  );
}

async function renderAll() {
  fs.mkdirSync(IMG_DIR, { recursive: true });
  fs.mkdirSync(OG_DIR, { recursive: true });

  const browser = await chromium.launch({
    ...(process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : {}),
    headless: true,
  });

  const jobs = [
    { name: 'meta-ai-ban-wave-hero.webp', dir: IMG_DIR, width: 1600, height: 900, html: buildHeroHtml(false), format: 'webp' },
    { name: `${SLUG}-og-charts.jpg`, dir: OG_DIR, width: 1200, height: 630, html: buildHeroHtml(true), format: 'jpeg' },
    { name: 'meta-ai-appeal-loop.webp', dir: IMG_DIR, width: 1600, height: 900, html: buildAppealLoopHtml(), format: 'webp' },
    { name: 'meta-ban-reasons-chart.webp', dir: IMG_DIR, width: 1600, height: 900, html: buildReasonsChartHtml(), format: 'webp' },
    { name: 'meta-dec2026-surge-chart.webp', dir: IMG_DIR, width: 1600, height: 900, html: buildSurgeChartHtml(), format: 'webp' },
    { name: 'meta-ban-patterns-cascade-geo.webp', dir: IMG_DIR, width: 1600, height: 900, html: buildPatternsHtml(), format: 'webp' },
  ];

  try {
    for (const job of jobs) {
      const page = await browser.newPage({
        viewport: { width: job.width, height: job.height },
        deviceScaleFactor: 1,
      });
      await page.setContent(job.html, { waitUntil: 'networkidle' });
      await page.evaluate(() => document.fonts.ready);
      const pngBuf = await page.screenshot({ type: 'png' });
      await page.close();

      const outPath = path.join(job.dir, job.name);
      if (job.format === 'webp') {
        await sharp(pngBuf).webp({ quality: 92 }).toFile(outPath);
      } else {
        await sharp(pngBuf).jpeg({ quality: 92, mozjpeg: true }).toFile(outPath);
      }
      const stat = fs.statSync(outPath);
      console.log(`Rendered ${outPath} (${Math.round(stat.size / 1024)} KB)`);
    }
  } finally {
    await browser.close();
  }
}

renderAll().catch((err) => {
  console.error(err);
  process.exit(1);
});
