from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


VerdictType = Literal["MALICIOUS", "SUSPICIOUS", "SAFE"]


class EmailAlert(BaseModel):
    id: str
    day: int
    timestamp: str
    sender_name: str
    sender_email: str
    sender_domain: str
    reply_to: Optional[str] = None
    recipient_name: str
    recipient_email: str
    recipient_dept: str
    subject: str
    body: str
    urls: list[str] = Field(default_factory=list)
    attachments: list[str] = Field(default_factory=list)
    spf: Literal["PASS", "FAIL", "SOFTFAIL", "NONE"] = "PASS"
    dkim: Literal["PASS", "FAIL", "NONE"] = "PASS"
    dmarc: Literal["PASS", "FAIL", "NONE"] = "PASS"
    domain_age_days: int = 365
    sender_asn: str = "AS15169 Google LLC"
    ground_truth: VerdictType
    ground_truth_reason: str
    campaign_id: Optional[str] = None
    scenario_tag: str = "normal"
    analyst_verdict: Optional[VerdictType] = None
    analyst_reason: Optional[str] = None
    analyst_name: Optional[str] = None
    triaged_verdict: Optional[VerdictType] = None
    auto_closed: bool = False


class ForensicsFindings(BaseModel):
    spf_status: str
    dkim_status: str
    dmarc_status: str
    domain_age_days: int
    is_newly_registered: bool
    lookalike_target: Optional[str] = None
    lookalike_distance: Optional[int] = None
    reply_to_mismatch: bool
    suspicious_urls: list[str] = Field(default_factory=list)
    has_ip_url: bool = False
    has_shortener_url: bool = False
    has_punycode_url: bool = False
    risky_attachments: list[str] = Field(default_factory=list)
    urgency_keywords: list[str] = Field(default_factory=list)
    payment_keywords: list[str] = Field(default_factory=list)
    risk_signals: list[str] = Field(default_factory=list)
    baseline_score: float = Field(ge=0.0, le=1.0)


class MemoryRecord(BaseModel):
    id: str
    bank: str
    text: str
    score: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: str = ""
    memory_type: str = "experience"


class MemoryContribution(BaseModel):
    memory_id: str
    delta: float
    reason: str


class MemoryImpact(BaseModel):
    baseline_score: float = Field(ge=0.0, le=1.0)
    final_score: float = Field(ge=0.0, le=1.0)
    contributions: list[MemoryContribution] = Field(default_factory=list)


class TriageResult(BaseModel):
    alert_id: str
    use_memory: bool
    verdict: VerdictType
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str
    cited_memory_ids: list[str] = Field(default_factory=list)
    campaign_link: Optional[str] = None
    recommended_action: str
    auto_close: bool = False
    memory_conflict: bool = False
    conflict_reason: Optional[str] = None
    memory_impact: MemoryImpact
    memories_used: list[MemoryRecord] = Field(default_factory=list)
    forensics: ForensicsFindings
    llm_mode: str = "fallback"
    memory_mode: str = "local"


class VerdictSubmission(BaseModel):
    verdict: VerdictType
    reason: str
    analyst: str = "Priya Sharma"


class ReflectRequest(BaseModel):
    query: str
    bank: str = "all"


class SimulateRequest(BaseModel):
    days: int = Field(default=21, ge=1, le=21)
    use_memory: Optional[bool] = None
    mode: Literal["local", "live"] = "local"


class DailyMetric(BaseModel):
    day: int
    total_alerts: int
    benign_count: int
    malicious_count: int
    false_positives: int
    false_positive_rate: float
    false_negatives: int
    false_negative_rate: float = 0.0
    auto_closed_count: int
    auto_close_precision: float
    analyst_touches: int
    analyst_minutes: float
    campaign_alerts: int
    campaigns_linked: int
    campaign_link_accuracy: float
    inr_cost: float


class SimulationSummary(BaseModel):
    days: int
    engine: str = "offline-replay: local memory + deterministic reasoner"
    on_metrics: list[DailyMetric]
    off_metrics: list[DailyMetric]
    total_hours_saved: float
    total_inr_saved: float
    day1_fp_rate_on: float
    day21_fp_rate_on: float
    day1_fp_rate_off: float
    day21_fp_rate_off: float
    avg_fn_rate_on: float = 0.0
    avg_fn_rate_off: float = 0.0
    avg_campaign_accuracy_on: float
    avg_campaign_accuracy_off: float


class CampaignWave(BaseModel):
    day: int
    sender_domain: str
    sender_asn: str
    targets_count: int
    departments: list[str] = Field(default_factory=list)
    linked: bool = False


class CampaignTimeline(BaseModel):
    campaign_id: str
    name: str
    total_alerts: int
    linked_alerts: int
    waves: list[CampaignWave] = Field(default_factory=list)


class SocBriefResponse(BaseModel):
    markdown: str
    generated_at: str
    engine: str
