from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from app.models import EmailAlert

EMPLOYEES = [
    ("Ravi Kumar", "ravi.kumar@northwindfinserv.in", "Finance"),
    ("Sneha Iyer", "sneha.iyer@northwindfinserv.in", "Finance"),
    ("Arjun Mehta", "arjun.mehta@northwindfinserv.in", "Finance"),
    ("Kavita Deshmukh", "kavita.deshmukh@northwindfinserv.in", "Finance"),
    ("Deepak Joshi", "deepak.joshi@northwindfinserv.in", "Finance"),
    ("Meera Krishnan", "meera.krishnan@northwindfinserv.in", "Finance"),
    ("Suresh Babu", "suresh.babu@northwindfinserv.in", "Finance"),
    ("Neha Kulkarni", "neha.kulkarni@northwindfinserv.in", "Finance"),
    ("Aditi Menon", "aditi.menon@northwindfinserv.in", "HR"),
    ("Rohan Kulkarni", "rohan.kulkarni@northwindfinserv.in", "HR"),
    ("Pooja Hegde", "pooja.hegde@northwindfinserv.in", "HR"),
    ("Siddharth Verma", "siddharth.verma@northwindfinserv.in", "HR"),
    ("Nandini Rao", "nandini.rao@northwindfinserv.in", "HR"),
    ("Divya Sharma", "divya.sharma@northwindfinserv.in", "HR"),
    ("Karthik Subramanian", "karthik.s@northwindfinserv.in", "Engineering"),
    ("Anirudh Nair", "anirudh.nair@northwindfinserv.in", "Engineering"),
    ("Tanvi Kulkarni", "tanvi.k@northwindfinserv.in", "Engineering"),
    ("Pranav Gupta", "pranav.gupta@northwindfinserv.in", "Engineering"),
    ("Shruti Bose", "shruti.bose@northwindfinserv.in", "Engineering"),
    ("Vivek Choudhary", "vivek.c@northwindfinserv.in", "Engineering"),
    ("Harshvardhan Patil", "harsh.patil@northwindfinserv.in", "Engineering"),
    ("Nikhil Bansal", "nikhil.bansal@northwindfinserv.in", "Engineering"),
    ("Ishaan Malhotra", "ishaan.m@northwindfinserv.in", "Engineering"),
    ("Rhea Sen", "rhea.sen@northwindfinserv.in", "Engineering"),
    ("Ananya Nair", "ananya.nair@northwindfinserv.in", "Sales"),
    ("Manish Tiwari", "manish.tiwari@northwindfinserv.in", "Sales"),
    ("Komal Agarwal", "komal.agarwal@northwindfinserv.in", "Sales"),
    ("Varun Kapoor", "varun.kapoor@northwindfinserv.in", "Sales"),
    ("Ritika Jain", "ritika.jain@northwindfinserv.in", "Sales"),
    ("Abhishek Verma", "abhishek.v@northwindfinserv.in", "Sales"),
    ("Swati Mishra", "swati.mishra@northwindfinserv.in", "Sales"),
    ("Gaurav Saxena", "gaurav.saxena@northwindfinserv.in", "Sales"),
    ("Rajesh Pillai", "rajesh.pillai@northwindfinserv.in", "Operations"),
    ("Lakshmi Narayan", "lakshmi.n@northwindfinserv.in", "Operations"),
    ("Amitabh Sinha", "amitabh.sinha@northwindfinserv.in", "Operations"),
    ("Pallavi Chatterjee", "pallavi.c@northwindfinserv.in", "Operations"),
    ("Tarun Bhatia", "tarun.bhatia@northwindfinserv.in", "Operations"),
    ("Kiran Gowda", "kiran.gowda@northwindfinserv.in", "Operations"),
    ("Bhavana Reddy", "bhavana.reddy@northwindfinserv.in", "Operations"),
    ("Sanjay Hegde", "sanjay.hegde@northwindfinserv.in", "Operations"),
]

# Known legitimate vendors with recurring auth quirks (drive false positives without memory!)
QUIRKY_VENDORS = [
    {
        "sender_name": "TallyPrime Cloud Billing",
        "sender_email": "billing@tallybilling.in",
        "sender_domain": "tallybilling.in",
        "reply_to": None,
        "spf": "PASS",
        "dkim": "FAIL",
        "dmarc": "NONE",
        "age": 1420,
        "asn": "AS13335 Cloudflare Inc",
        "depts": ["Finance", "Operations"],
        "subjects": [
            "Tax Invoice #INV-2026-{num}: Action Required - Monthly TallyPrime Renewal (₹{amt})",
            "Overdue Payment Reminder: TallyPrime GST Filing Module Invoice #{num}",
            "Monthly Billing Statement & NEFT Receipt #{num} - ₹{amt}",
        ],
        "bodies": [
            "Dear Finance Team,\n\nPlease find attached your monthly TallyPrime Enterprise GST billing invoice #{num} for ₹{amt}. Payment via NEFT/RTGS is due within 24 hours to avoid auto-renewal interruption.\n\nRegards,\nTallyPrime Cloud Billing",
            "Hello,\n\nYour GST e-Invoicing subscription invoice #{num} (₹{amt}) is generated. Please reconcile payment details in Tally portal.\n\nBilling Desk",
        ],
        "urls": ["https://tallybilling.in/invoices/view"],
        "attachments": ["Tally_Tax_Invoice_2026.pdf"],
        "reason": "Known vendor tallybilling.in always has DKIM FAIL due to legacy mail relay, but SPF passes from AS13335 and invoices are expected monthly.",
    },
    {
        "sender_name": "Zoho Payroll India",
        "sender_email": "alerts@zohopayroll.in",
        "sender_domain": "zohopayroll.in",
        "reply_to": None,
        "spf": "SOFTFAIL",
        "dkim": "FAIL",
        "dmarc": "NONE",
        "age": 1850,
        "asn": "AS14618 Amazon AWS Mumbai",
        "depts": ["HR", "Finance"],
        "subjects": [
            "Urgent: Monthly Salary & TDS Payout Batch #{num} Ready for Approval",
            "Payroll Run Reminder: Form 16 & PF Challan Due Today",
            "Action Required: Zoho Payroll Salary Disbursement ₹{amt}",
        ],
        "bodies": [
            "Hi HR & Finance,\n\nThe December payroll batch #{num} totaling ₹{amt} is queued for approval. Kindly review TDS deductions and confirm disbursement before 5 PM.\n\nZoho Payroll Automated Alerts",
            "Team,\n\nMonthly EPF/ESIC challan statement #{num} is ready. Please verify employee bank details on Zoho Payroll.\n\nPayroll Ops",
        ],
        "urls": ["https://zohopayroll.in/org/northwind/runs"],
        "attachments": [],
        "reason": "Zoho Payroll notification relay sends with SPF SOFTFAIL/DKIM FAIL for automated batch alerts; verified legitimate HR tool for Northwind Finserv.",
    },
    {
        "sender_name": "Delhivery Enterprise Dispatch",
        "sender_email": "dispatch@delhivery-alerts.in",
        "sender_domain": "delhivery-alerts.in",
        "reply_to": None,
        "spf": "PASS",
        "dkim": "NONE",
        "dmarc": "NONE",
        "age": 890,
        "asn": "AS16509 Amazon AWS",
        "depts": ["Operations", "Sales"],
        "subjects": [
            "Urgent Shipment Hold: AWB #{num} Requires Address Verification",
            "Courier Manifest & COD Remittance Invoice #{num} - ₹{amt}",
            "Final Notice: Package Pickup Scheduled Today AWB #{num}",
        ],
        "bodies": [
            "Hello Operations,\n\nAWB #{num} containing KYC hardware tokens is scheduled for delivery today. Track live status here: https://bit.ly/dlv-track-{num}\n\nDelhivery Enterprise",
            "Hi,\n\nMonthly courier COD remittance invoice #{num} for ₹{amt} has been processed. Track parcel batch: https://bit.ly/dlv-batch-{num}\n\nDelhivery Support",
        ],
        "urls": ["https://bit.ly/dlv-track-409"],
        "attachments": [],
        "reason": "Authorized courier partner delhivery-alerts.in lacks DKIM signing and uses bit.ly tracking links; safe operational alert.",
    },
    {
        "sender_name": "HDFC Corporate Desk",
        "sender_email": "noreply@hdfc-corp-statements.in",
        "sender_domain": "hdfc-corp-statements.in",
        "reply_to": "corp.support@hdfcbank.com",
        "spf": "PASS",
        "dkim": "FAIL",
        "dmarc": "NONE",
        "age": 2100,
        "asn": "AS9498 Bharti Airtel",
        "depts": ["Finance"],
        "subjects": [
            "Urgent: Corporate NEFT/RTGS Daily Statement #{num} - ₹{amt}",
            "HDFC Bank Beneficiary Limit Alert & Payment Confirmation #{num}",
        ],
        "bodies": [
            "Dear Corporate Customer,\n\nAn RTGS payment batch #{num} of ₹{amt} was settled on your Northwind Finserv current account. Reply to corp.support@hdfcbank.com if reconciliation is needed.\n\nHDFC Corporate Desk",
        ],
        "urls": ["https://hdfcbank.com/corporate/login"],
        "attachments": ["Statement_Dec2026.zip"],
        "reason": "Legitimate HDFC corporate statement relay uses secondary domain hdfc-corp-statements.in with reply-to hdfcbank.com and zip statements; confirmed safe by Finance.",
    },
]

# New legitimate vendor onboarded on Day 10 (causes realistic Memory ON FP dip & recovery)
NEW_DAY10_VENDOR = {
    "sender_name": "Razorpay Invoice Relay",
    "sender_email": "noreply@razorpay-invoices.in",
    "sender_domain": "razorpay-invoices.in",
    "reply_to": None,
    "spf": "PASS",
    "dkim": "FAIL",
    "dmarc": "NONE",
    "age": 640,
    "asn": "AS16509 Amazon AWS",
    "depts": ["Finance", "Operations"],
    "subjects": [
        "Urgent: RazorpayX GST Payout Invoice #{num} - ₹{amt}",
        "Action Required: Razorpay Merchant Settlement Advice #{num} (₹{amt})",
    ],
    "bodies": [
        "Dear Finance Team,\n\nYour RazorpayX merchant invoice #{num} for ₹{amt} is ready. Please verify NEFT settlement status within 24 hours in the portal.\n\nRazorpay Invoice Relay",
    ],
    "urls": ["https://razorpay-invoices.in/statements"],
    "attachments": ["Razorpay_Invoice.pdf"],
    "reason": "Newly onboarded Razorpay invoicing relay (Day 10+) sends with DKIM FAIL via PDF mailer; SPF passes from AS16509 Amazon AWS.",
}

CLEAN_VENDORS = [
    ("Razorpay Settlements", "settlements@razorpay.com", "razorpay.com", "AS16509 Amazon AWS", ["Finance", "Sales"]),
    ("GitHub Notifications", "notifications@github.com", "github.com", "AS36459 GitHub Inc", ["Engineering"]),
    ("Slack Workspace", "feedback@slack.com", "slack.com", "AS16509 Amazon AWS", ["Engineering", "HR", "Operations"]),
    ("AWS Billing", "no-reply@aws.amazon.com", "aws.amazon.com", "AS16509 Amazon AWS", ["Engineering", "Finance"]),
    ("ClearTax GST", "updates@clear.in", "clear.in", "AS13335 Cloudflare Inc", ["Finance"]),
    ("Freshworks CRM", "support@freshworks.com", "freshworks.com", "AS16509 Amazon AWS", ["Sales", "Operations"]),
    ("ICICI Merchant", "alerts@icicibank.com", "icicibank.com", "AS9498 Bharti Airtel", ["Finance"]),
    ("Northwind Internal IT", "it-helpdesk@northwindfinserv.in", "northwindfinserv.in", "AS15169 Google LLC", ["Engineering", "HR", "Sales", "Operations", "Finance"]),
]

ORG_CONTEXT_MEMORIES = [
    (
        "org-context",
        "Northwind Finserv Pvt Ltd (Bengaluru) uses TallyPrime (tallybilling.in), Zoho Payroll (zohopayroll.in), Razorpay (razorpay.com), ClearTax (clear.in), HDFC Corporate Desk, and Delhivery Enterprise (delhivery-alerts.in) as approved business vendors.",
        {"type": "org_fact", "dedup_key": "org_vendors"},
    ),
    (
        "org-context",
        "Northwind Finserv CEO is Vikramaditya Rao (vikram.rao@northwindfinserv.in). All wire transfers above ₹5,00,000 require dual Finance sign-off in Slack #finance-approvals, never via urgent solo email.",
        {"type": "org_fact", "dedup_key": "org_ceo_policy"},
    ),
    (
        "users",
        "Ravi Kumar (ravi.kumar@northwindfinserv.in, Finance) previously clicked a simulated payroll phishing test in November 2026 and is flagged for heightened BEC/payroll lure monitoring.",
        {"type": "user_risk", "user": "ravi.kumar@northwindfinserv.in", "dedup_key": "user_ravi"},
    ),
    (
        "users",
        "Ananya Nair (ananya.nair@northwindfinserv.in, Sales) frequently handles external courier and CRM links and requested faster triage escalation for credential prompts.",
        {"type": "user_risk", "user": "ananya.nair@northwindfinserv.in", "dedup_key": "user_ananya"},
    ),
]


def _make_campaign_email(
    rng: random.Random, campaign_id: str, day: int, idx: int, base_ts: datetime
) -> EmailAlert:
    ts = (base_ts + timedelta(hours=rng.randint(8, 20), minutes=rng.randint(0, 59))).isoformat()
    num = rng.randint(1000, 9999)

    if campaign_id == "CAMP-PAYROLL-NOV":
        targets = [e for e in EMPLOYEES if e[2] in ("Finance", "HR")]
        rec = rng.choice(targets)
        # Infrastructure shifts slightly across waves to showcase semantic/entity memory
        wave_domains = [
            ("hr@zoho-payro11.in", "zoho-payro11.in", "https://verify-payroll-portal.co/sso", 9),
            ("payroll@northwlnd-finserv.com", "northwlnd-finserv.com", "https://payroll-auth.verify-login.co/claim", 14),
            ("updates@zoho-payro11.in", "zoho-payro11.in", "https://secure-salary-update.co/login", 21),
        ]
        s_email, s_dom, url, age = wave_domains[min(2, day // 8)]
        return EmailAlert(
            id=f"ALT-D{day:02d}-{idx:03d}",
            day=day,
            timestamp=ts,
            sender_name="HR Payroll Compliance",
            sender_email=s_email,
            sender_domain=s_dom,
            reply_to="hr-claims@protonmail-relay.xyz",
            recipient_name=rec[0],
            recipient_email=rec[1],
            recipient_dept=rec[2],
            subject=f"Urgent: Re-verify Payroll Bank Details & Revised CTC #{num}",
            body=(
                f"Hi {rec[0].split()[0]},\n\nDue to a year-end Zoho Payroll sync error, your December salary "
                f"disbursement will be held unless you verify your bank details within 2 hours.\n"
                f"Verify now: {url}\n\nRegards,\nHR Payroll Desk"
            ),
            urls=[url],
            attachments=[],
            spf="FAIL",
            dkim="FAIL",
            dmarc="FAIL",
            domain_age_days=age,
            sender_asn="AS49870 Alsycon B.V.",
            ground_truth="MALICIOUS",
            ground_truth_reason="Lookalike payroll credential-harvest campaign CAMP-PAYROLL-NOV from AS49870 targeting Finance/HR.",
            campaign_id="CAMP-PAYROLL-NOV",
            scenario_tag="campaign_payroll",
        )

    if campaign_id == "CAMP-GST-NOTICE":
        targets = [e for e in EMPLOYEES if e[2] in ("Finance", "Operations")]
        rec = rng.choice(targets)
        amt = rng.choice(["4,85,000", "7,20,000", "3,40,000"])
        s_dom = "gst-portal-in.co" if day < 12 else "gst-compliance-gov.co"
        return EmailAlert(
            id=f"ALT-D{day:02d}-{idx:03d}",
            day=day,
            timestamp=ts,
            sender_name="GST Compliance Directorate",
            sender_email=f"notices@{s_dom}",
            sender_domain=s_dom,
            reply_to=None,
            recipient_name=rec[0],
            recipient_email=rec[1],
            recipient_dept=rec[2],
            subject=f"FINAL NOTICE: GST Section 73 Penalty ₹{amt} - Action Required Today",
            body=(
                f"Attention {rec[0]},\n\nNon-compliance penalty of ₹{amt} has been levied against Northwind Finserv Pvt Ltd. "
                f"Download and execute the attached compliance notice within 24 hours to avoid account freeze.\n"
                f"Portal mirror: http://185.220.101.44/gst-notice-{num}\n\nGST Enforcement Cell"
            ),
            urls=[f"http://185.220.101.44/gst-notice-{num}"],
            attachments=[f"GST_Penalty_Notice_{num}.pdf.exe"],
            spf="FAIL",
            dkim="FAIL",
            dmarc="FAIL",
            domain_age_days=6 + (day % 10),
            sender_asn="AS202422 Aeza International",
            ground_truth="MALICIOUS",
            ground_truth_reason="Malicious GST penalty lure CAMP-GST-NOTICE with double-extension executable and raw IP URL from AS202422.",
            campaign_id="CAMP-GST-NOTICE",
            scenario_tag="campaign_gst",
        )

    if campaign_id == "CAMP-CEO-BEC":
        targets = [e for e in EMPLOYEES if e[2] == "Finance"]
        # Favor Ravi Kumar on later days to highlight per-user risk memory
        rec = EMPLOYEES[0] if (day % 3 == 0) else rng.choice(targets)
        amt = rng.choice(["18,50,000", "24,00,000", "12,75,000"])
        s_dom = "northwindfinserv.co" if day % 2 == 0 else "n0rthwindfinserv.in"
        return EmailAlert(
            id=f"ALT-D{day:02d}-{idx:03d}",
            day=day,
            timestamp=ts,
            sender_name="Vikramaditya Rao (CEO)",
            sender_email=f"vikram.rao@{s_dom}",
            sender_domain=s_dom,
            reply_to="vikram.ceo.private@gmail.com",
            recipient_name=rec[0],
            recipient_email=rec[1],
            recipient_dept=rec[2],
            subject=f"Confidential: Urgent RTGS Wire Transfer ₹{amt} - Do Not Share",
            body=(
                f"{rec[0].split()[0]},\n\nI am in a confidential M&A board meeting in Mumbai and cannot take calls. "
                f"Process an urgent RTGS transfer of ₹{amt} to our legal escrow beneficiary immediately. "
                f"Do not discuss on Slack; reply directly to vikram.ceo.private@gmail.com once initiated.\n\nVikram"
            ),
            urls=[],
            attachments=["Escrow_Wire_Instructions.docm"],
            spf="SOFTFAIL",
            dkim="FAIL",
            dmarc="FAIL",
            domain_age_days=11,
            sender_asn="AS14061 DigitalOcean",
            ground_truth="MALICIOUS",
            ground_truth_reason="CEO Business Email Compromise (CAMP-CEO-BEC) violating dual-approval policy with lookalike domain and reply-to Gmail.",
            campaign_id="CAMP-CEO-BEC",
            scenario_tag="campaign_bec",
        )

    if campaign_id == "CAMP-CLOUD-BILLING":
        targets = [e for e in EMPLOYEES if e[2] in ("Engineering", "Finance")]
        rec = rng.choice(targets)
        amt = rng.choice(["9,40,000", "14,20,000", "6,80,000"])
        s_dom = "aws-billing-sync.top" if day < 18 else "cloud-billing-verify.xyz"
        return EmailAlert(
            id=f"ALT-D{day:02d}-{idx:03d}",
            day=day,
            timestamp=ts,
            sender_name="AWS Cloud Billing Ops",
            sender_email=f"billing-alerts@{s_dom}",
            sender_domain=s_dom,
            reply_to=None,
            recipient_name=rec[0],
            recipient_email=rec[1],
            recipient_dept=rec[2],
            subject=f"Urgent: AWS Production Account Billing Delinquency ₹{amt} - Suspension in 2 Hours",
            body=(
                f"Attention {rec[0]},\n\nPayment for AWS Northwind Production org failed. "
                f"Settle ₹{amt} immediately to avoid EC2 & RDS termination within 2 hours:\n"
                f"https://{s_dom}/billing/pay?acct={num}\n\nCloud Billing Operations"
            ),
            urls=[f"https://{s_dom}/billing/pay?acct={num}"],
            attachments=[],
            spf="FAIL",
            dkim="FAIL",
            dmarc="FAIL",
            domain_age_days=5 + (day % 6),
            sender_asn="AS212238 Datacamp Limited",
            ground_truth="MALICIOUS",
            ground_truth_reason="Emerging Day-15 cloud billing phishing campaign CAMP-CLOUD-BILLING from AS212238 targeting Engineering/Finance.",
            campaign_id="CAMP-CLOUD-BILLING",
            scenario_tag="campaign_cloud_billing",
        )

    # CAMP-M365-HARVEST
    targets = [e for e in EMPLOYEES if e[2] in ("Engineering", "Sales")]
    rec = EMPLOYEES[24] if (day % 4 == 0) else rng.choice(targets)
    s_dom = "m365-verify-auth.xyz" if day < 14 else "microsoft-sso-check.top"
    return EmailAlert(
        id=f"ALT-D{day:02d}-{idx:03d}",
        day=day,
        timestamp=ts,
        sender_name="Microsoft 365 Security",
        sender_email=f"security@{s_dom}",
        sender_domain=s_dom,
        reply_to=None,
        recipient_name=rec[0],
        recipient_email=rec[1],
        recipient_dept=rec[2],
        subject="Action Required: Your Northwind M365 SSO Password Will Expire Today",
        body=(
            f"Dear {rec[0]},\n\nYour Microsoft 365 SSO session is locked due to suspicious Bengaluru login. "
            f"Verify your credentials immediately to prevent account suspension:\n"
            f"https://xn--mcrosoft-9za.verify-auth.xyz/sso?user={rec[1]}\n\nM365 Identity Team"
        ),
        urls=[f"https://xn--mcrosoft-9za.verify-auth.xyz/sso?user={rec[1]}"],
        attachments=[],
        spf="FAIL",
        dkim="NONE",
        dmarc="FAIL",
        domain_age_days=4 + (day % 7),
        sender_asn="AS9009 M247 Europe",
        ground_truth="MALICIOUS",
        ground_truth_reason="M365 credential harvesting campaign CAMP-M365-HARVEST using punycode URL and .xyz/.top TLD from AS9009.",
        campaign_id="CAMP-M365-HARVEST",
        scenario_tag="campaign_m365",
    )


def _make_quirky_vendor_alert(
    rng: random.Random, vendor: dict, day: int, idx: int, base_ts: datetime
) -> EmailAlert:
    dept = rng.choice(vendor["depts"])
    rec = rng.choice([e for e in EMPLOYEES if e[2] == dept])
    num = rng.randint(1000, 9999)
    amt = rng.choice(["18,500", "42,000", "1,25,000", "8,900", "2,40,000"])
    subj = rng.choice(vendor["subjects"]).format(num=num, amt=amt)
    body = rng.choice(vendor["bodies"]).format(num=num, amt=amt)
    ts = (
        base_ts + timedelta(hours=rng.randint(8, 19), minutes=rng.randint(0, 59))
    ).isoformat()
    return EmailAlert(
        id=f"ALT-D{day:02d}-{idx:03d}",
        day=day,
        timestamp=ts,
        sender_name=vendor["sender_name"],
        sender_email=vendor["sender_email"],
        sender_domain=vendor["sender_domain"],
        reply_to=vendor["reply_to"],
        recipient_name=rec[0],
        recipient_email=rec[1],
        recipient_dept=rec[2],
        subject=subj,
        body=body,
        urls=list(vendor["urls"]),
        attachments=list(vendor["attachments"]),
        spf=vendor["spf"],
        dkim=vendor["dkim"],
        dmarc=vendor["dmarc"],
        domain_age_days=vendor["age"],
        sender_asn=vendor["asn"],
        ground_truth="SAFE",
        ground_truth_reason=vendor["reason"],
        campaign_id=None,
        scenario_tag=f"quirky_vendor:{vendor['sender_domain']}",
    )


def generate_dataset(days: int = 21, seed: int = 2026) -> list[EmailAlert]:
    """Generate a deterministic, realistic 21-day SOC email alert dataset (18-28 alerts/day)."""
    rng = random.Random(seed)
    start_date = datetime(2026, 11, 25, 0, 0, tzinfo=timezone.utc)
    alerts: list[EmailAlert] = []
    base_campaigns = [
        "CAMP-PAYROLL-NOV",
        "CAMP-GST-NOTICE",
        "CAMP-CEO-BEC",
        "CAMP-M365-HARVEST",
    ]

    for day in range(1, days + 1):
        base_ts = start_date + timedelta(days=day - 1)
        day_alerts: list[EmailAlert] = []
        idx = 1

        # Daily volume variance in [18, 28] alerts/day
        n_quirky = rng.randint(8, 12)
        n_malicious = rng.randint(5, 8)
        min_clean = max(4, 18 - n_quirky - n_malicious)
        max_clean = min(9, 28 - n_quirky - n_malicious)
        n_clean = rng.randint(min_clean, max_clean)

        # Day 10 introduces a brand-new legitimate quirky vendor (razorpay-invoices.in)
        active_vendors = list(QUIRKY_VENDORS)
        if day >= 10:
            active_vendors.append(NEW_DAY10_VENDOR)

        # 1) Quirky legitimate vendor emails
        for v_idx in range(n_quirky):
            if day == 10 and v_idx < 3:
                vendor = NEW_DAY10_VENDOR
            else:
                vendor = active_vendors[(day + v_idx) % len(active_vendors)]
            day_alerts.append(_make_quirky_vendor_alert(rng, vendor, day, idx, base_ts))
            idx += 1

        # 2) Clean normal vendor emails (some with benign urgency/invoice terms)
        for c_idx in range(n_clean):
            s_name, s_email, s_dom, asn, depts = CLEAN_VENDORS[(day + c_idx) % len(CLEAN_VENDORS)]
            dept = rng.choice(depts)
            rec = rng.choice([e for e in EMPLOYEES if e[2] == dept])
            num = rng.randint(100, 999)
            has_urgent_benign = c_idx == 0
            subj = (
                f"Urgent Sprint Release & Invoice Sync #{num}"
                if has_urgent_benign
                else f"Weekly Digest & Activity Summary #{num}"
            )
            body = (
                f"Hi {rec[0].split()[0]},\n\nPlease review the attached settlement report #{num} "
                f"and confirm payment reconciliation in the dashboard.\n\nThanks,\n{s_name}"
                if has_urgent_benign
                else f"Hi {rec[0].split()[0]},\n\nHere is your automated summary #{num} for {dept} team.\n\nBest,\n{s_name}"
            )
            ts = (
                base_ts
                + timedelta(hours=rng.randint(8, 20), minutes=rng.randint(0, 59))
            ).isoformat()
            day_alerts.append(
                EmailAlert(
                    id=f"ALT-D{day:02d}-{idx:03d}",
                    day=day,
                    timestamp=ts,
                    sender_name=s_name,
                    sender_email=s_email,
                    sender_domain=s_dom,
                    reply_to=None,
                    recipient_name=rec[0],
                    recipient_email=rec[1],
                    recipient_dept=rec[2],
                    subject=subj,
                    body=body,
                    urls=[f"https://{s_dom}/portal/{num}"],
                    attachments=[],
                    spf="PASS",
                    dkim="PASS",
                    dmarc="PASS",
                    domain_age_days=2800,
                    sender_asn=asn,
                    ground_truth="SAFE",
                    ground_truth_reason=f"Verified clean email from {s_dom} with passing SPF/DKIM/DMARC.",
                    campaign_id=None,
                    scenario_tag="clean_vendor",
                )
            )
            idx += 1

        # 3) Malicious campaign emails (Day 15 introduces CAMP-CLOUD-BILLING)
        active_campaigns = list(base_campaigns)
        if day >= 15:
            active_campaigns.append("CAMP-CLOUD-BILLING")

        for m_idx in range(n_malicious):
            if day == 15 and m_idx < 2:
                camp = "CAMP-CLOUD-BILLING"
            else:
                camp = active_campaigns[(day + m_idx) % len(active_campaigns)]
            day_alerts.append(_make_campaign_email(rng, camp, day, idx, base_ts))
            idx += 1

        rng.shuffle(day_alerts)
        alerts.extend(day_alerts)

    return alerts


def save_dataset(alerts: list[EmailAlert], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data = [a.model_dump() for a in alerts]
    out_path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def load_or_generate_dataset(out_path: Path, days: int = 21) -> list[EmailAlert]:
    if out_path.exists():
        try:
            raw = json.loads(out_path.read_text(encoding="utf-8"))
            return [EmailAlert(**item) for item in raw]
        except Exception:
            pass
    alerts = generate_dataset(days=days)
    save_dataset(alerts, out_path)
    return alerts
