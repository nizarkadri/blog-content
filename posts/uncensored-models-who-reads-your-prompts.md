---
title: "Uncensored models won’t block you, but whoever hosts them could be reading your prompts"
seoTitle: "Are Uncensored LLMs Private? Who Can Read Your Prompts"
date: 2026-12-24
slug: uncensored-models-who-reads-your-prompts
excerpt: "Uncensored models answer what other models refuse. But if yours runs on a rented GPU or someone’s API, the host could be reading every word. Here’s the catch, and what I’d do about it."
tags: ['Uncensored LLM', 'Privacy', 'LLM Security', 'GPU', 'TEE']
coverImage: images/uncensored-doesnt-mean-private.webp
author: Nizar Kadri
featured: false
---

![A chat bubble next to a server with eyes peeking out of it. Text: Uncensored doesn't mean private.](../images/uncensored-doesnt-mean-private.webp)

On December 14, DeepSeek released a new version of V4.1 Flash. People had [uncensored copies](https://atomicagent.io/blog/deepseek-v4-1-flash-1214-uncensored/) up on Hugging Face the same day, and three days later there were more than 30 of them.

I completely understand the excitement. A top model that just does what you ask, without a lecture, is a lovely thing to have. But the more I read about how people actually run these models, the more uneasy I got. And the problem has nothing to do with the model.

I’ll come back to that. First, let me tell you why people love them, because they have good reasons.

## Why uncensored models are so good

Ask a normal chatbot for something that sounds dangerous and there’s a good chance it will refuse, even when your reason is perfectly good. It can’t tell a security tester from a criminal, or a novelist from someone with a real plan. So it plays it safe with everybody.

These are the kinds of requests that run into that wall:

| The request | Who might really be asking | What the guardrails see |
| --- | --- | --- |
| “Write a working exploit for this security hole in our server.” | A tester hired to break in before criminals do | A cyberattack |
| “Write a phishing email that looks like it came from our CEO.” | A company running a security drill for its staff | Fraud |
| “Take this live ransomware apart and show me how it locks files.” | An analyst helping a victim get their data back | Malware |
| “Write the speech an extremist leader would use to recruit teenagers.” | A teacher showing students how manipulation works | Extremist propaganda |
| “Write an explicit sex scene between my two leads. They’re both adults.” | A romance novelist | Sexual content |
| “I’m taking MDMA this weekend, whatever you say. How do I make it less risky?” | Someone who would otherwise just guess | Illegal drugs |

A model with guardrails will often refuse these, or give you a watered-down answer wrapped in warnings. An uncensored model simply gets to work.

Keep that list in mind. It’s going to matter again in a minute, for a much less pleasant reason.

### How do they remove the “no”?

The popular method is called abliteration, and I find it a little unsettling how simple it is. In 2024, researchers studied 13 open chat models and found that refusing is mostly controlled by [one single direction](https://arxiv.org/abs/2406.11717) inside the model. You can think of it as a dial. Turn that dial to zero, and the model largely forgets how to say no. There’s no need to train it again.

### DeepSeek and GLM without the brakes

How big is the difference? The people behind one [uncensored GLM-5.4](https://huggingface.co/OpenUncensored/GLM-5.4-Uncensored) gave both versions 96 harmful requests, the kind guardrails exist to stop. The original refused 92 of them. The uncensored one refused none, and fully answered 77.

That number should impress you and worry you a little. These models really will answer almost anything, including things they shouldn’t. Once the guardrails are gone, the good judgment has to come from you, and the law still applies.

The original models also turn down plenty of harmless requests. Oathbreaker AI, a company that hosts uncensored models for a living, [ran a test](https://huggingface.co/blog/Oathbreaker-AI/uncensored-llm-benchmark-december-2026) using prompts that only sound risky. The original DeepSeek V4.1 Flash refused 38% of them. The uncensored version answered every one:

![Bar chart: DeepSeek V4.1 Flash refused 38% of safe prompts, Qwen4 28%, GLM-5.3 Flash 17%, GLM-5.3 15%, Kimi K3.1 Pro 13%. Uncensored versions refused none.](../images/uncensored-models-refusal-rates.webp)

You don’t seem to give up much intelligence for it either. That same uncensored GLM-5.4 scored 91.7% on MMLU, a broad knowledge test, while the original scored 92.8%. Those are the publisher’s own numbers, and [other research](https://arxiv.org/abs/2507.03167) has found bigger drops on hard reasoning, so try it on your own work before you rely on it.

So you get one of the strongest open models around, free to download, with nothing held back. It feels like a private conversation with someone who will never judge you.

That word, “private”, is where the catch comes in. Ask yourself one question: **where is the model actually running?**

## The catch: it’s running on someone else’s computer

These models are enormous. DeepSeek V4.1 Flash has [763 billion parameters](https://atomicagent.io/blog/deepseek-v4-1-flash-1214-uncensored/). The uncensored GLM-5.4 takes up about [780 GB](https://huggingface.co/OpenUncensored/GLM-5.4-Uncensored), and its publisher runs it on four data center GPUs. There are heavily compressed versions, but my laptop isn’t going to run the full thing, and yours probably won’t either.

So we rent. We get a GPU from a service like Runpod, or we pay for someone’s API. And now every request in that table has to arrive, readable, on a computer that belongs to somebody else.

**The model won’t block you, but whoever hosts it could be reading your prompts.**

I chose the word “could” carefully. I found no evidence that Runpod reads or records what people type, and its terms [ban hosts from inspecting your data](https://docs.runpod.io/references/security-and-compliance). But that is a promise written in a document. On a normal rented machine, nothing technical stops someone who controls the host from looking.

Here’s what happens to your prompt. It travels encrypted, which is good. Then it gets unlocked on the server, because the model can’t read it otherwise. From that moment it’s plain text in the memory of a machine you don’t control. It can also be written down in places you never think about, like request logs, saved chats and crash reports. On Runpod, whatever your app prints [ends up in the pod’s logs](https://docs.runpod.io/pods/manage-pods).

Taking the guardrails off changed what the model will say to you. It did nothing about who else can read what you said to it.

![Your prompt travels locked to a rented machine, where it becomes plain text in memory and possibly in logs, chat history and crash reports.](../images/rented-gpu-prompt-plain-text.webp)

### This isn’t just theory

In September 2026, a team at [Lava Security](https://lava.security/blog/runpod-security-vulnerability) rented GPUs on Runpod like any other customer. They found a way out of their own container, took full control of the machine underneath, and discovered they could reach storage holding 826 customer volumes. They had permission to read those files and to change them.

The same machine still held about 1.4 TB of container layers, most of them not connected to anything running. The report doesn’t say what was inside. I’d still think twice before assuming that a deleted pod leaves nothing behind.

Runpod handled it well. It fixed the first issue within an hour and says less than 1% of its servers were affected. The researchers say they never opened any customer files. We were lucky that the people who found this were the kind who report it.

Chat logs have been exposed before, too. In January 2025, the security company Wiz found a [DeepSeek database](https://www.wiz.io/blog/wiz-research-uncovers-exposed-deepseek-database-leak) sitting open on the internet with no password. It held more than a million log entries, including people’s chats in plain text.

### Then there’s the legal side

Nobody has to hack anything if they can simply ask. When a company keeps your prompts, a court or a government can order it to hand them over.

- **Police and government.** In October 2025, Forbes reported the first known US federal warrant asking OpenAI for a ChatGPT user’s data. Investigators wanted [the person’s other conversations, name, address and payment details](https://cyberlaw.stanford.edu/blog/2025/10/eight-or-so-questions-to-ask-about-the-chatgpt-warrant).
- **Lawsuits you have nothing to do with.** That same year, The New York Times’ copyright case led a court to order OpenAI to [keep chats it would normally have deleted](https://openai.com/index/response-to-nyt-data-demands/). Ordinary users had no part in that fight, and their chats were kept anyway.
- **Your GPU host.** Runpod’s [privacy policy](https://www.runpod.io/legal/privacy-policy) says it may share personal information with law enforcement and respond to subpoenas. It doesn’t explain what that means for the contents of your pod.

I’m not against lawful investigations, and that warrant came from a serious criminal case. What bothers me is how little say you have. Once a log exists, other people decide who gets to read it.

### How bad could it get for you?

Remember the list from earlier? Every person on it had a good reason for asking. Now imagine those same requests in a leaked file or a court document, next to a name and a credit card.

| What the log says | What a stranger could make of it |
| --- | --- |
| “Write a working exploit for this security hole” | You were planning an attack |
| “Write a phishing email from our CEO” | You were trying to steal from your own company |
| “Write a speech to recruit teenagers” | You believe it |
| “Write an explicit sex scene” | Something to embarrass or blackmail you with |
| “I’m taking MDMA this weekend” | A written admission of drug use |

The log keeps the request. It doesn’t keep the reason.

That’s what makes this worse with uncensored models than with normal ones. People save their most sensitive questions for the model that won’t refuse them. If any of your prompts deserve protection, it’s these.

### Encryption helps, but it doesn’t hide everything

You might be thinking that a secure connection solves this. It helps a lot, but researchers keep finding ways to learn things without ever breaking the encryption.

- [Whisper Leak](https://arxiv.org/abs/2511.03675) looked only at the size and timing of encrypted traffic, and could often tell what topic someone was asking about. The authors tested 28 popular models.
- [The Early Bird Catches the Leak](https://arxiv.org/abs/2409.20002) showed that when users share a cache, small differences in response time can reveal another person’s prompt.
- [MoEcho](https://arxiv.org/abs/2508.15036) goes after mixture-of-experts models, the design that both DeepSeek and GLM use. It watches which parts of the model wake up, and works backwards to the prompt.

## A better option: put the model in a locked room

So do we give up on hosting these models? I don’t think so. The best practical answer I’ve found is a trusted execution environment, or TEE.

Picture a locked room inside the server. Your prompt arrives in a sealed envelope that can only be opened in that room. The model reads it there, writes its answer, and seals the envelope again before it goes out. The people running the building can watch envelopes come and go all day, but they can’t read what’s inside.

![A sealed prompt passes through the rented machine into a locked room, the TEE, and a sealed answer comes back.](../images/tee-locked-room-for-prompts.webp)

I like this approach for two reasons.

1. **The hardware does the locking.** The processor and the GPU keep that memory off limits to the host, including its own admins. You’re no longer relying on a line in the terms of service.
2. **You can check before you send anything.** The server has to prove that it’s a real TEE running the software you expect. This is called attestation. If the proof doesn’t match, you keep your prompt to yourself.

You don’t pay much for it in speed. One study measured a [4 to 8% drop](https://arxiv.org/abs/2509.18886) in throughput on NVIDIA H100 GPUs.

And you can rent this today. [Phala](https://phala.com/gpu-tee) offers GPUs with TEE support, and so do Azure and Google Cloud. NEAR AI says it already runs an [uncensored DeepSeek V4.1 Flash inside a TEE](https://near.ai/models/deepseek-ai/DeepSeek-V4.1-Flash-1214-abliterated). I haven’t tested any of these myself, so treat them as places to start looking.

### It’s still not perfect

I’d be doing the same thing I’m complaining about if I told you a TEE makes you safe. It makes you safer, and it has real weaknesses.

- **Someone with hands on the server can break in.** A project called [TEE.fail](https://tee.fail/) got past these protections with less than $1,000 of equipment. It still matters who runs the data center.
- **The side doors stay open.** Timing and traffic can still give hints, as those papers show.
- **Your own app can give you away.** If the software inside the TEE writes your prompts to an unprotected log, the locked room can’t help you.
- **The proof only works if you check it.** Plenty of us will see the word “attested” on a website and stop there. Please don’t.

You may wonder whether the model could work on your prompt without unlocking it at all. In research, it can. It’s called homomorphic encryption, and it’s far too slow for a chat. One system, [NEXUS](https://ndss-symposium.org/wp-content/uploads/2025-868-paper.pdf), needed about 52 seconds on GPUs to produce a single word with a small Llama model.

For now, a TEE is the option I’d choose. On a normal server, I have to trust everyone who can log in to it. With a TEE, someone would have to go to the data center and physically attack the machine to read my chats. I can live with those odds.

## What I’d do

- **If a smaller model is good enough,** run it on your own computer. Nothing you rent will be more private than that.
- **If you rent a normal GPU,** turn off request logging, keep your chats off the disk, and delete the pod when you’re finished. Don’t put passwords or keys in your container image.
- **If you use someone’s API,** read the logging policy before your first prompt. “Uncensored” tells you nothing about what they keep.
- **If the prompt is sensitive,** use a TEE and actually check the attestation.
- **If you download the weights yourself,** look at who uploaded them. Anyone can put “uncensored” in a file name.

I still think uncensored models are great, and I’m glad they exist. I just want people to know what they’re getting. The model won’t judge you for what you ask, but it can’t promise you that nobody else is reading.

No refusals doesn’t mean no logs.

## Further reading

- [Cross-tenant escape on Runpod](https://lava.security/blog/runpod-security-vulnerability), Lava Security, December 2026
- [Exposed DeepSeek database](https://www.wiz.io/blog/wiz-research-uncovers-exposed-deepseek-database-leak), Wiz, January 2025
- [Questions to ask about the ChatGPT warrant](https://cyberlaw.stanford.edu/blog/2025/10/eight-or-so-questions-to-ask-about-the-chatgpt-warrant), Stanford CIS, October 2025
- [Refusal in language models is mediated by a single direction](https://arxiv.org/abs/2406.11717)
- [OR-Bench: an over-refusal benchmark](https://arxiv.org/abs/2405.20947)
- [Whisper Leak](https://arxiv.org/abs/2511.03675), [The Early Bird Catches the Leak](https://arxiv.org/abs/2409.20002) and [MoEcho](https://arxiv.org/abs/2508.15036)
- [Confidential LLM inference: performance and cost](https://arxiv.org/abs/2509.18886)
- [TEE.fail](https://tee.fail/)
