from __future__ import annotations

import re
from urllib.parse import urlparse
from app.models import EmailAlert, ForensicsFindings

PROTECTED_DOMAINS = [
    "northwindfinserv.in",
    "tallysolutions.com",
    "tallybilling.in",
    "zoho.in",
    "zohopayroll.in",
    "gst.gov.in",
    "microsoft.com",
    "office365.com",
    "razorpay.com",
    "hdfcbank.com",
    "delhivery.com",
    "bluedart.com",
    "icicibank.com",
]

SHORTENER_DOMAINS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "rb.gy",
    "goo.gl",
    "ow.ly",
    "is.gd",
    "cutt.ly",
}

SUSPICIOUS_TLDS = {".xyz", ".top", ".click", ".icu", ".tk", ".pw", ".buzz", ".loan"}

RISKY_EXTENSIONS = (
    ".exe",
    ".scr",
    ".js",
    ".vbs",
    ".bat",
    ".cmd",
    ".ps1",
    ".xlsm",
    ".docm",
    ".hta",
    ".iso",
    ".html",
)

URGENCY_WORDS = [
    "urgent",
    "immediately",
    "action required",
    "within 2 hours",
    "within 24 hours",
    "suspended",
    "locked",
    "final notice",
    "overdue",
    "penalty",
    "confidential",
    "do not share",
    "expire today",
    "verify now",
]

PAYMENT_WORDS = [
    "wire transfer",
    "neft",
    "rtgs",
    "imps",
    "upi",
    "invoice",
    "gst",
    "payroll",
    "bank details",
    "beneficiary",
    "remittance",
    "payment",
    "salary",
    "tds",
    "crore",
    "lakh",
]


def levenshtein_distance(a: str, b: str) -> int:
    """Compute Levenshtein edit distance between two strings."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _extract_domain(email_addr: str) -> str:
    if "@" in email_addr:
        return email_addr.split("@", 1)[1].strip().lower()
    return email_addr.strip().lower()


def detect_lookalike(sender_domain: str) -> tuple[str | None, int | None]:
    """Check if sender_domain is a lookalike of a protected org or vendor domain."""
    dom = sender_domain.lower().strip()
    if dom in PROTECTED_DOMAINS:
        return None, None

    dom_label = dom.split(".")[0]
    best_target: str | None = None
    best_dist: int | None = None

    for target in PROTECTED_DOMAINS:
        target_label = target.split(".")[0]
        # Exact label match on different TLD (e.g. northwindfinserv.co)
        if dom_label == target_label and dom != target:
            return target, 1

        # Substring spoofing like gst-portal-in or microsoft-verify or northwlnd-finserv
        dist_full = levenshtein_distance(dom, target)
        dist_label = levenshtein_distance(dom_label, target_label)
        if 1 <= dist_label <= 2 and len(target_label) >= 5:
            if best_dist is None or dist_label < best_dist:
                best_target = target
                best_dist = dist_label
        elif 1 <= dist_full <= 3:
            if best_dist is None or dist_full < best_dist:
                best_target = target
                best_dist = dist_full
        elif (
            ("northw" in dom_label or "n0rth" in dom_label)
            and dom != "northwindfinserv.in"
        ):
            return "northwindfinserv.in", 2
        elif (
            ("gst-" in dom_label or "gstportal" in dom_label)
            and dom != "gst.gov.in"
        ):
            return "gst.gov.in", 2
        elif (
            ("m365" in dom_label or "microsoft" in dom_label or "office365" in dom_label)
            and dom not in ("microsoft.com", "office365.com")
        ):
            return "microsoft.com", 2
        elif (
            ("zoho" in dom_label or "payro11" in dom_label)
            and dom not in ("zoho.in", "zohopayroll.in")
        ):
            return "zohopayroll.in", 2

    return best_target, best_dist


def analyze_email(alert: EmailAlert) -> ForensicsFindings:
    """Extract deterministic security & forensic features from an email alert."""
    risk_signals: list[str] = []
    score = 0.08  # base noise

    sender_dom = alert.sender_domain.lower().strip()
    is_new_domain = alert.domain_age_days < 45

    if alert.spf in ("FAIL", "SOFTFAIL"):
        score += 0.20 if alert.spf == "FAIL" else 0.14
        risk_signals.append(f"SPF {alert.spf} for {sender_dom}")
    elif alert.spf == "NONE":
        score += 0.10
        risk_signals.append(f"No SPF record for {sender_dom}")

    if alert.dkim in ("FAIL", "NONE"):
        score += 0.24 if alert.dkim == "FAIL" else 0.14
        risk_signals.append(f"DKIM {alert.dkim} on {sender_dom}")

    if alert.dmarc in ("FAIL", "NONE"):
        score += 0.16 if alert.dmarc == "FAIL" else 0.08
        risk_signals.append(f"DMARC {alert.dmarc}")

    if is_new_domain:
        score += 0.22
        risk_signals.append(f"Newly registered domain ({alert.domain_age_days} days old)")

    lookalike_target, lookalike_dist = detect_lookalike(sender_dom)
    if lookalike_target:
        score += 0.30
        risk_signals.append(
            f"Lookalike domain spoofing {lookalike_target} (edit distance {lookalike_dist})"
        )

    reply_to_mismatch = False
    if alert.reply_to:
        reply_dom = _extract_domain(alert.reply_to)
        if reply_dom and reply_dom != sender_dom:
            reply_to_mismatch = True
            score += 0.20
            risk_signals.append(
                f"Reply-To mismatch: {reply_dom} != {sender_dom}"
            )

    suspicious_urls: list[str] = []
    has_ip_url = False
    has_shortener_url = False
    has_punycode_url = False
    ip_re = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")

    for u in alert.urls:
        parsed = urlparse(u)
        host = (parsed.hostname or "").lower()
        flagged = False
        if ip_re.match(host):
            has_ip_url = True
            flagged = True
            risk_signals.append(f"Raw IP URL detected: {u}")
        if host in SHORTENER_DOMAINS:
            has_shortener_url = True
            flagged = True
            risk_signals.append(f"URL shortener used: {host}")
        if "xn--" in host:
            has_punycode_url = True
            flagged = True
            risk_signals.append(f"Punycode/IDN URL host: {host}")
        if any(host.endswith(tld) for tld in SUSPICIOUS_TLDS):
            flagged = True
            risk_signals.append(f"Suspicious TLD in URL: {host}")
        if host and host != sender_dom and not host.endswith("." + sender_dom):
            if any(k in host for k in ("login", "verify", "secure", "portal", "auth", "pay")):
                flagged = True
                risk_signals.append(f"External credential/payment URL host: {host}")
        if flagged:
            suspicious_urls.append(u)

    if suspicious_urls:
        score += min(0.28, 0.14 * len(suspicious_urls))

    risky_attachments: list[str] = []
    for att in alert.attachments:
        low = att.lower()
        parts = low.split(".")
        is_double_ext = len(parts) >= 3 and parts[-2] in ("pdf", "doc", "docx", "xls", "xlsx", "txt")
        if is_double_ext or any(low.endswith(ext) for ext in RISKY_EXTENSIONS):
            risky_attachments.append(att)
            risk_signals.append(f"High-risk attachment: {att}")
        elif low.endswith(".zip") or low.endswith(".rar"):
            risky_attachments.append(att)
            risk_signals.append(f"Archive attachment requires inspection: {att}")

    if risky_attachments:
        score += 0.22

    text_blob = f"{alert.subject} {alert.body}".lower()
    urgency_hits = [w for w in URGENCY_WORDS if w in text_blob]
    payment_hits = [w for w in PAYMENT_WORDS if w in text_blob]

    if urgency_hits:
        score += min(0.18, 0.08 + 0.04 * len(urgency_hits))
        risk_signals.append(f"Urgency language: {', '.join(urgency_hits[:3])}")
    if payment_hits:
        score += min(0.16, 0.06 + 0.03 * len(payment_hits))
        risk_signals.append(f"Financial/payment lure terms: {', '.join(payment_hits[:3])}")

    baseline_score = round(min(0.99, max(0.01, score)), 3)

    return ForensicsFindings(
        spf_status=alert.spf,
        dkim_status=alert.dkim,
        dmarc_status=alert.dmarc,
        domain_age_days=alert.domain_age_days,
        is_newly_registered=is_new_domain,
        lookalike_target=lookalike_target,
        lookalike_distance=lookalike_dist,
        reply_to_mismatch=reply_to_mismatch,
        suspicious_urls=suspicious_urls,
        has_ip_url=has_ip_url,
        has_shortener_url=has_shortener_url,
        has_punycode_url=has_punycode_url,
        risky_attachments=risky_attachments,
        urgency_keywords=urgency_hits,
        payment_keywords=payment_hits,
        risk_signals=risk_signals,
        baseline_score=baseline_score,
    )
