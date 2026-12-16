🚨 Stateless AI security bots have corporate amnesia.

Vectra AI's *State of Threat Detection* research shows analysts consider **83% of daily SOC alerts to be false positives**, while **73% of teams** in SANS surveys cite false positives as their #1 detection challenge:
→ A legitimate billing vendor whose DKIM has been broken since 2022
→ A courier alert using a bit.ly link
→ An urgent payroll reminder from HR

So for the **AI Agents That Learn Using Hindsight** hackathon, I built **HindSOC** — a phishing triage AI agent that learns from analyst verdicts, explains every score shift, and defends its own memory against poisoning.

Instead of resetting every morning, HindSOC uses **Vectorize Hindsight** (`retain`, `recall`, `reflect`, plus `invalidate`/Forget) across 4 memory categories:
✅ **Analyst Verdicts + Auth Pinning:** Auto-closes repeat vendor false positives *only* when domain + ASN + SPF/DKIM match (`MEMORY CONFLICT` blocks rogue ASNs or `.exe` spoofs)
✅ **Campaign Timeline:** Links rotating lookalike domains back to prior phishing waves across 5 multi-wave campaigns
✅ **User Risk & Org Policy:** Escalates high-risk targets and CEO wire-transfer BEC
✅ **Explainability & MCP:** `Memory Impact` score breakdown, one-click Executive SOC Brief, and a stdio MCP server (`mcp_server.py`) for desktop agent workflows like Band AI

📊 **21-Day Offline Replay Benchmark (495 alerts, LocalMemoryStore + deterministic reasoner, with Day-10 new vendor & Day-15 new campaign):**
• Day-21 False-Positive Rate: **61.9% (OFF) → 4.8% (ON)** (-57.1 pts)
• False-Negative Rate: **0.0%** (100% auto-close precision)
• Avg Campaign Link Accuracy: **0.0% → 95.7%**
• Analyst Time Reclaimed: **21.6 hrs (₹19,440)**

Built with FastAPI, Python MCP SDK, React, TypeScript, Recharts, Groq, and Vectorize Hindsight.

What's the #1 repetitive false positive your team wishes an AI agent would just *remember* — safely? 👇

#CyberSecurity #AIAgents #SOC #Hindsight #Vectorize #MCP #InfoSec #BuildInPublic
