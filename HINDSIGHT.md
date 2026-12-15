# How HindSOC Uses Vectorize Hindsight Memory

Hindsight (`hindsight-client`) is the core intelligence layer of HindSOC — not an add-on chat history.

## 1. Memory Banks & Categories
HindSOC organizes organizational security knowledge across four semantic categories inside the `hindsoc-northwind` Hindsight memory bank (tagged via `tags=[bank]` and structured `metadata`):

| Category Tag | What Gets Retained | Example Fact |
|---|---|---|
| `verdicts` | Analyst triage decisions & technical rationale | *"Analyst Priya marked email from billing@tallybilling.in (DKIM=FAIL, SPF=PASS, AS13335) as SAFE on 2026-11-26: legacy mail relay lacks DKIM; monthly GST invoices are expected."* |
| `campaigns` | Confirmed phishing infrastructure, ASNs, lures, target depts | *"Confirmed MALICIOUS campaign CAMP-GST-NOTICE: sender notices@gst-portal-in.co, AS202422 Aeza International, double-extension .pdf.exe, targeting Finance/Operations."* |
| `users` | Employee risk & targeting history | *"Ravi Kumar (ravi.kumar@northwindfinserv.in, Finance) clicked a simulated payroll lure in Nov 2026 and was targeted by CAMP-CEO-BEC."* |
| `org-context` | Approved vendors, executives, financial approval rules | *"CEO is Vikramaditya Rao. Wire transfers above ₹5,00,000 require dual Finance sign-off in Slack, never solo urgent email."* |

## 2. The Three Hindsight Operations in HindSOC
1. **RETAIN (`POST /api/verdict/{id}` & `POST /api/demo/seed`):**
   Every analyst verdict is retained into Hindsight immediately. When an analyst marks an alert `MALICIOUS`, HindSOC extracts and retains both the verdict and a structured campaign fingerprint + targeted employee risk note.
2. **RECALL (`POST /api/triage/{id}`):**
   Before classifying an incoming email, HindSOC constructs a multi-entity query (sender address, domain, ASN, URLs, recipient, subject) and retrieves the top-6 relevant memories.
   - **Memory OFF:** skips recall → stateless baseline flags known vendors (`68.8%` false-positive rate) and misses cross-wave campaign links (`0.0%`).
   - **Memory ON:** recalls vendor exceptions (auto-closing safe recurring vendor emails with exact memory citation) and matches rotating attacker infrastructure to prior campaigns (`96.8%` link accuracy).
3. **REFLECT (`POST /api/memory/reflect`):**
   The **"Ask SOC Memory"** console lets security leads synthesize longitudinal insights (e.g., *"Which vendors keep triggering false positives and why?"* or *"Summarize every wave of CAMP-CEO-BEC targeting Finance"*).

## 3. Measured Impact (21-Day Benchmark, 462 Alerts)
- **False Positive Rate:** Drops from **68.8% (Memory OFF)** to **6.2% (Memory ON)** by Day 21 (a **62.6 percentage point reduction**).
- **Auto-Close Precision:** **100.0%** (zero malicious emails auto-closed).
- **Campaign Link Accuracy:** **96.8% (ON)** vs **0.0% (OFF)**.
- **Analyst Workload Saved:** **20.6 hours / ₹18,540 saved** in 21 days for a single mid-market org (₹900/hr Tier-2 analyst benchmark).
