# HindSOC — 2-Minute Video Script

**[0:00–0:20] Problem**
*(Screen: SOC queue full of red/amber alerts)*
"According to Vectra AI, analysts say **83% of daily SOC alerts are false positives** — legitimate vendors with broken DKIM, courier tracking links, and monthly payroll notices. Stateless AI tools forget yesterday's verdict the moment a new email arrives."

**[0:20–0:50] Solution, Architecture & Poisoning Defense**
*(Screen: HindSOC UI + Memory ON/OFF split panel + Memory Impact Bar)*
"Meet **HindSOC** — a phishing triage agent powered by **Vectorize Hindsight** and **Groq**, plus a stdio MCP server for desktop agent workflows. Whenever an analyst resolves an alert, HindSOC retains the verdict, auth fingerprint, campaign ASN, and user risk into Hindsight — while blocking prompt-injected SAFE memories and flagging `MEMORY CONFLICT` if an approved domain ever arrives from a rogue ASN."

**[0:50–1:30] Live Before/After Demo & Campaigns**
*(Screen: Click `tallybilling.in` alert → Compare Memory OFF vs ON → Switch to Campaigns tab)*
"Look at the same Tally invoice side by side. With **Memory OFF**, the agent sees `DKIM=FAIL` + urgency and flags it `MALICIOUS`. With **Memory ON**, it recalls Analyst Priya's verdict, shows the exact `Memory Impact` drop from `0.62` to `0.06`, and safely auto-closes it. On the **Campaigns** timeline, rotating domains like `gst-portal-in.co` and `gst-compliance-gov.co` link back to `CAMP-GST-NOTICE` by shared ASN."

**[1:30–2:00] Offline Replay Results, SOC Brief & Close**
*(Screen: Learning Curve chart + Generate SOC Brief + Memory Bank Forget/Reflect)*
"In our 21-day offline replay across 495 alerts — including a brand-new Day-10 vendor, a Day-15 campaign, and noisy analyst behavior — Memory ON cuts Day-21 false positives from **61.9% down to 4.8%** with **0% false negatives**, **95.7% campaign link accuracy**, and **21.6 analyst hours saved**. And with one click, analysts can Forget stale memories or generate an executive SOC Brief. Stateless bots guess; HindSOC remembers."
