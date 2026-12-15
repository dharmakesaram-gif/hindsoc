# HindSOC API Contract

Base URL: `http://localhost:8000/api`

- `GET /api/health` → `{ status, memory_backend: "hindsight"|"local", llm_backend: "groq"|"fallback", groq_model, alerts_loaded, memories_count }`
- `GET /api/alerts?day=1..21&verdict=MALICIOUS|SUSPICIOUS|SAFE` → `EmailAlert[]`
- `GET /api/alerts/{id}` → `EmailAlert`
- `POST /api/triage/{id}?use_memory=true|false` → `TriageResult`
- `POST /api/verdict/{id}` body `{ verdict, reason, analyst }` → `{ status, alert_id, verdict, memories_created }`
- `GET /api/memory?q=&bank=all|verdicts|campaigns|users|org-context&limit=100` → `MemoryRecord[]`
- `POST /api/memory/reflect` body `{ query, bank }` → `{ query, bank, reflection }`
- `POST /api/memory/reset` → `{ status: "reset" }`
- `POST /api/demo/seed?days_to_learn=5` → `{ status, org_memories, days_learned, verdicts_retained, total_memories }`
- `POST /api/simulate` body `{ days: 21, use_memory: null, mode: "local"|"live" }` → `SimulationSummary`
- `GET /api/metrics` → `SimulationSummary`
