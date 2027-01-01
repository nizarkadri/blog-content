---
title: "They Couldn't Catch the Thieves, So They Searched Everyone's House: Inside Claude Desktop's Hidden Scanner"
seoTitle: "Claude Desktop's Hidden Scanner: What Umber Finch Checked"
date: 2026-12-27T20:00:00Z
slug: claude-desktop-umber-finch-secret-scanner
excerpt: "Anthropic shipped a hidden scanner called Umber Finch in Claude Desktop on Windows and macOS running 153 OS queries. The evidence, GDPR risk, and fallout."
tags: ['Claude Desktop', 'Umber Finch', 'Anthropic', 'AI Security', 'Privacy', 'GDPR']
coverImage: images/umber-finch-claude-bot-scan.gif
author: Nizar Kadri
readingTime: 9
featured: true
---

![Animated illustration of Claude Code on a laptop while a tiny Claude-faced robot peeks out to scan local TPM keys, Defender, port 7890, and env vars](../images/umber-finch-claude-bot-scan.gif)

## How a banned developer exposed Claude Desktop's hidden binary

Late on December 26, 2026, a Chinese tech commentator posting as [`@WildVariable01`](https://x.com/WildVariable01/status/2137028909870858703) published a breakdown of an encrypted binary buried inside Anthropic's **Claude Desktop** app. Within twenty-four hours, that single X post crossed **1.6 million views, 10,000 likes, 2,100 reposts, and 5,800 bookmarks**.

![Composite screenshot of @WildVariable01's viral 1.6 million view X post exposing Claude Desktop's Umber Finch device scanner alongside the LiteLoaderCC GitHub repository card](../images/tweet-wildvariable-root.webp)

This did not start in a corporate security lab. It started because a paying subscriber got burned. According to the [`LiteLoaderCC/LiteloaderCC`](https://github.com/LiteLoaderCC/LiteloaderCC) repository linked in the thread, the author's five-month Claude Ultra account froze mid-debug with an `organization is on hold` error on December 16. Appeals failed. A new Pro account they registered the next day lasted three days before getting banned without a refund.

Angry and curious about what triggered the ban, the developer built an open-source plugin loader for Claude Desktop and pulled the Electron client apart. On December 25, they captured a live post-login network response, extracted a server-issued decryption key, and unlocked an encrypted binary sitting inside the app's resources folder: **`resources/umber-finch.bin`**. By the next morning, the breakdown was everywhere on developer X.

When Anthropic's explanation arrived hours later, one thought stuck with me. It is easy to slip anything past users under the label of an "anti-abuse" or "device-integrity" check. Telling paying customers you ran an undisclosed scanner on their operating system to catch account resellers is like saying: **we can't catch the thieves, so we gave ourselves permission to search everyone's house secretly.**

Before getting into the geopolitical double standard, server-side engineering, market incentives, and the wider 2027 trust picture across [Part 2](/blog/glass-house-frontier-ai-blaming-china-encrypted-scanner) through [Part 5](/blog/what-happened-claude-desktop-umber-finch-turned-off-not-enough), we need to get the technical record straight. Half the viral quotes on X got key details wrong, and in AI security work, sloppy claims give vendors an easy excuse to brush off a real privacy violation.

---

## What is Claude Desktop's "Umber Finch" module?

The primary technical write-up lives in [`docs/device-check-umber-finch-conclusions.md`](https://github.com/LiteLoaderCC/LiteloaderCC/blob/main/docs/device-check-umber-finch-conclusions.md) (dated December 25, 2026), linked in [`@WildVariable01`'s continuation post](https://x.com/WildVariable01/status/2137029014665544057). To the researchers' credit, they were strict about separating verified facts from unknowns, even publishing same-day corrections after re-checking their offline trace.

In short: about 30 to 45 seconds after login, behind remote feature flag `4002574122`, Windows Claude Desktop build `20.3155.1` calls `POST /api/organizations/{org}/device_check_token`. Anthropic's server replies with a transient 670-byte `grant` whose first 32 bytes act as an AES-256-GCM key, unlocking one of four encrypted blocks inside `resources/umber-finch.bin` into a `61.7 KB` WebAssembly module (`program.wasm`). When run offline against Claude's native addon (`claude-native-binding.node`), that WebAssembly payload executed **153 native Windows queries** and sealed a **136-field report** into an `8,291`-byte encrypted blob readable only by Anthropic's server.

> **Want the full binary layout, AES-256-GCM container format, and call-by-call breakdown?** Read the standalone technical teardown: **[Inside Umber Finch: How Claude Desktop Decrypts and Runs Its 153-Query WASM Scanner →](/blog/inside-umber-finch-wasm-reverse-engineering-teardown)**

### What data did Umber Finch query on Windows?

Several high-engagement posts claimed Claude scanned "153 private directories" or logged every keystroke. Neither claim matches the published evidence.

The offline trace ran inside `node.exe` with placeholder outer inputs (`given`), which proves what `program.wasm` *queries* on Windows rather than the exact values uploaded in a live session. Across the 153 explicit native calls, the researchers also found **no calls reading chat contents or recording which keys you pressed**. Keyboard and mouse checks happen in the outer wrapper and count total events over a 5-second window to test whether a human is active.

Even with those caveats, look at what a desktop chat app queried on Windows:

- **Hardware & OS IDs:** Windows `MachineGuid`, `SQM MachineId`, Product ID, OS install date, hardware profile GUID, boot ID, TPM endorsement & storage root public keys (`PCP_EKPUB`, `PCP_SRKPUB`), persistent random ID (`d129`), and hardware key proof (`d39`).
- **Hardware & firmware:** CPU model, architecture, cores, and topology, RAM, GPU vendor, ID, and driver, disk model, motherboard, BIOS vendor and model, ACPI and SMBIOS firmware tables, displays, and audio devices.
- **Security posture:** Secure Boot, BitLocker, TPM (`Tbsi_GetDeviceInfo`), Windows Defender service, real-time, tamper, and signature state, Windows Security Center providers, third-party antivirus, code integrity, test-signing, Windows activation and KMS, Developer Mode, and Insider status.
- **Network & proxies:** Local NICs, IP table, listening TCP ports (`GetExtendedTcpTable`), DNS, proxy resolution, `hosts` overrides (Anthropic, Claude, Cloudflare, Sentry, Datadog, Statsig, Stripe), RDP and `sshd` status, plus domain and Azure AD join state.
- **Process, VM & hooks:** Loaded process DLLs, process command line (`NtQueryInformationProcess` class 60), memory signatures for Frida, MinHook, EasyHook, Detours, Sandboxie, Proxifier, and faketime, plus VMware, VirtualBox, QEMU, Parallels, Xen, AWS, GCP, and Azure checks.
- **User & session:** Local username, admin username, system environment variables, privileges and groups, remote session flag, uptime, idle bucket, lock screen, battery status, and 5-second keyboard and mouse counts.

Even the proxy checks were crude: the module tagged any local service listening on port `7890` as `clash` without checking the process name (a false positive we unpack in the [WASM teardown](/blog/inside-umber-finch-wasm-reverse-engineering-teardown) and [Part 3](/blog/anti-abuse-app-engineering-not-endpoint-inspection)).

Separate from `umber-finch`, the same disclosure cataloged telemetry inside **Claude Code CLI** (items 110–128), covering working directory paths, shell and terminal type, package manager, process CPU/RAM, Git branch, Git username, modified files, recent commits, and hashed remote URLs.

---

## Anthropic's official response and the GDPR / ePrivacy gap

Sixteen hours after the thread blew up, Anthropic engineer Addy Osmani (`@addyosmani`, Claude Code team) replied directly. His post passed **1.6 million views** and drew over **1,100 overwhelmingly critical replies**.

![Screenshot of Addy Osmani's official Anthropic reply on X with 1.6 million views stating Umber Finch was an anti-account-farm test that has been turned off](../images/tweet-addy-reply.webp)

> "This was a test on some Claude Desktop accounts to help us catch account farms and people who resell access to Claude, which is against our policy.
>
> It didn’t read your chats and we’ve turned off the test. We’ll share more about how it works if we decide to make this part of our abuse prevention."
> — [Addy Osmani (`@addyosmani`)](https://x.com/addyosmani/status/2137276318526148657)

Seven hours later, replying to a frustrated commenter, Osmani added a [second clarification](https://x.com/addyosmani/status/2137377593381032216):

> "I was not involved in the set of changes here being made, but did push for them to be turned off as soon as I learned about them today. I've asked that we hold a higher bar in the future. Genuinely care about developers having a good experience with us."

An engineer learning about an invasive test on a Sunday and pushing to shut it down deserves fair credit. Anthropic's institutional posture does not.

Look at his first reassurance: *"It didn't read your chats."* Nobody claimed `umber-finch` read chats. As [Jonas Lechner (`@ashenroads`)](https://x.com/ashenroads/status/2137360297509728683) pointed out, disabling usage stats did not stop it, and Anthropic's [Privacy Policy](https://www.anthropic.com/legal/privacy) disclosed none of those 153 system checks.

Then look at the last sentence: *"We'll share more about how it works if we decide to make this part of our abuse prevention."* Under [Article 5(3) of the EU ePrivacy Directive](https://eur-lex.europa.eu/eli/dir/2002/58/oj) and [GDPR Article 5](https://gdpr-info.eu/art-5-gdpr/), accessing non-essential information stored on a user's device requires **prior** informed consent and data minimization. You don't scan customer machines first and document it later if you decide to keep the feature. Even [Grok's widely shared reply in the thread](https://x.com/grok/status/2137194473046061265) flagged that exact ePrivacy and GDPR conflict.

![Screenshot of Grok's X reply analyzing Claude Desktop's Umber Finch device fingerprinting under EU ePrivacy Article 5(3) and GDPR data minimization rules](../images/tweet-grok-gdpr.webp)

### Does Claude Desktop ship Umber Finch on macOS too?

This was not confined to Windows. Earlier that morning, independent developers had already checked macOS: [Jacob Paterson (`@jcbpaterson`, 86.3K views)](https://x.com/jcbpaterson/status/2137182845290656096) verified at 5:44 AM that the module sits inside macOS Claude Desktop behind a remote flag. Hours after Osmani's reply, [`@WildVariable01` published a full 70-item macOS breakdown](https://x.com/WildVariable01/status/2137362224490410133) confirming macOS ships the **exact same `umber-finch` binary (identical SHA-256 hash)** plus Apple [DeviceCheck and App Attest](https://developer.apple.com/documentation/devicecheck), while [Lex (`@xw33bttv`)](https://x.com/xw33bttv/status/2137388787961610300) noted even KYC-verified customers in Anthropic's Cyber Defense Program had `umber-finch` packaged in their installs.

![Screenshot of Jacob Paterson's 86.3K-view X post confirming Umber Finch is present in macOS Claude Desktop behind a remote feature flag that requires no app update](../images/tweet-jcbpaterson-mac.webp)

`@WildVariable01` left five direct questions under Osmani's thread across [his first reply](https://x.com/WildVariable01/status/2137378250552906143) and [a Mac follow-up](https://x.com/WildVariable01/status/2137384728508445132): what percentage of users were tested, whether macOS was included, whether collected device data will be deleted, whether the module can still be flipped back on remotely without an update, and whether users will get advance notice next time. None of those five questions has been answered.

---

## Why "we turned off the test" broke developer trust

The top reply under Osmani's statement, from [Marcin Rodziewicz (`@codingcrisis`, 4,100+ likes and 116,000+ views)](https://x.com/codingcrisis/status/2137299075401990234), summed up why the apology backfired:

![Screenshot of Marcin Rodziewicz's viral 116.3K-view and 4.1K-like X reply comparing Anthropic's Umber Finch defense to the FBI bugging phones without authorization](../images/tweet-codingcrisis-fbi.webp)

Flipping a remote flag from `true` to `false` does nothing to restore confidence while the encrypted binary stays parked on your disk. When a vendor can dial profiling from `0` checks to `26` to `136` without a version bump or changelog entry, "turned off" only means "paused."

Once developers accept undisclosed OS scanning under an "anti-abuse" label, there is no clean line left to push back when the next remote flag asks for even more.

---

## Frequently asked questions about Claude Desktop's Umber Finch

### Did Claude Desktop's Umber Finch read my chats or log keystrokes?
No chat-reading or keystroke-logging calls were observed across the 153 explicit native Windows queries documented by [`LiteLoaderCC`](https://github.com/LiteLoaderCC/LiteloaderCC/blob/main/docs/device-check-umber-finch-conclusions.md). Keyboard and mouse checks happened in the outer wrapper as 5-second event counts only. However, the module did query sensitive OS posture including TPM public keys, BitLocker, Windows Defender, listening TCP ports, loaded DLLs, usernames, and environment variables.

### Is Umber Finch still installed on Windows and macOS after Anthropic turned off the test?
Yes. Flipping remote feature flag `4002574122` off stops the server from triggering the scan, but `resources/umber-finch.bin` remains inside shipped Windows and macOS builds until Anthropic releases an updated installer with the binary stripped out.

### Does disabling Claude usage telemetry stop Umber Finch?
No. Researchers and commenters verified that toggling off standard usage statistics did not prevent `umber-finch` from running when the remote gate was active for a first-party account.

### How is Umber Finch different from Claude Code CLI telemetry?
`umber-finch` is an encrypted WebAssembly device scanner bundled inside **Claude Desktop**. **Claude Code CLI** runs a separate telemetry surface (items 110–128 in `@WildVariable01`'s disclosure) covering working directory paths, shell/terminal details, and Git metadata, which you can restrict via environment variables (`CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`, `DISABLE_TELEMETRY=1`, `DO_NOT_TRACK=1`), covered in full in [Part 5](/blog/what-happened-claude-desktop-umber-finch-turned-off-not-enough).

---

Next up in **Part 2**, we step back from the binary to examine the double standard behind the outrage: Western frontier labs spent years warning the world against untrustworthy Chinese software while shipping an encrypted scanner of their own, backed by a four-layer technical advantage over every person at the keyboard.

**Continue reading:** [Part 2 — The Glass House of Frontier AI: Blaming China While Shipping an Encrypted Scanner →](/blog/glass-house-frontier-ai-blaming-china-encrypted-scanner)

---

## Primary Sources & References

- [Original viral thread by `@WildVariable01` (Dec 26, 2026)](https://x.com/WildVariable01/status/2137028909870858703)
- [Companion Teardown: Inside Umber Finch's 153-Query WASM Scanner](/blog/inside-umber-finch-wasm-reverse-engineering-teardown)
- [Rest of the Series: Part 2](/blog/glass-house-frontier-ai-blaming-china-encrypted-scanner) · [Part 3](/blog/anti-abuse-app-engineering-not-endpoint-inspection) · [Part 4](/blog/follow-the-margins-frontier-ai-anti-cheat-companies) · [Part 5](/blog/what-happened-claude-desktop-umber-finch-turned-off-not-enough)
- [LiteLoaderCC Repository](https://github.com/LiteLoaderCC/LiteloaderCC) & [Full Technical Analysis (`device-check-umber-finch-conclusions.md`)](https://github.com/LiteLoaderCC/LiteloaderCC/blob/main/docs/device-check-umber-finch-conclusions.md)
- [Addy Osmani Reply #1](https://x.com/addyosmani/status/2137276318526148657) & [Reply #2](https://x.com/addyosmani/status/2137377593381032216)
- [Marcin Rodziewicz (`@codingcrisis`) FBI Analogy](https://x.com/codingcrisis/status/2137299075401990234), [Jacob Paterson (`@jcbpaterson`) Mac Verification](https://x.com/jcbpaterson/status/2137182845290656096), & [Grok GDPR Analysis](https://x.com/grok/status/2137194473046061265)
- [EU ePrivacy Directive Art. 5(3)](https://eur-lex.europa.eu/eli/dir/2002/58/oj), [GDPR Art. 5](https://gdpr-info.eu/art-5-gdpr/), & [Anthropic Privacy Policy](https://www.anthropic.com/legal/privacy)
