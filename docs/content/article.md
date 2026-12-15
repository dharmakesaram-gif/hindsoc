# Why Stateless SOC Bots Fail — And How We Built a Phishing Triage Agent That Learns From Hindsight

Every security engineer knows the soul-crushing ritual of Tier-1/Tier-2 SOC triage.

A monthly invoice arrives from your accounting vendor (`tallybilling.in`). Their legacy SMTP relay fails DKIM. The subject says *"Overdue Tax Invoice — Action Required."* Your SOAR playbook or stateless LLM flags it as **SUSPICIOUS**. An analyst spends 6 minutes checking it, mutters *"it's Tally again,"* and closes it.

Tomorrow, the exact same thing happens. Next week, it happens again.

Stateless AI chatbots and rigid rule engines suffer from **corporate amnesia**. They treat every alert as if it is the first email the organization has ever received.

## Making Memory the Brain, Not a Chat Log

For the **AI Agents That Learn Using Hindsight** hackathon, we built **HindSOC** — an enterprise phishing triage agent powered by **Vectorize Hindsight** and **Groq** (`openai/gpt-oss-120b`).

Instead of stuffing raw logs into a prompt, HindSOC maintains four living memory categories inside Hindsight:
1. **`verdicts`**: Analyst resolutions and the exact technical *why* (e.g., *"billing@tallybilling.in fails DKIM on AS13335, safe vendor"*).
2. **`campaigns`**: Attacker infrastructure fingerprints (ASNs, lookalike patterns, lure themes, target departments).
3. **`users`**: Employee risk context (who previously clicked a payroll simulation or handles high-risk wire approvals).
4. **`org-context`**: Business reality (CEO identity, ₹5,00,000 dual sign-off wire policies, approved vendors).

## What Changed Over 21 Simulated Days (462 Alerts)

We benchmarked HindSOC across 21 days of realistic enterprise telemetry (including 4 quirky legitimate vendors and 4 rotating phishing campaigns) with **Memory OFF vs Memory ON**:

- **False-Positive Rate:** Dropped from **68.8% (Memory OFF)** to **6.2% (Memory ON)** by Day 21.
- **Auto-Close Precision:** **100.0%** (zero malicious emails were ever auto-closed).
- **Campaign Linking Across Rotating Domains:** **96.8% accuracy with Memory ON** vs **0.0% without memory**.
- **Analyst Capacity Recovered:** **20.6 hours (₹18,540)** saved for a single mid-market team in 3 weeks.

## The Takeaway

The biggest unlock in enterprise AI agents isn't a bigger context window — it's **compounding memory**. When your agent learns from every *"no, that's a false positive"* just like a senior SOC analyst does, alert fatigue stops being a permanent tax.
