#!/usr/bin/env python3
"""
Audited analysis of December 2026 Meta (Instagram + Facebook) ban wave Reddit dataset.
Separates unbiased /new census windows from targeted backfill/search pulls, separates
actual account hacks from Meta automated policy bans, and strictly audits location & gender cues.
"""
import csv
import datetime
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = SCRIPT_ROOT / "data" / "raw" if (SCRIPT_ROOT / "data" / "raw").exists() else Path(__file__).resolve().parent
OUT_DIR = SCRIPT_ROOT / "data" / "clean" if (SCRIPT_ROOT / "data" / "clean").exists() else BASE_DIR
DEC_START = datetime.datetime(2026, 12, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()
DEC_END = datetime.datetime(2027, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp()

DEDICATED_META_BAN_SUBS = {
    "InstagramDisabledBans",
    "FixMyInstagram",
    "facebookdisabledme",
    "MetaLawsuits",
    "restoremymeta",
    "instagramsuspended",
    "Recover_FB_IG_Account",
    "FacebookBannedMe",
    "BannedFromFacebook",
    "FilipinosBannedByMeta",
    "CanadiansBannedbyMeta",
    "BannedByMetaAI",
}

BAN_RELEVANCE_RE = re.compile(
    r"\b("
    r"ban(?:ned|ning|s)?|suspend(?:ed|ing|sion|s)?|disabl(?:ed|ing|ement)|"
    r"permanently disabled|account integrity|cse|csam|soc\b|"
    r"locked out|account locked|deactivat(?:ed|ion)|terminat(?:ed|ion)|"
    r"wrongfully|false(?:ly)? (?:ban|suspend|disabl|flag)|"
    r"appeal(?:ed|ing|s)?|video selfie|meta verified|small claims|legalshield|"
    r"attorney general|demand letter|reinstat(?:ed|ement)|unban(?:ned)?|"
    r"recovered my account|got my account back|community (?:guidelines|standards) violation"
    r")\b",
    re.I,
)

SPAM_RECOVERY_RE = re.compile(
    r"\b(dm me for recovery|whatsapp \+|telegram @|i can unban any account)\b", re.I
)

# Separate pure hacks from Meta automated policy bans
PURE_HACK_RE = re.compile(
    r"\b(got hacked|was hacked|been hacked|account hacked|hacker changed|someone hacked|hacked my (?:account|ig|insta|instagram|fb|facebook)|unauthorized login|someone logged into my)\b",
    re.I,
)
POLICY_BAN_RE = re.compile(
    r"\b(cse|csam|soc\b|child sexual|sexual exploitation|sexualization|account integrity|authenticity and identity|community (?:guidelines|standards)|permanently disabled|suspended|wrongfully (?:banned|disabled|suspended)|false(?:ly)? (?:banned|disabled|suspended|flagged)|ai (?:ban|moderation)|meta ai|cybersecurity violation|drugs|weapons|impersonation|fraud and deception|associated with another|linked account|device ban|ip ban|180 days)\b",
    re.I,
)


def parse_ts(record):
    if record.get("created_utc") is not None:
        try:
            return float(record["created_utc"])
        except Exception:
            pass
    for k in ("createdAt", "created"):
        v = record.get(k)
        if v:
            try:
                return datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
            except Exception:
                pass
    return 0.0


def load_all_posts():
    merged = {}

    def ingest(records, default_provider, default_tag):
        for r in records:
            pid = r.get("id")
            if not pid:
                continue
            ts = parse_ts(r)
            if not (DEC_START <= ts < DEC_END):
                continue
            sub = r.get("subreddit") or ""
            title = (r.get("title") or "").strip()
            body = (r.get("selfText") or r.get("text") or r.get("selftext") or "").strip()
            author = (r.get("author") or "[deleted]").strip()
            tag = r.get("source_tag") or default_tag
            iso = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).isoformat().replace("+00:00", "Z")
            num_comments = int(r.get("numComments") or r.get("comments") or 0)
            score = r.get("score") if r.get("score") is not None else r.get("upvotes")
            flair = (r.get("linkFlairText") or r.get("link_flair_text") or "").strip()

            if pid not in merged:
                merged[pid] = {
                    "id": pid,
                    "subreddit": sub,
                    "title": title,
                    "body": body,
                    "author": author,
                    "created_utc": ts,
                    "createdAt": iso,
                    "date": iso[:10],
                    "score": score,
                    "numComments": num_comments,
                    "flair": flair,
                    "url": r.get("url") or "",
                    "permalink": r.get("permalink") or "",
                    "hasImage": bool(r.get("imageUrls")),
                    "providers": {r.get("provider") or default_provider},
                    "source_tags": {tag},
                }
            else:
                m = merged[pid]
                if len(body) > len(m["body"]):
                    m["body"] = body
                if num_comments > m["numComments"]:
                    m["numComments"] = num_comments
                if flair and not m["flair"]:
                    m["flair"] = flair
                m["providers"].add(r.get("provider") or default_provider)
                m["source_tags"].add(tag)

    for fname, tag in [("raw_run1.json", "apify_run1"), ("raw_run2.json", "apify_run2")]:
        p = BASE_DIR / fname
        if p.exists():
            ingest(json.load(open(p)), "apify", tag)

    for fname in ("redditapis_posts.json", "redditapis_posts_early_dec.json"):
        rp = BASE_DIR / fname
        if rp.exists():
            ingest(json.load(open(rp)), "redditapis", fname.replace(".json", ""))

    return list(merged.values())


def is_ban_related(post):
    sub = post["subreddit"]
    txt = f"{post['title']}\n{post['body']}\n{post['flair']}"
    if SPAM_RECOVERY_RE.search(txt):
        return False
    if sub in DEDICATED_META_BAN_SUBS:
        return True
    return bool(BAN_RELEVANCE_RE.search(txt))


def classify_incident_type(post):
    txt = f"{post['title']}\n{post['body']}\n{post['flair']}"
    hacked = bool(PURE_HACK_RE.search(txt))
    policy = bool(POLICY_BAN_RE.search(txt))
    if hacked and not policy and post["subreddit"] not in ("InstagramDisabledBans", "FixMyInstagram"):
        return "Account Hack / Compromise (non-ban)"
    if hacked and policy:
        return "Hacked -> Triggered Meta Ban"
    return "Meta Automated / Policy Ban"


def classify_platform(sub, txt):
    low = txt.lower()
    has_ig = bool(re.search(r"\b(instagram|insta|ig\b|threads)\b", low))
    has_fb = bool(re.search(r"\b(facebook|fb\b|messenger)\b", low))
    sub_ig = sub in {"Instagram", "InstagramDisabledBans", "FixMyInstagram", "InstagramSupport", "instagramsuspended"}
    sub_fb = sub in {"facebook", "facebookdisabledme", "FacebookBannedMe", "BannedFromFacebook"}

    if (has_ig and has_fb) or (sub_ig and has_fb) or (sub_fb and has_ig):
        return "Both IG & FB (linked/cascade)"
    if has_ig or sub_ig:
        return "Instagram only"
    if has_fb or sub_fb:
        return "Facebook only"
    return "Meta (unspecified)"


REASON_PATTERNS = {
    "CSE / CSAM / SOC (Child Safety)": re.compile(r"\b(cse|csam|soc\b|child sexual|sexual exploitation|sexualization of children|exploitation and abuse|child safety|nudity)\b", re.I),
    "Account Integrity / Authenticity": re.compile(r"\b(account integrity|authenticity and identity|authentic identity|integrity ban|integrity violation|inauthentic)\b", re.I),
    "Community Guidelines / Standards (Generic)": re.compile(r"\b(community guidelines|community standards|terms of use|violat(?:ed|ing) (?:our |their )?(?:rules|guidelines|standards|policies))\b", re.I),
    "Linked Account / Device / IP Cascade": re.compile(r"\b(linked account|associated with another|connected to (?:an? )?(?:account|facebook|instagram)|device ban|ip ban|hardware ban|all (?:of )?my accounts|both my (?:ig|instagram|fb|facebook)|chain ban|domino)\b", re.I),
    "Spam / Automation / Third-Party Apps": re.compile(r"\b(spam|automation|third[- ]party|bot activity|follow/unfollow|automated behavior)\b", re.I),
    "Impersonation / Fraud / Deception": re.compile(r"\b(impersonat(?:ing|ion)|fraud and deception|pretending to be)\b", re.I),
    "Meta 'Cybersecurity' Policy Flag": re.compile(r"\b(cybersecurity)\b", re.I),
    "Account Hacked / Compromised": PURE_HACK_RE,
    "Drugs / Weapons / Dangerous Orgs": re.compile(r"\b(drugs?|weapons?|dangerous (?:individuals|organizations)|guns?|restricted goods)\b", re.I),
}

OUTCOME_PATTERNS = {
    "Video Selfie / ID Verification": re.compile(r"\b(video selfie|face scan|selfie verification|uploaded (?:my )?id|submit(?:ted)? (?:my )?id|photo id|government id|passport|driver'?s? license)\b", re.I),
    "Instant / Auto-Rejected (Perm Disabled)": re.compile(r"\b(instant(?:ly)? (?:reject|deni|disabl|ban)|permanently disabled|cannot request another review|can'?t request another review|rejected (?:within|in) (?:seconds|minutes)|minutes? later)\b", re.I),
    "Stuck in Review / Waiting": re.compile(r"\b(stuck (?:on|in)|pending review|waiting (?:for|on)|under review|submitted an appeal|still waiting|weeks? (?:with )?no response|180 days)\b", re.I),
    "Paid Meta Verified Support": re.compile(r"\b(meta verified|verified support|live chat|paid for verified)\b", re.I),
    "Legal Escalation (Small Claims / AG / LegalShield)": re.compile(r"\b(small claims|legalshield|legal shield|attorney general|state ag\b|demand letter|lawsuit|sued meta|sue meta|san mateo|arbitration)\b", re.I),
    "Regulatory (EU DSA / GDPR / OPC / OAIC / India Grievance)": re.compile(r"\b(dsa\b|gdpr|pipeda|opc\b|privacy commissioner|grievance officer|ico\b|oaic\b|ombudsman|data protection authority|procon|gac\b)\b", re.I),
    "Recovered / Reinstated": re.compile(r"\b(got (?:my |it |the account )?back|account (?:is )?back|reinstated|unbanned|recovered my|restored)\b", re.I),
    "Re-banned After Recovery": re.compile(r"\b(re-?banned|banned again|suspended again|disabled again)\b", re.I),
}

# --- HIGH-PRECISION SELF-DISCLOSED LOCATION ---
NOT_US_RE = re.compile(
    r"\b(outside (?:the )?(?:u\.?s\.?a?|united states)|not (?:in|from) (?:the )?(?:u\.?s\.?a?|united states)|non-?u\.?s\.?|not american|live outside the us|from outside the us|in (?:canada|uk|india|europe|eu|australia|philippines|germany|france|brazil|mexico|singapore|malaysia|ireland|netherlands|spain|italy|poland|sweden|norway|denmark|argentina|peru|ecuador))\b",
    re.I,
)
META_IRELAND_RE = re.compile(r"\b(meta(?: platforms)? ireland|ireland ltd|ireland limited|dublin.{0,25}meta|meta.{0,25}dublin|send.{0,25}ireland|letter to ireland|hq in ireland)\b", re.I)
META_CA_RE = re.compile(r"\b(meta.{0,40}(?:california|menlo park|san mateo)|(?:california|menlo park|san mateo).{0,35}(?:hq|headquarters|small claims|meta|court|registered agent|csc)|file in california|sue.{0,25}california)\b", re.I)
OTHER_PERSON_LOC_RE = re.compile(r"\b(someone in (?:the )?|people in (?:the )?|users in (?:the )?|if you(?:'re| are) in (?:the )?|if you live in (?:the )?|for (?:us|uk|eu|canadian|indian|australian) (?:users|citizens|residents))\b", re.I)

# Prefer strong self-identification or unambiguous local anchors
LOCATION_RULES = [
    ("United States", re.compile(
        r"\b(i(?:'m| am) (?:in|from) (?:the )?(?:us|usa|u\.s\.|u\.s\.a\.|united states|america)|"
        r"live in (?:the )?(?:us|usa|united states)|here in (?:the )?(?:us|usa|united states)|"
        r"u\.s\.a\.|\busa\b|united states|texas|florida|new york|nyc|illinois|chicago|"
        r"ohio|georgia|virginia|michigan|pennsylvania|arizona|colorado|north carolina|new jersey|"
        r"massachusetts|boston|seattle|los angeles|houston|dallas|atlanta|miami|minnesota|wisconsin|"
        r"indiana|tennessee|maryland|oregon|nevada|utah|connecticut|my state ag|my attorney general|"
        r"filed with (?:my |the )?(?:ag|attorney general|ftc|bbb)|i used legalshield|used legalshield|got legalshield|(?:i(?:'m| am)|live|here|from|based) in california|california resident|my state'?s? ag)\b", re.I)),
    ("India", re.compile(
        r"\b(i(?:'m| am) (?:in|from) india|from india|in india|indian citizen|mumbai|new delhi|delhi|bangalore|bengaluru|hyderabad|chennai|kolkata|pune|ahmedabad|jaipur|kerala|tamil nadu|grievance officer|consumer court|\bgac\b|rupees|\binr\b|\bindia\b)\b", re.I)),
    ("Canada", re.compile(
        r"\b(canada|canadian|ontario|toronto|vancouver|quebec|montreal|alberta|calgary|edmonton|british columbia|manitoba|nova scotia|ottawa|pipeda|privacy commissioner of canada)\b", re.I)),
    ("United Kingdom", re.compile(
        r"\b(united kingdom|u\.k\.|\buk\b|england|scotland|wales|northern ireland|london|manchester|birmingham|glasgow|edinburgh|uk gdpr)\b", re.I)),
    ("Australia", re.compile(
        r"\b(australia|australian|aussie|sydney|melbourne|brisbane|perth|adelaide|\boaic\b|\baccc\b)\b", re.I)),
    ("Philippines", re.compile(
        r"\b(philippines|filipino|filipina|pinoy|manila|cebu|davao|quezon city|metro manila|chain ban ph\b|from ph\b|in ph\b)\b", re.I)),
    ("Germany", re.compile(r"\b(germany|deutschland|berlin|munich|hamburg|frankfurt|from germany|in germany)\b", re.I)),
    ("France", re.compile(r"\b(france|paris|lyon|marseille|cnil|from france|in france)\b", re.I)),
    ("Netherlands", re.compile(r"\b(netherlands|holland|amsterdam|rotterdam|from the netherlands|in the netherlands)\b", re.I)),
    ("Italy", re.compile(r"\b(italy|italia|rome|milan|milano|from italy|in italy)\b", re.I)),
    ("Spain", re.compile(r"\b(spain|españa|espana|madrid|barcelona|from spain|in spain)\b", re.I)),
    ("Poland", re.compile(r"\b(poland|warsaw|krakow|from poland|in poland)\b", re.I)),
    ("Nordics (SE/NO/DK/FI)", re.compile(r"\b(sweden|stockholm|norway|oslo|denmark|copenhagen|finland|helsinki)\b", re.I)),
    ("Ireland", re.compile(r"\b(i(?:'m| am) (?:in|from) ireland|live in ireland|here in ireland|from ireland|in ireland|cork|galway)\b", re.I)),
    ("Other Europe / EU", re.compile(r"\b(i(?:'m| am) in (?:the )?(?:eu|europe)|from (?:the )?(?:eu|europe)|live in (?:the )?(?:eu|europe)|eu citizen|european union|greece|athens|belgium|brussels|austria|vienna|portugal|lisbon|romania|czech|prague|hungary|budapest|switzerland|zurich|croatia|bulgaria|slovakia|slovenia|serbia|ukraine|\beu\b)\b", re.I)),
    ("Mexico", re.compile(r"\b(mexico|méxico|cdmx|guadalajara|monterrey)\b", re.I)),
    ("Other Latin America", re.compile(r"\b(argentina|buenos aires|colombia|bogota|peru|perú|lima|chile|santiago|venezuela|ecuador|uruguay|costa rica|puerto rico)\b", re.I)),
    ("Brazil", re.compile(r"\b(brazil|brasil|sao paulo|são paulo|rio de janeiro|procon)\b", re.I)),
    ("Malaysia", re.compile(r"\b(malaysia|kuala lumpur|mcmc)\b", re.I)),
    ("Singapore", re.compile(r"\b(singapore|singaporean)\b", re.I)),
    ("Indonesia", re.compile(r"\b(indonesia|jakarta|bali)\b", re.I)),
    ("East Asia (JP/KR/TW/HK)", re.compile(r"\b(japan|tokyo|osaka|south korea|seoul|taiwan|taipei|hong kong)\b", re.I)),
    ("Pakistan / Bangladesh", re.compile(r"\b(pakistan|karachi|lahore|islamabad|bangladesh|dhaka)\b", re.I)),
    ("Middle East (UAE/SA/TR/IL/EG)", re.compile(r"\b(\buae\b|dubai|abu dhabi|saudi arabia|riyadh|turkey|istanbul|israel|tel aviv|egypt|cairo|qatar|kuwait|jordan|lebanon)\b", re.I)),
    ("Africa (NG/ZA/KE/etc.)", re.compile(r"\b(nigeria|lagos|south africa|johannesburg|cape town|kenya|nairobi|ghana|morocco)\b", re.I)),
    ("New Zealand", re.compile(r"\b(new zealand|auckland|wellington|kiwi)\b", re.I)),
]


def extract_locations(txt, sub=None):
    found = []
    if sub == "FilipinosBannedByMeta":
        found.append(("Philippines", "r/FilipinosBannedByMeta"))
    elif sub == "CanadiansBannedbyMeta":
        found.append(("Canada", "r/CanadiansBannedbyMeta"))

    # Strip Meta Ireland / Meta California HQ mentions before scanning
    clean = META_IRELAND_RE.sub(" ", txt)
    clean = META_CA_RE.sub(" ", clean)
    not_us = bool(NOT_US_RE.search(clean))

    for loc, pat in LOCATION_RULES:
        for m in pat.finditer(clean):
            # Check local 45-char context before match for "someone in X" / "if you're in X"
            prefix = clean[max(0, m.start() - 45):m.start()]
            if OTHER_PERSON_LOC_RE.search(prefix):
                continue
            if loc == "United States" and not_us:
                # Only allow US if the match itself is explicit self-location ("i'm in the us", "live in the us")
                if not re.match(r"^(i'?m|live|here|my |filed|i used)", m.group(0), re.I):
                    continue
            if loc not in [x[0] for x in found]:
                found.append((loc, m.group(0)))
            break
    return found


# --- FIXED STRICT AUTHOR SELF-DISCLOSED GENDER ---
# Separate patterns WITHOUT leading \b before punctuation/whitespace!
FEMALE_PHRASE_RE = re.compile(
    r"\b(?:i(?:'m| am) a (?:\d{2}[- ]?(?:year[- ]?old|yo) )?(?:woman|girl|female|mom|mother|mum|lady|wife|teen girl|high school girl|college girl)|"
    r"as a (?:\d{2}[- ]?(?:year[- ]?old|yo) )?(?:woman|female|mom|mother|mum|girl)|"
    r"i(?:'m| am) (?:a )?female\b)",
    re.I,
)
MALE_PHRASE_RE = re.compile(
    r"\b(?:i(?:'m| am) a (?:\d{2}[- ]?(?:year[- ]?old|yo) )?(?:man|guy|male|dad|father|husband|boy|teen boy|college guy)|"
    r"as a (?:\d{2}[- ]?(?:year[- ]?old|yo) )?(?:man|guy|male|dad|father)|"
    r"i(?:'m| am) (?:a )?male\b)",
    re.I,
)
# Age-gender tags like (24F), 25M, M19, F22, 16F — must NOT be preceded by $ or followed by ago/min/followers/etc.
AGE_F_RE = re.compile(r"(?<![A-Za-z0-9$/])(?:\(\s*([1-7]\d)\s*F\s*\)|([1-7]\d)F|F([1-7]\d))(?![A-Za-z0-9])")
AGE_M_RE = re.compile(r"(?<![A-Za-z0-9$/])(?:\(\s*([1-7]\d)\s*M\s*\)|([1-7]\d)M|M([1-7]\d))(?![A-Za-z0-9])")
AGE_M_UNIT_FOLLOW = re.compile(r"^\s*(?:ago|min|mins|minutes|followers|users|views|dollars|month|months|miles|meters|px|mb|gb)\b", re.I)
NONBINARY_RE = re.compile(r"\b(i(?:'m| am) (?:non-?binary|transgender|trans woman|trans man|enby)|as a (?:non-?binary|trans))\b", re.I)


def extract_gender(txt):
    m = NONBINARY_RE.search(txt)
    if m:
        return ("Non-binary / Trans", m.group(0))

    f_hit, m_hit = None, None
    mf = FEMALE_PHRASE_RE.search(txt)
    if mf:
        f_hit = mf.group(0)
    else:
        for am in AGE_F_RE.finditer(txt):
            # Exclude phone/model numbers or lowercase random strings (require uppercase F in age tag!)
            val = am.group(0)
            if val.upper() not in ("F15", "F16", "F18", "F22", "F35"):
                f_hit = val
                break

    mm = MALE_PHRASE_RE.search(txt)
    if mm:
        m_hit = mm.group(0)
    else:
        for am in AGE_M_RE.finditer(txt):
            tail = txt[am.end():am.end() + 20]
            if AGE_M_UNIT_FOLLOW.match(tail):
                continue
            # Also skip if it looks like "my bf 24M" or "17M gf" (context check)
            pre = txt[max(0, am.start() - 25):am.start()].lower()
            if re.search(r"\b(bf|boyfriend|husband|son|brother|dad|father|friend|gf|girlfriend)\s*$", pre):
                continue
            m_hit = am.group(0)
            break

    if f_hit and not m_hit:
        return ("Female", f_hit)
    if m_hit and not f_hit:
        return ("Male", m_hit)
    return (None, None)


COMMENT_SELF_BANNED_RE = re.compile(
    r"\b(me too|same here|same thing happened to me|happened to me|i got (?:banned|suspended|disabled)|"
    r"my account (?:got|was) (?:banned|suspended|disabled)|my (?:ig|insta|instagram|fb|facebook) (?:got|was) (?:banned|suspended|disabled)|"
    r"i was (?:banned|suspended|disabled)|mine got (?:banned|suspended|disabled)|i'?m (?:banned|suspended|disabled)|"
    r"lost my account|they disabled my|they suspended my|they banned my|got hit with (?:cse|integrity|a ban))\b",
    re.I,
)


def main():
    all_posts = load_all_posts()
    ban_posts = [p for p in all_posts if is_ban_related(p)]
    ban_post_ids = {p["id"] for p in ban_posts}

    # Separate pure hacks from Meta automated/policy bans
    inc_counts = Counter()
    policy_ban_posts = []
    for p in ban_posts:
        inc = classify_incident_type(p)
        p["incident_type"] = inc
        inc_counts[inc] += 1
        if inc != "Account Hack / Compromise (non-ban)":
            policy_ban_posts.append(p)

    all_comments = []
    for cfname in ("redditapis_comments.json", "redditapis_comments_early_dec.json"):
        cp = BASE_DIR / cfname
        if cp.exists():
            all_comments.extend(json.load(open(cp)))
    comments_by_id = {}
    for c in all_comments:
        cid = c.get("id")
        if not cid:
            continue
        ts = parse_ts(c)
        if ts and not (DEC_START <= ts < DEC_END):
            continue
        if c.get("post_id") in ban_post_ids or c.get("subreddit") in DEDICATED_META_BAN_SUBS:
            comments_by_id[cid] = c
    ban_comments = list(comments_by_id.values())

    print(f"=== OVERVIEW (Total Raw={len(all_posts):,}, Ban/Lockout={len(ban_posts):,}, Policy Bans={len(policy_ban_posts):,}, Comments={len(ban_comments):,}) ===")
    early_p = sum(1 for p in policy_ban_posts if p["date"] <= "2026-12-19")
    late_p = len(policy_ban_posts) - early_p
    print(f"  Dec 1-19 policy-ban posts: {early_p:,} | Dec 20-31 policy-ban posts: {late_p:,}")
    for k, v in inc_counts.most_common():
        print(f"  {k:40s}: {v:4d} ({v/len(ban_posts)*100:.1f}%)")

    print("\n=== PER-SUBREDDIT BREAKDOWN (Policy-Ban Posts, Dec 1-31) ===")
    by_sub = defaultdict(list)
    for p in policy_ban_posts:
        by_sub[p["subreddit"]].append(p)
    for sub, items in sorted(by_sub.items(), key=lambda kv: -len(kv[1])):
        dts = sorted(x["date"] for x in items)
        early_s = sum(1 for x in items if x["date"] <= "2026-12-19")
        uniq_a = len({x["author"] for x in items if x["author"] not in ("[deleted]", "AutoModerator", "")})
        print(f"  r/{sub:24s} | {len(items):4d} posts ({early_s:4d} Dec 1-19) | {uniq_a:4d} uniq authors | {dts[0]}..{dts[-1]}")

    print("\n=== FULL MONTH DAILY TABLE (Policy-Ban Posts, Dec 1-31) ===")
    print("Date       |  IDB |  FMI |   IG |   FB | IGSp | FBDs | Laws | Oth | TOTAL")
    print("-" * 74)
    for day in range(1, 32):
        d = f"2026-12-{day:02d}"
        dp = [p for p in policy_ban_posts if p["date"] == d]
        c = Counter(p["subreddit"] for p in dp)
        oth = len(dp) - sum(c[s] for s in ("InstagramDisabledBans", "FixMyInstagram", "Instagram", "facebook", "InstagramSupport", "facebookdisabledme", "MetaLawsuits"))
        print(f"{d} | {c['InstagramDisabledBans']:4d} | {c['FixMyInstagram']:4d} | {c['Instagram']:4d} | {c['facebook']:4d} | {c['InstagramSupport']:4d} | {c['facebookdisabledme']:4d} | {c['MetaLawsuits']:4d} | {oth:3d} | {len(dp):5d}")

    # Re-check unbiased r/facebook ban-wave share EXCLUDING pure hacks
    fb_unbiased = [p for p in all_posts if "unbiased_new_facebook" in p["source_tags"]]
    fb_policy = [p for p in fb_unbiased if is_ban_related(p) and classify_incident_type(p) != "Account Hack / Compromise (non-ban)"]
    fb_hack = [p for p in fb_unbiased if is_ban_related(p) and classify_incident_type(p) == "Account Hack / Compromise (non-ban)"]
    print(f"\n[UNBIASED r/facebook /new (N={len(fb_unbiased)}, Dec 1-31)]: Policy/AI bans={len(fb_policy)} ({len(fb_policy)/len(fb_unbiased)*100:.1f}%), Pure hacks={len(fb_hack)} ({len(fb_hack)/len(fb_unbiased)*100:.1f}%)")

    # Platform split on POLICY BAN posts
    print(f"\n=== PLATFORM AFFECTED (Policy/AI Ban Posts, N={len(policy_ban_posts)}) ===")
    plat_c = Counter()
    for p in policy_ban_posts:
        p["platform"] = classify_platform(p["subreddit"], f"{p['title']}\n{p['body']}")
        plat_c[p["platform"]] += 1
    for k, v in plat_c.most_common():
        print(f"  {k:34s}: {v:4d} ({v/len(policy_ban_posts)*100:.1f}%)")

    # Ban reasons on POLICY BAN posts
    print(f"\n=== CITED BAN REASONS (Policy/AI Ban Posts, N={len(policy_ban_posts)}) ===")
    named_n = 0
    rc_all, rc_ig, rc_fb, rc_both = Counter(), Counter(), Counter(), Counter()
    for p in policy_ban_posts:
        txt = f"{p['title']}\n{p['body']}\n{p['flair']}"
        ms = []
        for rn, pat in REASON_PATTERNS.items():
            if pat.search(txt):
                ms.append(rn)
                rc_all[rn] += 1
                if p["platform"] == "Instagram only":
                    rc_ig[rn] += 1
                elif p["platform"] == "Facebook only":
                    rc_fb[rn] += 1
                elif "Both" in p["platform"]:
                    rc_both[rn] += 1
        p["reasons"] = ms
        if ms:
            named_n += 1
    print(f"  Posts explicitly naming >=1 reason: {named_n}/{len(policy_ban_posts)} ({named_n/len(policy_ban_posts)*100:.1f}%)")
    for rn, cnt in rc_all.most_common():
        print(f"  {rn:42s}: {cnt:4d} ({cnt/len(policy_ban_posts)*100:4.1f}% all | {cnt/named_n*100:4.1f}% named) [IG={rc_ig[rn]}, Both={rc_both[rn]}, FB={rc_fb[rn]}]")

    # Outcomes & Account Types
    print(f"\n=== APPEAL, ESCALATION & RECOVERY SIGNALS (N={len(policy_ban_posts)}) ===")
    outcome_counts = {}
    for oname, pat in OUTCOME_PATTERNS.items():
        cnt = sum(1 for p in policy_ban_posts if pat.search(f"{p['title']}\n{p['body']}\n{p['flair']}"))
        outcome_counts[oname] = cnt
        print(f"  {oname:54s}: {cnt:4d} ({cnt/len(policy_ban_posts)*100:4.1f}%)")

    # Unbiased surge comparison (Dec 20-26 vs Dec 28-30) on unbiased /new windows
    print("\n=== UNBIASED DAILY SURGE CHECK (Complete /new Censuses Only) ===")
    r2 = json.load(open(BASE_DIR / "raw_run2.json"))
    for label, subset, w1_days, w2_days in [
        ("r/InstagramDisabledBans (/new)", [x for x in r2 if x.get("subreddit") == "InstagramDisabledBans"],
         [f"2026-12-{d:02d}" for d in range(20, 27)], ["2026-12-28", "2026-12-29", "2026-12-30"]),
        ("r/FixMyInstagram (/new)", [x for x in r2 if x.get("subreddit") == "FixMyInstagram"],
         [f"2026-12-{d:02d}" for d in range(11, 27)], ["2026-12-28", "2026-12-29", "2026-12-30"]),
        ("r/facebook policy bans (/new)", fb_policy,
         [f"2026-12-{d:02d}" for d in range(2, 28)], ["2026-12-29", "2026-12-30"]),
    ]:
        dc = Counter(datetime.datetime.fromtimestamp(parse_ts(x), datetime.timezone.utc).strftime("%Y-%m-%d") for x in subset)
        avg1 = sum(dc[d] for d in w1_days) / len(w1_days)
        avg2 = sum(dc[d] for d in w2_days) / len(w2_days)
        peak_d = max(w1_days + w2_days, key=lambda d: dc[d])
        print(f"  {label:34s}: Baseline avg={avg1:5.1f}/day -> Dec 28-30 avg={avg2:5.1f}/day ({(avg2/avg1-1)*100:+.0f}%) | Peak: {peak_d} ({dc[peak_d]} posts)")

    # Cross-posting overlap & Unbiased Full-Month Reddit Estimate
    policy_authors = {p["author"] for p in policy_ban_posts if p["author"] not in ("[deleted]", "AutoModerator", "")}
    self_banned_cmtrs = {
        c["author"] for c in ban_comments
        if c.get("author") not in ("[deleted]", "AutoModerator", "", None)
        and COMMENT_SELF_BANNED_RE.search(c.get("body") or "")
    }
    all_self_banned = policy_authors | self_banned_cmtrs

    # Measure empirical author overlap across subreddits
    sub_author_sets = defaultdict(set)
    for p in policy_ban_posts:
        if p["author"] not in ("[deleted]", "AutoModerator", ""):
            sub_author_sets[p["subreddit"]].add(p["author"])
    sum_sub_authors = sum(len(s) for s in sub_author_sets.values())
    dedup_ratio = len(policy_authors) / max(sum_sub_authors, 1)
    print(f"\n=== UNIQUE SELF-REPORTED BANNED USERS (DEC 2026, POLICY BANS) ===")
    print(f"  Verified unique policy-ban post authors:                {len(policy_authors):,}")
    print(f"  Additional unique commenters reporting own ban:         {len(self_banned_cmtrs - policy_authors):,}")
    print(f"  TOTAL verified unique self-reported banned Redditors:   {len(all_self_banned):,}")
    print(f"  Cross-subreddit author dedup ratio:                     {dedup_ratio:.3f} ({(1-dedup_ratio)*100:.1f}% post in >1 sub)")

    # Audited Location & Gender (per unique self-reported banned user)
    user_texts = defaultdict(list)
    for p in policy_ban_posts:
        a = p["author"]
        if a not in ("[deleted]", "AutoModerator", ""):
            user_texts[a].append((p["subreddit"], f"{p['title']}\n{p['body']}"))
    for c in ban_comments:
        a = c.get("author")
        if a and a in all_self_banned:
            user_texts[a].append((c.get("subreddit") or "", c.get("body") or ""))

    loc_users = defaultdict(set)
    loc_ev = defaultdict(list)
    users_with_loc = set()
    for author, entries in user_texts.items():
        found = {}
        for sub, txt in entries:
            for loc, cue in extract_locations(txt, sub):
                if loc not in found:
                    found[loc] = (cue, txt.replace("\n", " ")[:95])
        specific_eu = {"Germany", "France", "Spain", "Italy", "Netherlands", "Poland", "Ireland", "Nordics (SE/NO/DK/FI)"}
        if any(k in specific_eu for k in found) and "Other Europe / EU" in found:
            del found["Other Europe / EU"]
        if found:
            users_with_loc.add(author)
            for loc, ev in found.items():
                loc_users[loc].add(author)
                if len(loc_ev[loc]) < 3:
                    loc_ev[loc].append((author, ev[0], ev[1]))

    print(f"\n=== AUDITED SELF-DISCLOSED LOCATION (N={len(user_texts):,} unique users) ===")
    print(f"  Users with verified location cue: {len(users_with_loc):,} / {len(user_texts):,} ({len(users_with_loc)/len(user_texts)*100:.1f}%)")
    for loc, uset in sorted(loc_users.items(), key=lambda kv: -len(kv[1])):
        print(f"  {loc:30s}: {len(uset):4d} ({len(uset)/len(users_with_loc)*100:5.1f}% of disclosed)")
    print("\n  -- Audited Location Spot-Check (United States, India, UK, Ireland, Philippines) --")
    for loc in ["United States", "India", "United Kingdom", "Ireland", "Philippines"]:
        print(f"  [{loc}] ({len(loc_users[loc])} users)")
        for a, cue, snip in loc_ev[loc][:3]:
            print(f"    u/{a} | cue='{cue}' | {snip}")

    gender_users = defaultdict(set)
    gender_ev = defaultdict(list)
    for author, entries in user_texts.items():
        for _, txt in entries:
            g, cue = extract_gender(txt)
            if g:
                gender_users[g].add(author)
                gender_ev[g].append((author, cue, txt.replace("\n", " ")[:100]))
                break

    tot_g = sum(len(s) for s in gender_users.values())
    print(f"\n=== AUDITED STRICT SELF-DISCLOSED GENDER (N={len(user_texts):,} unique users) ===")
    print(f"  Users explicitly disclosing gender: {tot_g} / {len(user_texts):,} ({tot_g/len(user_texts)*100:.2f}%)")
    for g, uset in sorted(gender_users.items(), key=lambda kv: -len(kv[1])):
        print(f"  {g:24s}: {len(uset):3d} ({len(uset)/max(tot_g,1)*100:5.1f}% of disclosed)")
        for a, cue, snip in gender_ev[g][:8]:
            print(f"    -> u/{a} | cue='{cue}' | {snip}")

    # Top 10 highest-engagement Dec 2026 threads
    print("\n=== TOP 12 MOST-DISCUSSED DEC 2026 META BAN THREADS ===")
    for p in sorted(policy_ban_posts, key=lambda x: -x["numComments"])[:12]:
        print(f"  [{p['date']}] r/{p['subreddit']} ({p['numComments']} cmts, score={p['score']}): {p['title'][:90]}")

    eu_set = {"Germany", "France", "Spain", "Italy", "Netherlands", "Poland", "Ireland", "Nordics (SE/NO/DK/FI)", "Other Europe / EU"}
    sea_set = {"Philippines", "Malaysia", "Singapore", "Indonesia"}
    latam_set = {"Mexico", "Brazil", "Other Latin America"}
    regions_disclosed = {
        "India": len(loc_users["India"]),
        "United States": len(loc_users["United States"]),
        "Europe / EU (excl. UK)": len(set().union(*(loc_users[k] for k in eu_set))),
        "Canada": len(loc_users["Canada"]),
        "Southeast Asia": len(set().union(*(loc_users[k] for k in sea_set))),
        "Latin America": len(set().union(*(loc_users[k] for k in latam_set))),
        "Australia": len(loc_users["Australia"]),
        "United Kingdom": len(loc_users["United Kingdom"]),
        "Middle East": len(loc_users["Middle East (UAE/SA/TR/IL/EG)"]),
        "East Asia": len(loc_users["East Asia (JP/KR/TW/HK)"]),
        "Pakistan / Bangladesh": len(loc_users["Pakistan / Bangladesh"]),
        "Africa": len(loc_users["Africa (NG/ZA/KE/etc.)"]),
        "New Zealand": len(loc_users["New Zealand"]),
    }

    daily_counts = {}
    for day in range(1, 32):
        d = f"2026-12-{day:02d}"
        dp = [p for p in policy_ban_posts if p["date"] == d]
        c = Counter(p["subreddit"] for p in dp)
        daily_counts[d] = {"total": len(dp), "by_subreddit": dict(c)}

    # Save audited summary JSON for later interactive visuals!
    summary = {
        "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "totals": {
            "raw_dec2026_posts_deduped": len(all_posts),
            "filtered_ban_and_hack_posts": len(ban_posts),
            "policy_ban_posts": len(policy_ban_posts),
            "pure_hack_posts_excluded": inc_counts["Account Hack / Compromise (non-ban)"],
            "comments_collected": len(ban_comments),
            "unique_policy_ban_post_authors": len(policy_authors),
            "additional_self_banned_commenters": len(self_banned_cmtrs - policy_authors),
            "total_verified_unique_banned_users": len(all_self_banned),
        },
        "subreddit_counts": {k: len(v) for k, v in sorted(by_sub.items(), key=lambda kv: -len(kv[1]))},
        "daily_counts": daily_counts,
        "platforms": dict(plat_c),
        "reasons": dict(rc_all),
        "outcomes": outcome_counts,
        "locations_disclosed": {k: len(v) for k, v in sorted(loc_users.items(), key=lambda kv: -len(kv[1]))},
        "regions_disclosed": regions_disclosed,
        "locations_total_disclosed_users": len(users_with_loc),
        "gender_disclosed": {k: len(v) for k, v in gender_users.items()},
        "gender_total_disclosed_users": tot_g,
    }
    with open(OUT_DIR / "audited_summary_dec2026.json", "w") as f:
        json.dump(summary, f, indent=2)

    # Overwrite clean CSV/JSON with incident_type included
    with open(OUT_DIR / "meta_bans_dec2026_clean.csv", "w", newline="", encoding="utf-8") as f:
        fields = [
            "id", "date", "createdAt", "subreddit", "platform", "incident_type", "author", "title", "flair",
            "score", "numComments", "reasons", "disclosed_locations", "disclosed_gender", "url"
        ]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for p in sorted(policy_ban_posts, key=lambda x: x["created_utc"], reverse=True):
            locs = [x[0] for x in extract_locations(f"{p['title']}\n{p['body']}", p["subreddit"])]
            g, _ = extract_gender(f"{p['title']}\n{p['body']}")
            w.writerow({
                "id": p["id"],
                "date": p["date"],
                "createdAt": p["createdAt"],
                "subreddit": p["subreddit"],
                "platform": p["platform"],
                "incident_type": p["incident_type"],
                "author": p["author"],
                "title": p["title"],
                "flair": p["flair"],
                "score": p["score"],
                "numComments": p["numComments"],
                "reasons": "; ".join(p.get("reasons", [])),
                "disclosed_locations": "; ".join(locs),
                "disclosed_gender": g or "",
                "url": p["url"],
            })
    print(f"\nUpdated audited summary & clean CSV in {OUT_DIR}")


if __name__ == "__main__":
    main()
