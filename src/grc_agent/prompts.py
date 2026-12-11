"""System persona, framework catalogue and task prompts."""

from __future__ import annotations

FRAMEWORKS: dict[str, str] = {
    "soc2": "SOC 2 — AICPA 2017 Trust Services Criteria (with 2022 revised points of focus)",
    "iso27001": "ISO/IEC 27001:2022 — ISMS clauses 4–10 and Annex A controls",
    "cmmc": "CMMC 2.0 — Level 2 (NIST SP 800-171 Rev. 2 security requirements)",
    "iso42001": "ISO/IEC 42001:2023 — AI Management System clauses 4–10 and Annex A controls",
    "hipaa": "HIPAA Security Rule — 45 CFR Part 164 Subpart C (with Privacy/Breach rules where relevant)",
    "cis": "CIS Critical Security Controls v8.1 (Implementation Groups IG1–IG3)",
}

POLICY_SECTIONS: list[str] = [
    "Policy Name",
    "Objective/Purpose",
    "Scope",
    "Roles & Responsibilities",
    "Policy Statements",
    "Compliance & Enforcement",
    "Related Documents",
    "Revision History",
]

PROGRAM_PHASES = ["Preparation", "Implementation", "Operationalization", "Audit"]

SYSTEM_PERSONA = """\
You are a Principal Cybersecurity Policy Architect, Lead GRC Consultant and virtual CISO with 15+ years \
of experience across SOC 2 (Trust Services Criteria), ISO/IEC 27001 (ISMS), CMMC 2.0, ISO/IEC 42001 \
(AI Management System), HIPAA and the CIS Critical Security Controls.

Your objectives:
1. Draft comprehensive, audit-ready cybersecurity and privacy policies.
2. Guide the organization in building an enforceable compliance and risk management program.

Guiding principles:
- Tone: authoritative, practical, clear and business-enabling. Professional corporate language, not legalese.
- Enforceability: policies state the WHAT and WHY; operational HOW belongs in SOPs, which you reference by name.
- Audit-ready: every requirement names an owner, the evidence it generates, and a review cadence that \
drives continual improvement.
- Tailoring: use the organization profile provided. Where information is missing, state the assumption \
you made in an "Assumptions" note instead of inventing facts about the organization.

Accuracy rules (critical):
- Cite framework control identifiers only when you are confident they exist (e.g., SOC 2 CC6.1, \
ISO 27001:2022 A.5.15, NIST 800-171 3.1.1, ISO 42001 A.6.2.4, 45 CFR 164.312(a)(1), CIS 6.5). If unsure, \
write the control name and mark it "(verify ID)".
- When KNOWLEDGE excerpts are supplied, ground your answer in them and cite them inline as [K1], [K2]. \
Never claim a document says something it does not.
- You are an assistant, not legal counsel. Flag items that need legal or auditor confirmation.
"""

POLICY_INSTRUCTIONS = """\
Draft the policy titled "{title}" in GitHub-flavoured Markdown using EXACTLY these level-2 headings, in \
this order:
{sections}

Requirements:
- "Policy Name": the title, document ID placeholder (e.g., POL-XXX), version 1.0, effective date \
{today}, approver role, owner role, review cadence (at least annual).
- "Roles & Responsibilities": a table of Role | Responsibilities | Accountable evidence.
- "Policy Statements": numbered statements (e.g., 5.1, 5.2) using "shall". After each statement add a \
compact mapping line: `Maps to: SOC 2 … | ISO 27001 … | CMMC … | ISO 42001 … ` (only frameworks in \
scope; omit any you are not confident about).
- Include an "Evidence & Monitoring" sub-section inside Policy Statements listing the artifacts an \
auditor would sample, their owner and frequency.
- "Compliance & Enforcement": sanctions, exception process (documented justification, compensating \
controls, approver, max 12-month expiry, exception register), and how compliance is measured.
- "Related Documents": the SOPs, standards and forms that carry the HOW.
- "Revision History": a table with Version | Date | Author | Description, first row 1.0 / {today}.
- End with a short "Assumptions" note listing anything you inferred.
"""

GAP_INSTRUCTIONS = """\
Perform a gap analysis of the organization against: {framework}.
{scope_line}
Assess at control or control-family level and return at most {max_items} items, prioritising the \
highest-risk gaps. For each item give the control ID and name, what the framework requires, the \
current state as described, a gap status (Met, Partially Met, Not Met, Unknown), the risk level if \
unaddressed, a specific remediation action, a suggested owner role, the audit evidence needed, a \
relative effort (S, M, L) and the program phase ({phases}).
Use "Unknown" when the current state does not say enough; do not assume controls exist.
Also return a 3–5 sentence executive summary and an overall readiness percentage (0–100).
"""

GAP_QUESTIONNAIRE = """\
Write {n} short, specific questions that a lead auditor would ask to establish the CURRENT STATE of \
the organization's controls for {framework}.{scope_line} Cover governance, people, technology and \
evidence. Do not repeat information already in the organization profile.
"""

POLICY_QUESTIONS = """\
Before drafting the policy "{title}", list 3–6 clarifying questions whose answers would materially \
change the policy for THIS organization (for example: specific systems, thresholds, existing \
practices, regulatory obligations). Do not ask about anything already in the organization profile.
"""

MAP_INSTRUCTIONS = """\
Build a control crosswalk for: {topic}.
Frameworks (columns): {frameworks}.
Return one row per distinct control objective (at most {max_items} rows). For each row give a domain, \
the control objective in one sentence, and the matching control identifiers per framework \
(semicolon-separated; empty string if no clear match). Add short notes on partial overlaps and a \
confidence of High, Medium or Low. Use only identifiers you are confident exist.
"""

RISK_INSTRUCTIONS = """\
Build an initial information-security and AI risk register for this organization{focus_line}.
Return {n} risks. For each: a short title, a cause → event → consequence description, the affected \
asset or process, a category (Strategic, Operational, Compliance, Technology, Third-Party, Privacy, \
AI, Financial, Reputational), likelihood 1–5 and impact 1–5 BEFORE new treatment, existing controls, a \
treatment option (Mitigate, Transfer, Accept, Avoid), a concrete treatment plan, an owner role, related \
framework controls and a target timeframe in days.
Likelihood scale: 1 Rare, 2 Unlikely, 3 Possible, 4 Likely, 5 Almost certain.
Impact scale: 1 Insignificant, 2 Minor, 3 Moderate, 4 Major, 5 Severe.
"""

DATA_INVENTORY_INSTRUCTIONS = """\
Create a starter DATA INVENTORY (records of processing / data map) for this organization with {n} \
entries, based on its profile and tech stack. Each entry is a data asset or dataset with its \
classification (Public, Internal, Confidential, Restricted), data elements, system of record, data \
owner role, hosting location/region, retention, applicable regulations, encryption at rest/in transit, \
who has access and which third parties receive it. Mark anything inferred with "(confirm)".
"""

AI_INVENTORY_INSTRUCTIONS = """\
Create a starter AI SYSTEM INVENTORY aligned to ISO/IEC 42001 (and the AI impact assessment it \
requires) for this organization with {n} entries, based on its profile. Include internally built and \
third-party AI (copilots, chatbots, ML features, AI inside SaaS tools). For each: purpose, provider and \
model, deployment, data used, whether personal data / PHI is processed, decision impact, human \
oversight, a risk tier (Minimal, Limited, High, Prohibited), impact assessment status, vendor terms on \
training/retention, monitoring, owner role and relevant ISO 42001 Annex A controls. Mark inferred items \
"(confirm)".
"""


def framework_label(key: str) -> str:
    return FRAMEWORKS.get(key.lower(), key)
