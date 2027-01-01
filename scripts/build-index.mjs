import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const ROOT = path.resolve(__dirname, '..');
const POSTS_DIR = path.join(ROOT, 'posts');
const INDEX_PATH = path.join(ROOT, 'index.json');
const SLUG_RE = /^[a-z0-9-]+$/;
const SEO_TITLE_MAX = 60; // Google usually cuts search titles off around here

function parseYamlScalar(raw) {
  const s = raw.trim();
  if (!s) return '';
  if ((s.startsWith('"') && s.endsWith('"')) || (s.startsWith("'") && s.endsWith("'"))) {
    const quote = s[0];
    const inner = s.slice(1, -1);
    if (quote === '"') {
      return inner.replace(/\\(["\\ntr])/g, (_, ch) => {
        if (ch === 'n') return '\n';
        if (ch === 't') return '\t';
        if (ch === 'r') return '\r';
        return ch;
      });
    }
    return inner.replace(/''/g, "'");
  }
  if (s === 'true') return true;
  if (s === 'false') return false;
  if (/^-?\d+(\.\d+)?$/.test(s)) return Number(s);
  if (/^\d{4}-\d{2}-\d{2}(T.*)?$/.test(s)) {
    const parsed = new Date(s);
    if (!Number.isNaN(parsed.getTime())) return parsed.toISOString();
  }
  return s;
}

function parseInlineArray(raw) {
  const inner = raw.trim().slice(1, -1).trim();
  if (!inner) return [];
  const items = [];
  let current = '';
  let quote = null;
  for (let i = 0; i < inner.length; i += 1) {
    const ch = inner[i];
    if (quote) {
      if (ch === '\\' && quote === '"' && i + 1 < inner.length) {
        current += ch + inner[i + 1];
        i += 1;
        continue;
      }
      if (ch === quote) {
        if (quote === "'" && inner[i + 1] === "'") {
          current += "''";
          i += 1;
          continue;
        }
        quote = null;
      }
      current += ch;
    } else if (ch === '"' || ch === "'") {
      quote = ch;
      current += ch;
    } else if (ch === ',') {
      items.push(String(parseYamlScalar(current)));
      current = '';
    } else {
      current += ch;
    }
  }
  if (current.trim().length > 0) {
    items.push(String(parseYamlScalar(current)));
  }
  return items.filter(Boolean);
}

function parseFrontmatter(raw, fileName) {
  const match = /^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/.exec(raw);
  if (!match) {
    throw new Error(`${fileName}: missing YAML frontmatter block`);
  }

  const data = {};
  const lines = match[1].split(/\r?\n/);
  let activeArrayKey = null;

  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) continue;

    if (activeArrayKey && /^\s*-\s+/.test(line)) {
      const itemRaw = line.replace(/^\s*-\s+/, '');
      data[activeArrayKey].push(String(parseYamlScalar(itemRaw)));
      continue;
    }

    activeArrayKey = null;
    const sepIndex = line.indexOf(':');
    if (sepIndex <= 0) {
      throw new Error(`${fileName}: invalid frontmatter line "${line}"`);
    }

    const key = line.slice(0, sepIndex).trim();
    const rawVal = line.slice(sepIndex + 1).trim();
    if (!rawVal) {
      data[key] = [];
      activeArrayKey = key;
      continue;
    }
    if (rawVal.startsWith('[') && rawVal.endsWith(']')) {
      data[key] = parseInlineArray(rawVal);
      continue;
    }
    data[key] = parseYamlScalar(rawVal);
  }

  const content = raw.slice(match[0].length);
  return { data, content };
}

function normalizeImageRef(rawRef, contextLabel) {
  if (!rawRef) return undefined;
  const trimmed = String(rawRef).trim();
  if (!trimmed) return undefined;
  if (/^https?:\/\//i.test(trimmed)) return trimmed;

  const stripped = trimmed.replace(/\\/g, '/').replace(/^(\.\.\/|\.\/|\/)+/, '');
  let normalized;
  if (stripped.startsWith('images/blog/')) {
    normalized = `images/${stripped.slice('images/blog/'.length)}`;
  } else if (stripped.startsWith('images/')) {
    normalized = stripped;
  } else {
    throw new Error(`${contextLabel}: image path "${trimmed}" must live under images/ or be an http(s) URL`);
  }

  const diskPath = path.join(ROOT, normalized);
  if (!fs.existsSync(diskPath)) {
    throw new Error(`${contextLabel}: referenced image not found on disk: ${normalized}`);
  }
  return normalized;
}

function validateInlineImages(content, fileName) {
  const withoutCodeBlocks = content.replace(/```[\s\S]*?```/g, '');
  const imgRegex = /!\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g;
  let match;
  while ((match = imgRegex.exec(withoutCodeBlocks)) !== null) {
    normalizeImageRef(match[1], `${fileName} inline image`);
  }
}

function buildIndex() {
  if (!fs.existsSync(POSTS_DIR)) {
    throw new Error(`Posts directory not found: ${POSTS_DIR}`);
  }

  const files = fs
    .readdirSync(POSTS_DIR)
    .filter((f) => f.endsWith('.md'))
    .sort((a, b) => a.localeCompare(b));

  const seenSlugs = new Set();
  const seenSeoTitles = new Map();
  const posts = files.map((fileName) => {
    const fileSlug = fileName.replace(/\.md$/, '');
    const raw = fs.readFileSync(path.join(POSTS_DIR, fileName), 'utf8');
    const { data, content } = parseFrontmatter(raw, fileName);

    const slug = String(data.slug ?? fileSlug).trim();
    if (!SLUG_RE.test(slug)) {
      throw new Error(`${fileName}: invalid slug "${slug}" (must match /^[a-z0-9-]+$/)`);
    }
    if (slug !== fileSlug) {
      throw new Error(`${fileName}: frontmatter slug "${slug}" must match filename "${fileSlug}.md"`);
    }
    if (seenSlugs.has(slug)) {
      throw new Error(`Duplicate post slug detected: ${slug}`);
    }
    seenSlugs.add(slug);

    const title = String(data.title ?? '').trim();
    const excerpt = String(data.excerpt ?? '').trim();
    if (!title) throw new Error(`${fileName}: missing required "title"`);
    if (!excerpt) throw new Error(`${fileName}: missing required "excerpt"`);

    // Every post needs its own search title. See "Search titles" in README.md.
    const seoTitle = String(data.seoTitle ?? '').trim();
    if (!seoTitle) {
      throw new Error(`${fileName}: missing required "seoTitle" (the title Google shows, see "Search titles" in README.md)`);
    }
    if (seoTitle.length > SEO_TITLE_MAX) {
      throw new Error(`${fileName}: "seoTitle" has ${seoTitle.length} characters, the limit is ${SEO_TITLE_MAX}`);
    }
    const sameSeoTitle = seenSeoTitles.get(seoTitle.toLowerCase());
    if (sameSeoTitle) throw new Error(`${fileName}: "seoTitle" is already used by ${sameSeoTitle}`);
    seenSeoTitles.set(seoTitle.toLowerCase(), fileName);

    const parsedDate = data.date ? new Date(String(data.date)) : null;
    if (!parsedDate || Number.isNaN(parsedDate.getTime())) {
      throw new Error(`${fileName}: invalid or missing "date"`);
    }

    const coverImage = normalizeImageRef(data.coverImage, `${fileName} coverImage`);
    validateInlineImages(content, fileName);

    const staticOgRel = `images/og/${slug}.jpg`;
    let ogImage;
    if (fs.existsSync(path.join(ROOT, staticOgRel))) {
      ogImage = staticOgRel;
    } else if (coverImage && /\.(jpe?g|png)$/i.test(coverImage)) {
      ogImage = coverImage;
    }

    const wordCount = content.trim().split(/\s+/).filter(Boolean).length;
    const readingTime =
      typeof data.readingTime === 'number' && data.readingTime >= 1
        ? Math.round(data.readingTime)
        : Math.max(1, Math.round(wordCount / 200));

    return {
      slug,
      path: `posts/${fileName}`,
      title,
      excerpt,
      date: parsedDate.toISOString(),
      tags: Array.isArray(data.tags) ? data.tags.map(String) : [],
      ...(coverImage ? { coverImage } : {}),
      ...(ogImage ? { ogImage } : {}),
      author: String(data.author ?? 'Nizar Kadri'),
      readingTime,
      featured: Boolean(data.featured),
      wordCount,
    };
  });

  posts.sort(
    (a, b) =>
      Number(b.featured) - Number(a.featured) ||
      +new Date(b.date) - +new Date(a.date) ||
      a.slug.localeCompare(b.slug)
  );

  const blogIndexOg = 'images/og/blog-index.jpg';
  const index = {
    version: 1,
    ...(fs.existsSync(path.join(ROOT, blogIndexOg)) ? { blogIndexOgImage: blogIndexOg } : {}),
    posts,
  };

  return `${JSON.stringify(index, null, 2)}\n`;
}

const nextJson = buildIndex();
const checkOnly = process.argv.includes('--check');

if (checkOnly) {
  const existing = fs.existsSync(INDEX_PATH) ? fs.readFileSync(INDEX_PATH, 'utf8') : '';
  if (existing !== nextJson) {
    console.error('index.json is out of date. Run: node scripts/build-index.mjs');
    process.exit(1);
  }
  console.log('index.json is up to date.');
} else {
  fs.writeFileSync(INDEX_PATH, nextJson, 'utf8');
  const parsed = JSON.parse(nextJson);
  console.log(`Generated index.json with ${parsed.posts.length} posts.`);
}
