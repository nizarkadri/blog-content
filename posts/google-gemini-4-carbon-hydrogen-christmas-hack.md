---
title: "The Christmas Heist at Google: Hackers Stole Gemini 4 Carbon and Hydrogen Code. Should You Panic?"
seoTitle: "Gemini 4 Code Stolen: What Google Has and Hasn't Confirmed"
date: 2026-12-29
slug: google-gemini-4-carbon-hydrogen-christmas-hack
excerpt: "On December 24 and 25, 2026, an attacker used one employee credential to copy code from Gemini 4 Hydrogen and Carbon. Here is what Google confirmed, what it still won't say about model weights, and what it means if you build on Gemini."
tags: ['Google', 'Gemini', 'AI Security', 'Cybersecurity', 'Data Breach', 'AI News']
coverImage: images/gemini-heist-hero.webp
author: Nizar Kadri
readingTime: 7
featured: true
---

![Two periodic table tiles for Hydrogen and Carbon, each stamped COPIED, representing the Gemini 4 Hydrogen and Gemini 4 Carbon code stolen from Google on December 24 and 25, 2026](../images/gemini-heist-hero.webp)

## While you were unwrapping presents, someone was unwrapping Gemini

Picture your own Christmas Eve. Laptop shut, work phone face down, the one week of the year when nobody stares at the dashboards too closely.

That is exactly when somebody logged in to Google.

On December 29, Google admitted that an attacker spent December 24 and 25 inside one of its cloud testing environments and left with copies of code from two of its newest AI models, **Gemini 4 Hydrogen** and **Gemini 4 Carbon**. There was no movie-plot exploit. By Google's own account, the way in was a weakness involving a single employee credential.

So is this the AI heist of the decade, or a scary headline with little behind it? Honestly, nobody outside Google knows yet, and that gap is the real story. Let's separate what is confirmed from what is still guesswork.

## What actually happened to Google on Christmas?

Everything official comes from two documents published the same day: a [short post on Google's blog](https://blog.google/innovation-and-ai/technology/safety-security/unauthorized-exfiltration-testing-environment/) signed by Heather Adkins, VP of Security Engineering, and Chris Betz, CISO of Google Cloud, and a [Form 8-K that Alphabet filed with the SEC](https://www.sec.gov/Archives/edgar/data/0001652044/000165204426000091/goog-20261224.htm).

![Screenshot of Google's official blog post titled Unauthorized exfiltration from a testing environment, published December 29, 2026 by Heather Adkins and Chris Betz](../images/gemini-heist-google-statement.webp)

Put together, they say:

- **When:** December 24 and 25, 2026.
- **Where:** a standalone cloud testing environment that hosts Gemini models.
- **How:** the attacker exploited a vulnerability involving an employee credential. Google has not said whether that means phishing, a leaked token, or something else.
- **What was taken:** copies of code from versions of Gemini 4 Hydrogen and Gemini 4 Carbon, which Google describes as two widely available models.
- **What happened next:** security teams cut off the attacker's access, and Google is working with law enforcement to identify who did it.

Google's post is labelled a one-minute read. For a break-in at one of the most heavily defended companies on earth, that brevity tells you how much is still being held back.

![Screenshots of X posts from BleepingComputer and The Hacker News on December 29, 2026 reporting that Google confirmed hackers stole Gemini 4 Hydrogen and Carbon code in a Christmas cyberattack](../images/gemini-heist-breaking-tweets.webp)

Within hours the story was all over X, through [BleepingComputer](https://x.com/BleepinComputer/status/2137927421022122245) and [The Hacker News](https://x.com/TheHackersNews/status/2137946821276397902), and the replies did what replies do. One of the first joked that the Grinch had moved on to source code.

## How did a brand-new model get stolen in under two months?

![Animated timeline of Gemini 4 in 2026: Carbon announced October 28, Carbon rollout November 10, Hydrogen released November 12, Helium arrives December 18, the intrusion on December 24 and 25, and Google's disclosure on December 29](../images/gemini-heist-timeline.gif)

Carbon is not a dusty legacy model. Google [announced it on October 28](https://x.com/Google/status/2115489522603466766) as its frontier model, with cybersecurity as a headline strength, and gave cyber defenders first access. The consumer rollout began on November 10, Hydrogen (the faster, cheaper sibling) followed on November 12, and Helium replaced Hydrogen on December 18, according to [9to5Google](https://9to5google.com/2026/12/29/google-intrusion-gemini-copied/) and [The Next Web](https://thenextweb.com/news/google-gemini-4-code-stolen-hydrogen-carbon-breach).

Fifty-seven days after Carbon's announcement, someone was copying its code. A model sold on its security skills getting burgled is an irony nobody on the internet has missed.

## What does Google say was NOT touched?

This is the part that matters if you use Gemini every day.

| Your question | Google's answer so far |
| --- | --- |
| Was customer or user data accessed? | No sign of it |
| Was training data accessed? | No sign of it |
| Were the models tampered with? | No sign of it |
| Was an insider involved? | No sign of it |
| Were other or unreleased models reached? | No indication |
| Are Google's products still running normally? | Yes |
| Do users need to do anything? | Nothing has been requested |

Notice the wording. "No sign" is not the same as "impossible". It is the careful language of an investigation that is still running.

## The one question Google won't answer: code or weights?

![Explainer graphic comparing what was affected in the Google Gemini breach: model code was copied and confirmed, model weights are unaddressed by Google, and customer data shows no sign of access](../images/gemini-heist-code-vs-weights.webp)

Think of a model's code as the recipe and its weights as the finished dish. The code shows how the thing is built and served. The weights are the billions of learned numbers that cost a fortune in compute to produce, and they are what actually answers your prompt.

Both official documents say "code". Neither mentions weights. Reuters asked for detail and, [by its own report](https://www.nbcnews.com/tech/tech-news/google-says-hacker-stole-code-two-gemini-ai-models-data-breach-rcna616960), got no response.

That silence is why security people are uneasy. Juan Andres Guerrero-Saade of SentinelOne told Reuters that if only the serving software was taken, he is not especially worried. Weights would be another matter. He called them "the crown jewels of the AI trade". As The Next Web points out, Google DeepMind has itself warned that anyone holding a model's weights can strip out most of its safeguards, which is an uncomfortable thought for a model as capable at cyber work as Carbon.

![Screenshots of X posts from CNBC's Deirdre Bosa and security researcher Matt Suiche reacting to the Google Gemini breach on December 29, 2026](../images/gemini-heist-reaction-tweets.webp)

CNBC's Deirdre Bosa put the whole problem [in one post](https://x.com/dee_bosa/status/2138079690808324205): code shows how the model was built, the weights are the model, and Google has not said which one left.

There is a calmer reading too. A person familiar with the incident told the Financial Times, as [relayed by ynet](https://www.ynetnews.com/business/article/b1xwl5wmxg), that rebuilding the models from the stolen code would be difficult.

## Who did it, and was AI involved?

Nobody has said. Google named no suspect and no country. The Financial Times reported that the FBI is investigating, while the FBI itself declined to comment to Reuters. Cynthia Kaiser, a former senior official in the FBI's cyber division, told the FT that states such as China or Russia would be the likeliest destination for stolen code. That is an informed opinion, not a finding.

Whether the attacker used AI tools is also unknown. And one coincidence is worth knowing about: French lab Mistral disclosed a security incident in its own testing environments two days earlier. Reuters could not establish any link.

## The rumor you should ignore (and the download you should avoid)

Posts are circulating that claim Carbon's weights have already appeared on torrent sites. I could not find Google or any credible outlet confirming it, so treat it as rumor.

More practically: do not go looking for "leaked Gemini" files. Fake leaks after a famous breach are one of the oldest ways to get malware onto curious people's machines.

## Did Wall Street care?

A little. Alphabet filed the incident under Item 1.05, the SEC's category for material cybersecurity incidents, but put no price on the damage. Its shares dipped nearly 2% during the day according to Reuters and closed down 1.6%, [per CNBC](https://www.cnbc.com/2026/12/29/google-says-attacker-stole-code-of-gemini-ai-models-in-cyber-breach.html), while CrowdStrike and Palo Alto Networks rose about 1.5%.

## So, should you panic if you build on Gemini?

No. But somebody already stole the code, so you may as well steal the lesson.

- **You don't need to rotate keys because of this.** Google reports no access to customer or user data and has not asked anyone to act. Keep an eye on the official post for updates.
- **Treat "testing" like production.** The most valuable thing Google owns was sitting in a test environment. If your staging setup holds real keys, real data or your model, it deserves real controls.
- **One credential should never be enough.** Passkeys or hardware keys, short-lived tokens and least-privilege access turn a stolen login into a dead end.
- **Watch the quiet days.** Attackers love holidays. Alert on unusually large downloads, especially when nobody is supposed to be working.
- **Expect phishing that rides the news.** "Your Gemini account was affected" emails are coming. Google has sent no such notice.

## Is this just the first one we heard about?

Experts told Reuters this is the first *disclosed* theft of AI technology from a major Silicon Valley company. The word "disclosed" is carrying a lot of weight there.

Isaac Evans of Semgrep suggested Google may simply be better at spotting leaks than its rivals. Security researcher Matt Suiche went further [on X](https://x.com/msuiche/status/2138131879207559419), arguing that a campaign has been running for months and that many AI and data companies have already been breached. That is his view, not an established fact. Still, Google's own post admits it keeps seeing attempts to access, distill or exfiltrate AI models, at Google and at other labs.

The most valuable file in tech used to be a database of passwords. Now it is a model, and this Christmas someone showed you can reach for one with a single login. Until Google answers the weights question, the honest verdict is this: confirmed break-in, unknown haul.

## Sources

- [Google: Unauthorized exfiltration from a testing environment](https://blog.google/innovation-and-ai/technology/safety-security/unauthorized-exfiltration-testing-environment/)
- [Alphabet Form 8-K, Item 1.05 (SEC)](https://www.sec.gov/Archives/edgar/data/0001652044/000165204426000091/goog-20261224.htm)
- [Reuters, via NBC News](https://www.nbcnews.com/tech/tech-news/google-says-hacker-stole-code-two-gemini-ai-models-data-breach-rcna616960) and [via ABC News](https://www.abc.net.au/news/2026-12-30/google-gemini-hack-stolen-code/107544416)
- [CNBC](https://www.cnbc.com/2026/12/29/google-says-attacker-stole-code-of-gemini-ai-models-in-cyber-breach.html), [CyberScoop](https://cyberscoop.com/google-sec-disclosure-gemini-4-carbon-hydrogen-code-theft-breach/), [The Next Web](https://thenextweb.com/news/google-gemini-4-code-stolen-hydrogen-carbon-breach), [9to5Google](https://9to5google.com/2026/12/29/google-intrusion-gemini-copied/)
- [ynet, summarizing the Financial Times](https://www.ynetnews.com/business/article/b1xwl5wmxg)
