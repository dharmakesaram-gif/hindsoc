# HindSOC — 3-Minute Judge Demo Script

## Opening Hook (0:00 – 0:30)
> "Every SOC analyst wastes hours investigating the exact same false positives every week — a vendor with broken DKIM, a courier tracking link, a monthly payroll run — because today's AI triage tools have zero institutional memory. Today we built **HindSOC**, a phishing triage agent built on **Vectorize Hindsight** that learns from every analyst verdict."

## Act 1: Day 1 — Memory OFF vs ON (0:30 – 1:15)
1. Open the **SOC Console** on **Day 1**.
2. Click an alert from `billing@tallybilling.in` (`DKIM=FAIL`, `Urgent Tax Invoice`).
3. Click **Compare Memory OFF vs ON** — before any learning, both sides flag it as `SUSPICIOUS / MALICIOUS` (~68.8% false positive rate).
4. Submit an analyst verdict as **SAFE** with reason: *"Approved Tally vendor; legacy relay has DKIM FAIL."* Watch HindSOC retain the memory in real time.

## Act 2: Day 7 — Instant Recall & Auto-Close (1:15 – 2:00)
1. Click **Guided Demo Mode** (or jump to **Day 7**) and select a new `tallybilling.in` or `zohopayroll.in` alert.
2. In the **Memory ON vs OFF** split panel:
   - **Memory OFF** still flags it `MALICIOUS / SUSPICIOUS` and wastes 6 minutes of analyst time.
   - **Memory ON** marks it **SAFE (Auto-Closed)** and highlights the exact recalled memory in the **Memories Recalled** panel!

## Act 3: Day 21 — Campaign Linking & Learning Curve (2:00 – 2:45)
1. Switch to **Day 21** and open a rotating phishing wave (e.g., `notices@gst-compliance-gov.co` or `vikram.rao@northwindfinserv.co` targeting `Ravi Kumar`).
2. Show how **Memory ON** links the new domain back to `CAMP-GST-NOTICE` / `CAMP-CEO-BEC` AND recalls Ravi's prior click risk + the CEO ₹5L dual-approval policy.
3. Open the **Learning Curve** dashboard: point out the gap between the flat **68.8% Memory OFF** line and the plunging **6.2% Memory ON** curve, plus **20.6 hours / ₹18,540 saved** and **96.8% campaign accuracy**.

## Act 4: Ask the Memory (`Reflect`) (2:45 – 3:00)
1. Open the **Memory Bank** tab, run a `Reflect` query: *"Which legitimate vendors have DKIM quirks and which campaigns targeted Finance?"*
2. Close with: *"Stateless AI resets every morning. HindSOC compounds every day."*
