# HindSOC — The SOC Phishing Triage Agent That Learns From Analyst Verdicts

> **AI Agents That Learn Using Hindsight**  
> Built for **Northwind Finserv Pvt Ltd** — turning stateless SOC alert fatigue into compounding institutional memory powered by **Vectorize Hindsight** and **Groq**.

---

## Why HindSOC?

Security Operations Centers (SOCs) drown in phishing alerts where **65–75% are false positives**:
- A legitimate vendor (`tallybilling.in`, `zohopayroll.in`, `hdfc-corp-statements.in`) has permanently misconfigured DKIM or uses tracking links.
- Every single day, stateless AI/SOAR rules re-flag the same invoices and waste 6 minutes of Tier-2 analyst time per alert.
- Meanwhile, attackers rotate domains across waves (`gst-portal-in.co` → `gst-compliance-gov.co`) and target repeat high-risk employees (`Ravi Kumar` in Finance).

**HindSOC** makes **Hindsight Memory** the brain of the SOC:
1. **Remembers Analyst Verdicts (`verdicts` bank):** When an analyst marks a vendor pattern SAFE ("Tally billing has DKIM FAIL via legacy AS13335 relay, expected monthly"), HindSOC auto-closes future matching invoices with full memory citation — dropping false positives from **68.8% (Memory OFF)** to **< 7% (Memory ON)** by Day 21.
2. **Links Recurring Campaigns (`campaigns` bank):** Even when attackers rotate lookalike domains, Hindsight's entity + ASN + semantic recall links new waves back to `CAMP-GST-NOTICE`, `CAMP-PAYROLL-NOV`, `CAMP-CEO-BEC`, and `CAMP-M365-HARVEST` (**96.8% link accuracy vs 0.0% without memory**).
3. **Tracks Per-User & Org Context (`users` & `org-context` banks):** Recalls prior click history and corporate dual-approval policies ("CEO wire transfers above ₹5L never happen via solo email").

---

## Architecture

```mermaid
flowchart LR
    A[Email Alert Telemetry] --> B[Deterministic Forensics Engine]
    B --> C{Hindsight Memory ON?}
    C -- Yes --> D[Hindsight Recall: verdicts, campaigns, users, org-context]
    C -- No --> E[Stateless Baseline]
    D --> F[Groq LLM / Fallback Reasoner]
    E --> F
    F --> G[Triage Verdict + Cited Memory IDs + Campaign Link]
    G --> H[SOC Console UI: Memory ON vs OFF + Learning Curve]
    H --> I[Analyst Verdict Feedback]
    I --> J[Hindsight Retain -> Compounding Memory]
    J --> D
```

---

## Quick Start

### 1. Configure Environment (Optional for Cloud Mode, Works Out-of-the-Box Locally)
Copy `.env.example` to `.env` in the repo root:
```env
# Get $50 free Hindsight Cloud credits with promo code MEMHACK1218 at https://ui.hindsight.vectorize.io
HINDSIGHT_API_KEY=your_hindsight_api_key
HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io
HINDSIGHT_BANK_ID=hindsoc-northwind

# Free Groq API key at https://console.groq.com
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
GROQ_FALLBACK_MODEL=qwen/qwen3-32b

MEMORY_BACKEND=auto
```
> Without API keys, `MEMORY_BACKEND=auto` seamlessly runs using the built-in persistent TF-IDF `LocalMemoryStore` and deterministic fallback reasoner so every demo feature works offline too. Once you add `HINDSIGHT_API_KEY` and `GROQ_API_KEY`, the header badge switches live to **Hindsight Cloud + Groq**.

### 2. Run Backend & Frontend
- **One-click on Windows:** double-click `start.bat`
- **Or manually:**
  ```powershell
  # Terminal 1 (Backend)
  cd backend
  .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

  # Terminal 2 (Frontend)
  cd frontend
  npm run dev
  ```
Open **http://localhost:5173**.

### 3. Run Tests
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

---

## Hackathon Submission Checklist
- [x] **Hindsight Memory Integration** (`retain`, `recall`, `reflect`, visible Memory ON/OFF & learning curve) — see [HINDSIGHT.md](./HINDSIGHT.md)
- [x] **Clean GitHub Repository & Tests** (`pytest` + TypeScript production build)
- [x] **Demo Script** — see [docs/demo-script.md](./docs/demo-script.md)
- [x] **Content Deliverables Drafts** (Article, LinkedIn Post, Video Script) — see [docs/content/](./docs/content/)
- [ ] **Download & Run Band AI Desktop** (`https://www.band.ai`)
- [ ] **Add Hindsight Cloud (`MEMHACK1218`) & Groq API Keys** in `.env` before live demo
- [ ] **Record Demo Video & Publish Content Deliverables**
