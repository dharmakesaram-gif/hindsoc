# HindSOC API Contract

Base URL: `http://localhost:8000/api`

## Core Endpoints

- `GET /api/health` → `{ status, memory_backend: "hindsight"|"local", llm_backend: "groq"|"fallback", groq_model, alerts_loaded, memories_count }`
- `GET /api/alerts?day=1..21&verdict=MALICIOUS|SUSPICIOUS|SAFE` → `EmailAlert[]`
- `GET /api/alerts/{id}` → `EmailAlert`
- `POST /api/triage/{id}?use_memory=true|false` → `TriageResult`
  - Does **not** rewrite `alerts_21d.json` on triage (updates in-memory alert state only).
  - Returns `404` if `{id}` does not exist.
- `POST /api/verdict/{id}` body `{ verdict, reason, analyst }` → `{ status, alert_id, verdict, memories_created }`
  - Explicit analyst verdicts are the **only** source allowed to create `SAFE` memories.
- `GET /api/memory?q=&bank=all|verdicts|campaigns|users|org-context&limit=100` → `MemoryRecord[]`
- `DELETE /api/memory/{id}` → `{ status: "deleted", memory_id, hindsight_synced: bool }`
  - Removes from local store (returning `404` in local mode if missing); best-effort invalidates on Hindsight via `client.memory.update_memory(..., state="invalidated")` (or `delete_memory` if exposed).
- `POST /api/memory/reflect` body `{ query, bank }` → `{ query, bank, reflection }`
- `POST /api/memory/reset` → `{ status: "reset" }`
- `POST /api/demo/seed?days_to_learn=5` → `{ status, org_memories, days_learned, verdicts_retained, total_memories }`
- `POST /api/simulate` body `{ days: 21, use_memory: null, mode: "local"|"live" }` → `SimulationSummary`
- `GET /api/metrics` → `SimulationSummary`
- `GET /api/campaigns` → `CampaignTimeline[]`
- `GET /api/report/brief` → `{ markdown: str, generated_at: str, engine: str }`

## Key Response Schemas

### `TriageResult`

```json
{
  "alert_id": "ALT-D01-001",
  "use_memory": true,
  "verdict": "SAFE",
  "confidence": 0.95,
  "reasoning": "...",
  "cited_memory_ids": ["mem-..."],
  "campaign_link": null,
  "recommended_action": "...",
  "auto_close": true,
  "memory_conflict": false,
  "conflict_reason": null,
  "memory_impact": {
    "baseline_score": 0.62,
    "final_score": 0.06,
    "contributions": [
      {
        "memory_id": "mem-...",
        "delta": -0.56,
        "reason": "Verified SAFE vendor auth fingerprint (tallybilling.in, AS13335 Cloudflare Inc, SPF=PASS, DKIM=FAIL)"
      }
    ]
  },
  "memories_used": [],
  "forensics": {},
  "llm_mode": "fallback",
  "memory_mode": "local"
}
```

- **Memory-poisoning defense**: `auto_close` is allowed **only** when `sender_domain`, `sender_asn`, `SPF`, and `DKIM` all match an analyst-created `SAFE` memory and there are no hard malicious indicators (lookalike, newly registered domain, IP URL, punycode URL, risky attachment). On any mismatch or threat indicator, `auto_close` is forced `false`, `memory_conflict` is `true`, and `conflict_reason` explains the block.

### `SimulationSummary` & `DailyMetric`

- `SimulationSummary`: `{ days, engine, on_metrics, off_metrics, total_hours_saved, total_inr_saved, day1_fp_rate_on, day21_fp_rate_on, day1_fp_rate_off, day21_fp_rate_off, avg_fn_rate_on, avg_fn_rate_off, avg_campaign_accuracy_on, avg_campaign_accuracy_off }`
  - `engine`: `"offline-replay: local memory + deterministic reasoner"` or `"live: hindsight + groq"`
- `DailyMetric`: `{ day, total_alerts, benign_count, malicious_count, false_positives, false_positive_rate, false_negatives, false_negative_rate, auto_closed_count, auto_close_precision, analyst_touches, analyst_minutes, campaign_alerts, campaigns_linked, campaign_link_accuracy, inr_cost }`

### `CampaignTimeline` (`GET /api/campaigns`)

```json
[
  {
    "campaign_id": "CAMP-GST-NOTICE",
    "name": "GST Section 73 Penalty Malware",
    "total_alerts": 28,
    "linked_alerts": 26,
    "waves": [
      {
        "day": 1,
        "sender_domain": "gst-portal-in.co",
        "sender_asn": "AS202422 Aeza International",
        "targets_count": 2,
        "departments": ["Finance", "Operations"],
        "linked": true
      }
    ]
  }
]
```

## MCP Server (`backend/mcp_server.py`) & Band AI Desktop

HindSOC includes a stdio MCP server built with the official Python `mcp` SDK (`backend/mcp_server.py`) exposing 5 tools:

- `triage_email(alert_id, use_memory=True)`
- `submit_verdict(alert_id, verdict, reason, analyst="Band AI Analyst")`
- `recall_memory(query, bank="all", k=6)`
- `reflect_memory(query, bank="all")`
- `soc_brief()`

**Band AI Desktop note**: [Band AI](https://www.band.ai) provides **Band Desktop** (a local coding-agent orchestration workspace) and its own `band-mcp` server (stdio/SSE) for connecting MCP clients. `backend/mcp_server.py` follows the standard MCP stdio transport so it works with any MCP-compatible desktop host (Claude Desktop, Cursor, MCP Inspector, or Band AI workflows supporting stdio MCP servers):

```json
{
  "mcpServers": {
    "hindsoc": {
      "command": "c:\\projects\\hindsoc\\backend\\.venv\\Scripts\\python.exe",
      "args": ["c:\\projects\\hindsoc\\backend\\mcp_server.py"],
      "env": {
        "PYTHONPATH": "c:\\projects\\hindsoc\\backend"
      }
    }
  }
}
```
