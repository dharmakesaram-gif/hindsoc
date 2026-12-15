# HindSOC — 2-Minute Video Script

**[0:00–0:20] Problem**
*(Screen: SOC queue full of red/amber alerts)*
"SOC analysts spend up to 70% of their shift closing the exact same false positives — legitimate vendors with misconfigured DKIM, courier alerts, and monthly payroll notices. Stateless AI tools forget yesterday's verdict the moment a new email arrives."

**[0:20–0:50] Solution & Architecture**
*(Screen: HindSOC UI + Memory ON/OFF toggle)*
"Meet **HindSOC** — a phishing triage agent powered by **Vectorize Hindsight**. Whenever an analyst resolves an alert, HindSOC retains the verdict, technical rationale, campaign ASN, and user context into Hindsight's memory banks."

**[0:50–1:30] Live Before/After Demo**
*(Screen: Click `tallybilling.in` alert → click Compare Memory OFF vs ON)*
"Look at the same Tally invoice side by side. With **Memory OFF**, the agent sees `DKIM=FAIL` + urgency and flags it `MALICIOUS`. With **Memory ON**, it recalls Analyst Priya's Day 1 verdict, cites the exact memory ID, and safely auto-closes it in milliseconds. Meanwhile, on a rotating GST phishing wave, Memory ON catches the ASN and links it straight to `CAMP-GST-NOTICE`."

**[1:30–2:00] Results & Close**
*(Screen: Learning Curve chart + Reflect box)*
"Across 21 days and 462 alerts, Memory ON cuts false positives from **68.8% down to 6.2%** with **100% auto-close precision**, **96.8% campaign link accuracy**, and **20.6 analyst hours saved**. Stateless bots guess; HindSOC remembers."
