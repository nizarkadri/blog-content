---
title: "Is Your AI App Ready to Publish? You Might Be Missing Something"
seoTitle: "Google OAuth Error 403 access_denied: Fix Your AI App"
date: 2026-12-16
slug: is-your-ai-app-ready-to-publish
excerpt: "Your AI app works on your laptop. Then someone else connects Google Drive and gets Error 403: access_denied. Here's what to fix before you launch."
tags: ['AI Apps', 'Google OAuth', 'Google Drive', 'Indie Dev', 'Launch']
coverImage: /images/blog/ai-app-google-error-403.webp
author: Nizar Kadri
featured: false
---

![It works for you: one blue ball is through the gate while a line of white balls waits behind a closed bar marked Error 403](/images/blog/ai-app-google-error-403.webp)

You had an idea on Friday. By Sunday night, you and your [AI coding agent](/blog/building-ai-agent-workflows-pi) had a real app. It signs in with Google, connects to Drive and does the clever thing you imagined.

You send the link to a friend. They click **Connect Google Drive**, and this comes back:

```text
Error 403: access_denied
```

You ask your AI to fix it. It rewrites your login code, then rewrites it again. Nothing changes, because **there's nothing wrong with your code**.

Your app is still in Google's Testing mode, where only people on a list can get in. AI can help you build the app in a weekend, but Google still wants to know who you are, what you're building and why you need people's files.

I just went through this with an app of my own. Here's what I'd check before telling anyone "it's live."

> **The short version:** if your AI app shows `Error 403: access_denied` to everyone but you, it's probably still in Google's Testing mode. To launch it:
>
> - ask for the smallest Google Drive permission that works
> - put a home page and a privacy policy on a domain you own
> - verify that domain in Google Search Console
> - publish the app, then verify **and publish** your branding within 7 days

## Is your AI app using Google Drive? Do this first

Look at what your app asks for. If an AI wrote your Google login, it may have picked full Drive access, because that makes every feature work.

It also puts you in Google's strictest category. The permission your app asks for decides how hard your launch will be:

- **Only the files your app creates or the user picks** (`drive.file`). This is the easy lane, with no deep review of your app.
- **A private space for your app's own data** (`drive.appdata`), good for settings and backups. Also the easy lane.
- **Everything in someone's Drive** (`drive` or `drive.readonly`). This is the hard lane. Google reviews your app, and if that data touches your server, you need a security assessment **every year**.

So ask yourself: does my app need their whole Drive, or just the file they want to work on?

![How much of Drive do you need? Just the file and your app's own space are low steps. Everything is a tall wall that means a deep review](/images/blog/google-drive-permissions-compared.webp)

For most ["chat with your document" apps](/blog/rag-in-practice-ircc-evgpt), it's just the file. Google has a ready-made file picker for this. The user chooses a file, your app sees that file and nothing else, and you stay in the easy lane. It's also much easier to say yes to as a user.

### The rules for AI apps in particular

If you do need broader access, Google has [rules about what you do with that data](https://developers.google.com/workspace/workspace-api-user-data-developer-policy), and two of them matter a lot for AI apps:

- **You can't train on it.** You can't use people's Drive data to build or improve an AI model, except one that's personal to that same user.
- **You can't quietly pass it on.** If your app sends a file to an outside AI provider, tell people inside the app and get their OK first. A line buried in your privacy policy isn't enough.

Even in the easy lane, I'd follow both. "Where do my files go?" is the first thing a careful user will ask. If you'd rather not send them to an outside AI provider at all, you can [run the model yourself over a private connection](/blog/private-colab-llm-ssh-tailscale-comfyui).

## You probably don't need a new website for every launch

Google wants to see a home page and a privacy policy before your app goes public. This is where many of us open a domain registrar and buy `my-cool-ai-app.com`, the fourth one this year.

You probably don't need it. If you already own a domain, a page on it is enough:

- `example.com/your-app` says what it does and why it needs Google
- `example.com/your-app/privacy` says what happens to people's data

That's two pages, with no new domain, no new hosting and nothing extra to renew. Your next app gets its own two pages in the same place, and the domain is already verified.

![One domain, every launch: three white balls and one blue one, labelled as separate apps, sit on a single black base marked example.com](/images/blog/one-domain-many-apps.webp)

Both pages need to:

- open without signing in
- use the same app name people see on Google's permission screen
- show their text without needing JavaScript, so anyone checking sees more than a blank page

The home page also has to link to the privacy policy. Terms of service are optional, so leave that field empty if you don't have them.

## Prove the domain is yours

Google won't take your word for it. You verify the domain in [Search Console](https://search.google.com/search-console) by adding one line to your DNS settings.

It's a small job with three easy ways to lose an afternoon:

1. **Wrong Google account.** If you have a few, use one that's an owner or editor of your app's Google Cloud project. Verify with another account and Google won't connect the two.
2. **Replacing your old DNS records.** There may already be one that keeps your email working. Add the new line next to it.
3. **Pasting the prefix twice.** `google-site-verification=google-site-verification=...` looks right until you read it slowly.

Before you click Verify, check that the world can see it:

```bash
nslookup -type=TXT example.com 8.8.8.8
```

## "But it works for me"

Of course it does. You're on the list.

Even that isn't automatic, by the way. I own my project, and Google still blocked me until I added myself as a test user.

Testing mode has one more surprise: access to things like Drive **runs out after 7 days**. If your early users say "it keeps logging me out," that may be the whole bug.

When your pages and domain are ready, leave Testing mode for good. In Google Cloud, under **Google Auth Platform**:

1. **Audience → Publish app.** The test list and the 7-day limit go away.
2. **Branding → verify.** Google checks your name, logo and links. It often takes minutes, or a few days if a person looks at it.
3. **Branding → publish.** Yes, again.

That last one catches people. "Verified" sounds finished, but you have **7 days** to publish your approved branding, or you'll have to verify again. Until you do, people see your bare domain instead of your app's name and logo.

## So, is your app ready?

Answer these honestly:

- Could a stranger connect their Google account right now?
- Do you ask for the least access that still works?
- Can you say, in one sentence, where people's files go?
- Do you have a home page and a privacy policy that open without a login?
- Is your domain verified with the right Google account?
- Did you publish your branding after it was approved?

If you said yes to all six, go launch it. If not, you've just found what was missing, before your users did.

One last test: ask someone who has never touched your app to connect their account while you watch. Don't help them. You'll learn more in two minutes than from another evening of testing it yourself.

## Straight from Google

- [Which Drive permissions are easy and which are strict](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
- [The Google file picker](https://developers.google.com/workspace/drive/picker/guides/overview)
- [Rules for using people's Workspace data](https://developers.google.com/workspace/workspace-api-user-data-developer-policy)
- [Testing mode, test users and the 7-day limit](https://support.google.com/cloud/answer/15549945)
- [Getting your app name and logo approved](https://support.google.com/cloud/answer/15549049)

*Checked against Google's documentation on December 16, 2026. Menus and rules change, so check the links before you launch.*
