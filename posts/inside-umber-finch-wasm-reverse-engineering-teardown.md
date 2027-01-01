---
title: "Inside Umber Finch: How Claude Desktop Decrypts and Runs Its 153-Query WASM Scanner"
seoTitle: "Umber Finch Teardown: Claude Desktop's WASM Scanner Decoded"
date: 2026-12-27T19:30:00Z
slug: inside-umber-finch-wasm-reverse-engineering-teardown
excerpt: "Technical teardown of Claude Desktop 20.3155.1's encrypted Umber Finch module: 4-block AES-256-GCM container, 61.7 KB WASM payload, and 153 Windows queries."
tags: ['Claude Desktop', 'Umber Finch', 'Reverse Engineering', 'WebAssembly', 'AI Security', 'Cryptography']
coverImage: images/umber-finch-wasm-teardown-hero.webp
author: Nizar Kadri
readingTime: 10
featured: false
---

![Illustration of Claude Desktop's four-block AES-256-GCM Umber Finch container with the second block slid open to reveal the 61.7 KB WebAssembly scanner](../images/umber-finch-wasm-teardown-hero.webp)

## Why static analysis missed Claude Desktop's `umber-finch.bin`

When developers first inspected Claude Desktop's `app.asar` bundle on Windows `19.39161.4`, they could see the outer wrapper and a mysterious binary sitting at `resources/umber-finch.bin`, but nobody could read what lived inside it.

The reason was deliberate: the decryption key is not compiled into the desktop binary and is never written to disk. Until a researcher behind [`LiteLoaderCC`](https://github.com/LiteLoaderCC/LiteloaderCC) wrapped Electron's main-process `net.request` pipeline with a custom `network-inspector` plugin on December 25, 2026 and captured a live first-party (`1p`) login response on Windows build **`20.3155.1`**, the inner module looked like 255 KB of encrypted noise.

This article walks straight through the complete execution chain documented in [`docs/device-check-umber-finch-conclusions.md`](https://github.com/LiteLoaderCC/LiteloaderCC/blob/main/docs/device-check-umber-finch-conclusions.md): how the trigger fires, how the 4-block AES-256-GCM container unpacks, what the 61.7 KB WebAssembly module actually asks Windows, and what parts of the protocol are still unsolved.

---

## Stage 1: The Umber Finch trigger chain and eligibility gates

`umber-finch` does not run on every launch or every account type. In Windows builds `19.39161.4` and `20.3155.1`, the invocation pipeline looks like this:

```text
Account login state change
  -> afterSignInReport
  -> 30s timer (or ~45s after OAuth)
  -> Remote gate 4002574122
  -> Lazy-load wrapper chunk (index.chunk-e7pacadj.js in 20.3155.1)
  -> sendUmberFinch
  -> POST /api/organizations/{org}/device_check_token
  -> heavy-work-worker decrypts and executes resources/umber-finch.bin
```

Before sending that POST request, the client checks several eligibility conditions:

- **First-party (`1p`) deployments only.** Third-party (`3p`) configurations exit early before making a network call.
- **Remote feature flag `4002574122` must be enabled.** In cached logged-out state, this flag defaulted to off, meaning the server controls activation dynamically without shipping an app update.
- **Compliance and telemetry filters.** Before running, the app reads `/api/account` and organization membership records. Every membership org must carry no compliance flags, default data retention, no `customerKey`, and no managed/compliance-restricted mode, and effective config must not disable essential telemetry.
- **Throttling.** Normal app launches throttle to roughly once per 24 hours per account (persisted locally via `sha256(accountUuid)`), while fresh `sign_in` and `grant` paths bypass that 24-hour throttle.

---

## Stage 2: Inside the live `device_check_token` API capture

At `21:59:53` (Asia/Shanghai) on December 25, 2026, the researcher's `network-inspector` plugin captured the main-process `net.fetch` call to `POST /api/organizations/{org}/device_check_token`.

The server returned `HTTP 200` (`1,136` bytes of JSON) containing four key fields:

- **`c`:** A 64-character server challenge string.
- **`v`:** A server-selected whitelist of **26 outer check IDs** (`dNN` fields) to collect from the outer Electron wrapper.
- **`u`:** `[1]`.
- **`g`:** An 894-character `base64url` **grant** decoding to **670 raw bytes**.

Two seconds later, at `21:59:55`, the client submitted its final `a:2` payload and received `HTTP 204`. That upload carried 20 outer `facts` fields (`r`), a hardware key proof (`k`, including `d39`, tagged `umber-finch-p384` in `20.3155.1`), an empty error array (`e`), and **`n`**: an `11,055`-character `base64url` blob decoding to **8,291 bytes** produced by the inner worker.

None of `grant`, `challenge`, the server response, or `n` is written to disk. Only the throttle map (`umber-finch`) and an Electron `safeStorage`-encrypted 16-byte random identifier (`umber-finch-3`, corresponding to `d129`) persist locally.

---

## Stage 3: Decrypting the 4-block AES-256-GCM `umber-finch.bin` container

`resources/umber-finch.bin` is a static file shipped inside each app version (`255,597` bytes in Windows `20.3155.1`, up from `191,337` bytes in `19.39161.4`). It contains multiple mutually exclusive encrypted candidate blocks (4 blocks in `20.3155.1`, 3 blocks in `19.39161.4`), each packed in the following binary layout:

```text
u32_be(L) | nonce[12] | ciphertext[L - 28] | auth_tag[16]
```

Testing `grant[0:32]` (the first 32 bytes of the server's 670-byte grant) as an **AES-256-GCM** key across all four blocks in `20.3155.1` authenticated **candidate block index 1** and produced **62,530 bytes** of plaintext:

```text
[4 bytes]      descriptor length = 814
[814 bytes]    descriptor JSON (kind: "wasm", host tag/action map, import/export table)
[61,712 bytes] program.wasm
--------------------------------------------------
Total:         62,530 bytes
```

### Keys are not per-version

When the researchers tried that exact same `grant[0:32]` key from `20.3155.1` against the older `19.39161.4` binary, it authenticated candidate block index 1 there too, unpacking `62,265` bytes of plaintext (`61,447`-byte WASM + identical descriptor SHA-256).

That rules out "one static key per app version." Instead, each candidate block is encrypted under a separate key, and the server assigns keys dynamically by account cohort, rollout batch, rotation window, or platform.

After instantiating `program.wasm`, the worker calls `unpack`, resolves the entry function via `enter(I, 0)`, and invokes it with six arguments:

```text
1. grant[98:] parsed as 4-byte hex groups
2. challenge (c)
3. grant[32] marker byte
4. grant[33:98] 65-byte P-256 server public key
5. env { agree, pad, random, wrap }
6. app { system, pid, given, versions, notice, ask }
```

---

## Stage 4: Running the 61.7 KB WASM scanner offline and the 8,291-byte report

To see what `program.wasm` actually does without contacting Anthropic or touching a real user profile, the researchers built an offline Node.js harness reproducing the worker's host bridge and loaded the real `20.3155.1` native binary (`claude-native-binding.node`) exposing `umberFinchAsk(grantKey, e, t)`, `prime256v1` ECDH (`agree`), `crypto.randomBytes` (`random`), and `aes-256-ctr` (`pad`).

Running `program.wasm` offline produced these exact runtime metrics:

- **`app.ask` (`umberFinchAsk`):** **153 native calls**, zero exceptions thrown.
- **`env.agree`:** 1 call (takes the 65-byte server P-256 public key, returns a 97-byte ephemeral public key + ECDH shared secret).
- **`env.random`:** 2 calls (32 bytes and 16 bytes).
- **`env.pad`:** 1 call (32-byte key, 16-byte IV, `8,192`-byte AES-256-CTR keystream).
- **Plaintext report extracted from WASM memory:** A `3,755`-character JSON object with **136 fields** under `v` (32 booleans, 30 integers, 47 strings, 27 lists) and an empty error array `e: []`.
- **Final sealed output:** Exactly **8,291 bytes**, matching the real network capture byte for byte:

```text
2 bytes     Header (04 01)
65 bytes    Ephemeral P-256 public key
16 bytes    Random IV
16 bytes    Unknown checksum / MAC tag
8,192 bytes AES-256-CTR ciphertext (padded JSON buffer)
-------------------------------------------------------
8,291 bytes Total (fixed size regardless of field values)
```

Because the shared secret derives from an ephemeral P-256 ECDH exchange against the server's public key, the client itself cannot decrypt its own final upload once sealed. Note also that the `8,291`-byte length is fixed even in a control run returning fake data, so matching length confirms the wire format, not identical live values.

---

## Stage 5: What the 153 native Windows queries inspect

Earlier static analysis guessed that because the WASM VM had no direct Node.js filesystem or network APIs, it might only transform the ~38 outer wrapper fields. Offline execution disproved that assumption completely: through `app.ask`, `program.wasm` reaches straight into native Windows APIs, registry keys, firmware tables, and process state.

Across the 153 calls and decrypted WASM memory, the report documented six inspection domains:

- **Debugging and process inspection:** Calls `CheckRemoteDebuggerPresent` and multiple `NtQuerySystemInformation` classes. Note a key correction from the researchers: `NtQueryInformationProcess` uses info class `60`, which reads the **process command line**, not a debugger port.
- **Injection, hooks, and tampering:** Enumerates loaded DLLs in the running process (verified live because the test `node.exe` DLL list appeared in VM memory) and carries in-memory signature strings for `frida-agent`, `frida-gadget`, MinHook, EasyHook, Detours, libsubstrate, ellekit, libdobby (grouped as `hook_library`), Sandboxie (`sbiedll`), proxychains, Proxifier, and faketime, alongside launch flags (`no_sandbox`, `disable_gpu`, `headless`, `proxy_server`, `user_data_dir`, `mock_keychain`, `password_store_basic`, `ELECTRON_RUN_AS_NODE`) and `test_signing`.
- **VM and cloud environments:** Checks service keys, registry entries, hypervisor bits, and ACPI/SMBIOS firmware tables for VMware, VirtualBox, QEMU, Parallels, Xen, AWS, Google Cloud, and Azure.
- **Security and OS compliance:** Queries Secure Boot, BitLocker, TPM (`Tbsi_GetDeviceInfo`), Windows Defender service/real-time/tamper/signature states, Windows Security Center providers, code integrity policy, third-party AV services, Windows activation/KMS, Developer Mode, Insider status, and admin/group tokens.
- **Hardware and machine identifiers:** Reads `MachineGuid`, `SQM MachineId`, Product ID, install date, boot ID, hardware profile GUID, CPU model/revision/topology, GPU vendor/ID/driver, disk models, motherboard/BIOS/ACPI/SMBIOS tables, display and audio devices, plus TPM endorsement and storage root public keys (`PCP_EKPUB`, `PCP_SRKPUB`).
- **Network, proxies, and remote access:** Checks whether `hosts` overrides Anthropic, Claude, Cloudflare, Sentry, Datadog, Statsig, or Stripe domains; enumerates NICs, IP tables, DNS, NTP, RDP, `sshd`, Windows Domain, and Azure AD join state; and checks listening IPv4 TCP ports via `GetExtendedTcpTable`.

### The port `7890` Clash false positive

One of the sharpest findings in Section 7.2 of the report is how `umber-finch` detects `clash`. The `GetExtendedTcpTable` table class it calls does **not** return process names or PIDs, only listening IPv4 ports, and the module applies the regex `^7890$`. Because the researcher ran NekoBox on port `7890`, the report tagged the machine `clash` anyway. Any local service bound to `7890` triggers the same label. (`sing_box` appeared in a separate report field whose exact trigger has not yet been isolated.)

---

## Stage 6: macOS `umber-finch.bin` parity and Claude Code CLI telemetry

Independent developers like [`@jcbpaterson`](https://x.com/jcbpaterson/status/2137182845290656096) had already checked macOS earlier that morning, and hours after Addy Osmani confirmed the Windows test on X, [`@WildVariable01`](https://x.com/WildVariable01/status/2137362224490410133) published a full 70-item macOS teardown. Together they found:

- macOS ships the **exact same `umber-finch.bin` payload (identical SHA-256 hash)** behind the same remote gating model.
- macOS also integrates **Apple [DeviceCheck and App Attest](https://developer.apple.com/documentation/devicecheck)** (with attestations regenerated after 30 days) and a 70-item telemetry/diagnostics footprint covering Cowork hardware UUIDs, computer names, VPN name summaries, and conditional crash memory snapshots.
- **Claude Code CLI** runs a separate telemetry path (items 110–128 in [`@WildVariable01`'s thread](https://x.com/WildVariable01/status/2137028909870858703)) covering working directory paths, shell/terminal type, package manager, process CPU/RAM, Git branch, Git username, modified files, recent commits, and hashed remote URLs.

---

## Caveats and open reverse-engineering questions

Good reverse engineering states its boundaries clearly. As the `LiteLoaderCC` authors emphasized:

- **Offline harness ≠ live production payload.** Running inside `node.exe` with placeholder `given` inputs proves what `program.wasm` *queries* on Windows, not the exact values uploaded during a real Claude session.
- **No chat reading or keylogging observed.** Across the 153 explicit native calls analyzed, no calls read conversation content or recorded specific keys pressed (keyboard and mouse checks were outer-layer 5-second event counts). However, some single-letter native addon commands have not yet been fully mapped.
- **Open technical unknowns:** The 1-to-1 mapping between all 136 hex report keys and the 153 `ask` calls, the exact algorithm behind the 16-byte checksum/MAC tag preceding the ciphertext and the extra `random(32)` call, key rotation rules across accounts, and server-side retention policies remain unknown.

---

## Frequently asked questions about Umber Finch's WASM scanner

### How does Claude Desktop decrypt `umber-finch.bin`?
The decryption key never lives inside the desktop binary. After login, when remote gate `4002574122` is active, Claude Desktop calls `POST /api/organizations/{org}/device_check_token` and receives a 670-byte server grant (`g`). Its first 32 bytes act as an AES-256-GCM key that decrypts one of the four blocks inside `resources/umber-finch.bin` directly in memory.

### Does the Umber Finch WASM module read chats or log keystrokes?
No chat-content reading or keylogging appeared in the 153 analyzed `umberFinchAsk` calls on Windows build `20.3155.1`. Keyboard and mouse activity checks occurred in the outer Electron wrapper as 5-second event counts rather than character capture. That said, researchers noted that a few single-letter native addon commands have not yet been fully mapped.

### Does macOS Claude Desktop include the same `umber-finch.bin` binary?
Yes. Researchers comparing Windows and macOS installers found the exact same `resources/umber-finch.bin` payload with an identical SHA-256 hash, controlled by the same remote server gating, alongside Apple DeviceCheck and App Attest integration on macOS.

### Why did Umber Finch falsely label NekoBox as Clash?
The module checks listening IPv4 TCP ports via `GetExtendedTcpTable` using a table class that does not include process names or PIDs, then matches the port list against `^7890$`. Any local service or proxy listening on TCP port `7890` gets tagged as `clash`.

---

With the technical mechanics clear, head back to **[Part 1](/blog/claude-desktop-umber-finch-secret-scanner)** or jump straight into **[Part 2 — The Glass House of Frontier AI →](/blog/glass-house-frontier-ai-blaming-china-encrypted-scanner)**.

---

## Primary Technical References

- [LiteLoaderCC Full Technical Analysis (`device-check-umber-finch-conclusions.md`)](https://github.com/LiteLoaderCC/LiteloaderCC/blob/main/docs/device-check-umber-finch-conclusions.md)
- [LiteLoaderCC Repository (`github.com/LiteLoaderCC/LiteloaderCC`)](https://github.com/LiteLoaderCC/LiteloaderCC)
- [`@WildVariable01` Original 128-Item Disclosure](https://x.com/WildVariable01/status/2137028909870858703) & [macOS 70-Item Teardown](https://x.com/WildVariable01/status/2137362224490410133)
- [Apple DeviceCheck & App Attest Documentation](https://developer.apple.com/documentation/devicecheck)
- [Series Links: Part 1](/blog/claude-desktop-umber-finch-secret-scanner) · [Part 2](/blog/glass-house-frontier-ai-blaming-china-encrypted-scanner) · [Part 3 — Anti-Abuse Architecture](/blog/anti-abuse-app-engineering-not-endpoint-inspection) · [Part 5 — Hardening Checklist](/blog/what-happened-claude-desktop-umber-finch-turned-off-not-enough)
