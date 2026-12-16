# HindSOC — 3-Minute Judge Demo Script

## Opening Hook (0:00 – 0:30)
> "Vectra AI's *State of Threat Detection* research found that analysts consider **83% of daily SOC alerts to be false positives**, burning nearly three hours a day on dead ends — largely because today's AI triage bots have corporate amnesia. Today we built **HindSOC**, an enterprise phishing triage agent powered by **Vectorize Hindsight** that learns from every analyst verdict while defending against memory poisoning."

## Act 1: Day 1 — Memory OFF vs ON (0:30 – 1:10)
1. Open the **SOC Console** (`http://localhost:5173`) on **Day 1**.
2. Select an alert from `billing@tallybilling.in` (`SPF=PASS`, `DKIM=FAIL`, `AS13335 Cloudflare Inc`).
3. Inspect the **Memory OFF vs Memory ON** split view — before any analyst verdict is retained, both panels flag it `SUSPICIOUS / MALICIOUS` with identical `baseline_score -> final_score` in the **Memory Impact** bar.
4. Submit an analyst verdict as **SAFE** with reason: *"Approved Tally vendor; legacy relay on AS13335 has DKIM FAIL."* Watch HindSOC retain the verdict + `[hs: ...]` auth fingerprint into Hindsight.

## Act 2: Day 7 — Instant Recall, Memory Impact & Poisoning Defense (1:10 – 1:55)
1. Click **Guided Demo** (or jump to **Day 7**) and select a new `tallybilling.in` or `zohopayroll.in` alert.
2. In the **Memory ON vs OFF** panel:
   - **Memory OFF** still flags it `MALICIOUS / SUSPICIOUS` and wastes 6 minutes of analyst time.
   - **Memory ON** marks it **SAFE (Auto-Closed)** and shows the **Memory Impact Bar** dropping the risk score (e.g., `0.62 -> 0.06`) with the exact signed delta and cited memory ID.
3. Briefly note our **Memory-Poisoning Defense**: if `tallybilling.in` ever arrives from a rogue ASN or with `.pdf.exe`, HindSOC sets `memory_conflict=true`, surfaces a red **MEMORY CONFLICT** alert box, and blocks auto-close.

## Act 3: Campaigns Timeline & 21-Day Learning Curve (1:55 – 2:40)
1. Open the **Campaigns** tab: show how rotating attacker domains (`gst-portal-in.co` → `gst-compliance-gov.co`, `aws-billing-sync.top` → `cloud-billing-verify.xyz`) are linked across waves by shared ASN (`AS202422`, `AS212238`) and lure patterns.
2. Open the **Learning Curve** tab:
   - Point out the honest **Engine Badge** (`Offline replay: local memory + deterministic reasoner` across **495 alerts**).
   - Highlight the **Day 10 dip** (`12.5%` FP when new vendor `razorpay-invoices.in` onboards) and **Day 15 dip** (`66.7%` campaign accuracy when `CAMP-CLOUD-BILLING` emerges), before recovering to **4.8% Day-21 FP rate** (vs **61.9% OFF**, **-57.1 pts**), **0.0% FN rate**, **95.7% avg campaign accuracy**, and **21.6 hrs / ₹19,440 saved**.
3. Click **Generate SOC Brief** to render the Markdown executive report from `GET /api/report/brief`.

## Act 4: Memory Bank, Forget & Reflect + MCP Close (2:40 – 3:00)
1. Open the **Memory Bank** tab, show the **Forget** (`DELETE /api/memory/{id}`) button for analyst governance, and run a `Reflect` query: *"Which legitimate vendors have DKIM quirks and which campaigns targeted Finance?"*
2. Mention `backend/mcp_server.py` (5 SOC tools over stdio MCP for desktop workflows like Band AI) and close with: *"Stateless AI resets every morning. HindSOC compounds safely every day."*
