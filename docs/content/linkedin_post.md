🚨 Stateless AI security bots have corporate amnesia.

Every day, SOC teams re-investigate the exact same false positives:
→ A legitimate billing vendor whose DKIM has been broken since 2022
→ A courier alert using a bit.ly link
→ An urgent payroll reminder from HR

So for the Vectorize Hindsight Hackathon, I built **HindSOC** — a phishing triage AI agent that actually learns from analyst verdicts over time.

Instead of resetting every morning, HindSOC uses **Hindsight** (`retain`, `recall`, `reflect`) across 4 memory layers:
✅ **Analyst Verdicts:** Remembers approved vendor quirks and auto-closes repeat false positives with full citation
✅ **Campaign Fingerprints:** Links rotating lookalike domains back to prior phishing waves by ASN & lure
✅ **User Risk History:** Flags high-risk targets (e.g., repeat Finance clickers)
✅ **Org Policy Context:** Catches CEO wire-transfer BEC that violates dual-approval rules

📊 **21-Day Benchmark (Memory OFF vs Memory ON):**
• False-Positive Rate: **68.8% → 6.2%**
• Auto-Close Precision: **100%**
• Campaign Link Accuracy: **0% → 96.8%**
• Analyst Time Saved: **20.6 hrs (₹18,540)** on 462 alerts

Built with FastAPI, React, TypeScript, Recharts, Groq, and Vectorize Hindsight.

What's the #1 repetitive false positive your team wishes an AI agent would just *remember*? 👇

#CyberSecurity #AIAgents #SOC #Hindsight #Vectorize #InfoSec #BuildInPublic
