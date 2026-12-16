export type VerdictType = 'MALICIOUS' | 'SUSPICIOUS' | 'SAFE';

export interface EmailAlert {
  id: string;
  day: number;
  timestamp: string;
  sender_name: string;
  sender_email: string;
  sender_domain: string;
  reply_to?: string | null;
  recipient_name: string;
  recipient_email: string;
  recipient_dept: string;
  subject: string;
  body: string;
  urls: string[];
  attachments: string[];
  spf: string;
  dkim: string;
  dmarc: string;
  domain_age_days: number;
  sender_asn: string;
  ground_truth: VerdictType;
  ground_truth_reason: string;
  campaign_id?: string | null;
  scenario_tag: string;
  analyst_verdict?: VerdictType | null;
  analyst_reason?: string | null;
  analyst_name?: string | null;
  triaged_verdict?: VerdictType | null;
  auto_closed: boolean;
}

export interface ForensicsFindings {
  spf_status: string;
  dkim_status: string;
  dmarc_status: string;
  domain_age_days: number;
  is_newly_registered: boolean;
  lookalike_target?: string | null;
  lookalike_distance?: number | null;
  reply_to_mismatch: boolean;
  suspicious_urls: string[];
  has_ip_url: boolean;
  has_shortener_url: boolean;
  has_punycode_url: boolean;
  risky_attachments: string[];
  urgency_keywords: string[];
  payment_keywords: string[];
  risk_signals: string[];
  baseline_score: number;
}

export interface MemoryRecord {
  id: string;
  bank: string;
  text: string;
  score: number;
  metadata: Record<string, unknown>;
  created_at: string;
  memory_type: string;
}

export interface MemoryContribution {
  memory_id: string;
  delta: number;
  reason: string;
}

export interface MemoryImpact {
  baseline_score: number;
  final_score: number;
  contributions: MemoryContribution[];
}

export interface TriageResult {
  alert_id: string;
  use_memory: boolean;
  verdict: VerdictType;
  confidence: number;
  reasoning: string;
  cited_memory_ids: string[];
  campaign_link?: string | null;
  recommended_action: string;
  auto_close: boolean;
  memories_used: MemoryRecord[];
  forensics: ForensicsFindings;
  llm_mode: string;
  memory_mode: string;
  memory_impact?: MemoryImpact | null;
  memory_conflict?: boolean;
  conflict_reason?: string | null;
}

export interface HealthInfo {
  status: string;
  memory_backend: string;
  llm_backend: string;
  groq_model: string;
  alerts_loaded: number;
  memories_count: number;
}

export interface DailyMetric {
  day: number;
  total_alerts: number;
  benign_count: number;
  malicious_count: number;
  false_positives: number;
  false_positive_rate: number;
  false_negatives: number;
  false_negative_rate?: number;
  auto_closed_count: number;
  auto_close_precision: number;
  analyst_touches: number;
  analyst_minutes: number;
  campaign_alerts: number;
  campaigns_linked: number;
  campaign_link_accuracy: number;
  inr_cost: number;
}

export interface SimulationSummary {
  days: number;
  engine?: string;
  on_metrics: DailyMetric[];
  off_metrics: DailyMetric[];
  total_hours_saved: number;
  total_inr_saved: number;
  day1_fp_rate_on: number;
  day21_fp_rate_on: number;
  day1_fp_rate_off: number;
  day21_fp_rate_off: number;
  avg_campaign_accuracy_on: number;
  avg_campaign_accuracy_off: number;
  avg_fn_rate_on?: number;
  avg_fn_rate_off?: number;
  false_negative_rate_on?: number;
  false_negative_rate_off?: number;
}

export interface CampaignWave {
  day: number;
  sender_domain: string;
  sender_asn: string;
  targets_count: number;
  departments: string[];
  linked: boolean;
}

export interface CampaignTimeline {
  campaign_id: string;
  name: string;
  total_alerts: number;
  linked_alerts: number;
  waves: CampaignWave[];
}

export interface SocBriefReport {
  markdown: string;
  generated_at: string;
  engine: string;
}
