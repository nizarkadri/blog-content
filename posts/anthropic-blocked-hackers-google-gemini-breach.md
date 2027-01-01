---
title: "Hackers Hit Google and Anthropic in the Same Week. Only One Got Robbed."
seoTitle: "Anthropic Hack Attempt: What Reuters Says Was Blocked"
date: 2026-12-30T18:00:00Z
slug: anthropic-blocked-hackers-google-gemini-breach
excerpt: "A day after Google admitted losing Gemini 4 code, Reuters reported that Anthropic blocked similar break-in attempts. Here is what that claim rests on, what Anthropic has published about its defenses, and why I'm not handing out a trophy yet."
tags: ['Anthropic', 'Google', 'Gemini', 'AI Security', 'Cybersecurity', 'AI News']
coverImage: images/anthropic-held-story.gif
author: Nizar Kadri
readingTime: 5
featured: true
---

![Animation of two vaults: an intruder opens the Google vault with one employee credential and leaves with Gemini 4 code, while a second intruder bounces off the Anthropic vault](../images/anthropic-held-story.gif)

## Same week, same kind of attack, a very different ending

If you read [yesterday's post](/blog/google-gemini-4-carbon-hydrogen-christmas-hack), you know how Google's Christmas went. One employee credential, one testing environment, and copies of Gemini 4 Hydrogen and Carbon code went out the door.

A day later the story got a second half. According to Reuters, somebody tried something similar on Anthropic and came away with nothing.

So did Anthropic simply build better locks? Maybe. The honest answer is more awkward than the headline, and more useful.

## What do we actually know about the attempts on Anthropic?

Less than you'd hope. Everything traces back to one Reuters exclusive from December 30, built on a single person familiar with the matter:

- Anthropic detected and blocked break-in attempts similar to the one Google disclosed, around the same time.
- Its review found no impact on source code, customer or employee data, models or model weights, and no sign that anything was stolen.
- Anthropic has said nothing in public. No blog post, no filing, no word on how the attempts were spotted.
- Reuters could not establish whether the same attacker was behind both. OpenAI, Meta and SpaceX did not answer its questions, and the FBI declined to comment.

That's the whole file. One unnamed source and zero technical detail.

## Is someone working through the whole list of AI labs?

It looks that way, though nobody has proven it. Google's own disclosure said it keeps seeing attempts to access, distill or exfiltrate model code at Google and at other AI companies. It named none of them.

Then there's Mistral. Around Christmas the French lab emailed some users of its Vibe coding tool to say an outsider had reached sandboxes created on November 3 and 4. Mistral says it shut the access down within hours, but it can't say exactly what was copied and hasn't explained how the intruder got in.

![Three cards comparing December 2026 AI lab incidents: Mistral sandboxes accessed, Google Gemini 4 code copied, Anthropic attempts reportedly blocked](../images/anthropic-held-hero.webp)

| Lab | What happened | What was taken | Who says so |
| --- | --- | --- | --- |
| Mistral | Intruder reached some Vibe coding sandboxes | Unknown. Customer code and secrets may have been exposed | Mistral, by email and statement |
| Google | Intruder reached a standalone testing environment | Copies of Gemini 4 Hydrogen and Carbon code | Google, in a blog post and an SEC filing |
| Anthropic | Break-in attempts detected and blocked | Nothing, reportedly | One unnamed source, via Reuters |

These aren't identical cases. Mistral's incident is about customer data, not its own models, and no one has linked the three. Still, look at where both confirmed break-ins landed: a sandbox and a testing environment. Not the vault, but the room next to it.

## So what did Anthropic do differently?

Nobody outside the company knows, and that's the part most headlines skip.

What we do have is what Anthropic published long before this week. In [May 2025](https://www.anthropic.com/news/activating-asl3-protections) it described more than 100 security controls around its model weights. Three are worth knowing by name:

- **Two-party authorization.** No single person can pull the weights. A second person has to approve.
- **Binary allowlisting.** Only approved software runs on company machines.
- **Egress bandwidth limits.** Model weights are enormous files, so outbound traffic from the systems that hold them is capped. Try to move something that big and you trip the alarm.

Set that beside Google, where one employee credential was enough, and you can see why people are impressed. Two caveats, though. Nobody has said these controls are what stopped the attempts. And the same post says the standard is built for sophisticated non-state attackers, with most nation-state attacks out of scope. Who was behind this? Nobody has shown that either.

## Before anyone hands out a trophy

Three things keep me from calling it a win.

**"We found nothing" is not "nothing happened."** You can only block what you notice. Google also had no public problem until December 29.

**Google put its name on it.** It filed with the SEC and published a post signed by two security chiefs. Anthropic's good news arrived through an anonymous source. I'd trust it more with a signature.

**It was a rough week for Anthropic's own record.** While it was reportedly keeping intruders away from its weights, it was also pulling a hidden module out of Claude Desktop that had been inspecting its customers' computers. I covered that in [the Umber Finch post](/blog/claude-desktop-umber-finch-secret-scanner). Anthropic called it a fraud-prevention test and removed it on December 28. Keeping attackers out and earning trust turn out to be different skills.

## What should you take from this?

- **Guard the room next to the vault.** Both confirmed break-ins hit test or sandbox environments. If your staging setup holds real keys or real customer code, treat it like production.
- **Make big exits noisy.** You don't need 100 controls to copy the best one. Alert on unusually large outbound transfers, and require a second person for exporting a database, a model or a signing key.
- **Read "nothing was taken" as a claim.** It becomes a fact when a company says it on the record.

This week's scoreboard reads Google 0, Anthropic 1. I'd wait for someone at Anthropic to sign their name under that score before framing it.

## Sources

- [Reuters exclusive, as carried by Investing.com](https://ph.investing.com/news/stock-market-news/anthropic-foiled-hack-attempts-similar-to-google-breach--report-2771714)
- [Google: Unauthorized exfiltration from a testing environment](https://blog.google/innovation-and-ai/technology/safety-security/unauthorized-exfiltration-testing-environment/)
- [CNBC: Google says the Gemini hack was material. It hasn't said why](https://www.cnbc.com/2026/12/30/google-says-the-gemini-hack-was-material-it-hasnt-said-why.html)
- [The Hacker News on the Mistral Vibe sandbox intrusion](https://thehackernews.com/2026/12/intruder-breached-mistral-ais-vibe.html)
- [Anthropic: Activating AI Safety Level 3 protections](https://www.anthropic.com/news/activating-asl3-protections)
- [Gizmodo on the Claude Desktop module](https://gizmodo.com/anthropic-pulls-hidden-spyware-module-from-claude-desktop-after-backlash-2000857174)
