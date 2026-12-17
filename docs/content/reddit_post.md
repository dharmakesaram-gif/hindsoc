# Reddit Link Post (Content-Guide Compliant)

- **Post Type:** Link Post
- **Target Subreddits (pick one):**
  - `https://reddit.com/r/aiagents` (Recommended)
  - `https://reddit.com/r/llmdevs`
  - `https://reddit.com/r/sideproject`
  - `https://reddit.com/r/aimemory`
- **Title:** `I Built a Phishing Triage Agent With Hindsight Memory`
- **URL:** `<YOUR_PUBLISHED_ARTICLE_URL>`

## Optional First Comment (after posting the link)

Hey folks — I built **HindSOC** ([github.com/dharmakesaram-gif/hindsoc](https://github.com/dharmakesaram-gif/hindsoc)) to tackle repetitive SOC alert false positives using [Vectorize Hindsight](https://github.com/vectorize-io/hindsight) (`retain` / `recall` / `reflect`) + Groq + an MCP stdio server.

A few engineering details covered in the post:
- **Surviving fact rewriting:** Appends compact `[hs: ...]` tags so domain/ASN/SPF/DKIM metadata can be rebuilt even when memory facts are paraphrased.
- **Anti-poisoning (`MEMORY CONFLICT`):** Vendor `SAFE` auto-closes pin `sender_domain` + `sender_asn` + `SPF`/`DKIM` and block email bodies from ever creating `SAFE` memories.
- **Honest 21-day offline replay (495 alerts, noisy analyst, Day-10 new vendor, Day-15 new campaign):** FP drops from `61.9%` (Memory OFF) to `4.8%` (Memory ON) with `0.0%` missed malicious alerts.

Happy to answer questions on the memory architecture or anti-poisoning checks!
