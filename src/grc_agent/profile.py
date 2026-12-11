"""Organization profile: the clarifying context every output is tailored to.

Collected once with `grc-agent init`, stored locally in .grc/org_profile.yaml (git-ignored),
and injected into every prompt.
"""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

# (field, question, example) in the order they are asked by `grc-agent init`.
QUESTIONS: list[tuple[str, str, str]] = [
    ("org_name", "Organization name", "Acme Health Analytics, Inc."),
    ("industry", "Industry / business model", "B2B SaaS for healthcare providers"),
    ("size", "Headcount (employees + contractors)", "120"),
    ("locations", "Countries / states you operate in or have customers", "US (Ohio, Texas), India"),
    ("regulatory_role", "Regulatory roles (e.g., HIPAA Business Associate, DoD subcontractor)",
     "HIPAA Business Associate"),
    ("frameworks", "Frameworks in scope (soc2, iso27001, cmmc, iso42001, hipaa, cis)",
     "soc2, iso27001, hipaa"),
    ("cloud", "Cloud providers and regions", "AWS us-east-2; Microsoft 365"),
    ("identity", "Identity provider / SSO / MFA", "Okta with MFA"),
    ("tech_stack", "Key systems and tech stack", "Python/React app, PostgreSQL on RDS, GitHub, Jira, Slack"),
    ("endpoints", "Endpoint management (MDM / EDR)", "Intune + Defender for Endpoint"),
    ("data_types", "Data types handled (PII, PHI, CUI, payment, IP...)", "PHI, PII, customer configs"),
    ("ai_usage", "How the organization uses or builds AI", "Internal Copilot; ML risk-scoring feature"),
    ("existing_program", "Existing policies, audits or certifications", "Draft AUP; no formal audit yet"),
    ("security_team", "Security / GRC team structure", "1 security engineer; vCISO; IT manager"),
    ("risk_appetite", "Risk appetite (Low / Moderate / High)", "Low for PHI, Moderate elsewhere"),
    ("notes", "Anything else an auditor should know", ""),
]


class OrgProfile(BaseModel):
    org_name: str = ""
    industry: str = ""
    size: str = ""
    locations: str = ""
    regulatory_role: str = ""
    frameworks: str = ""
    cloud: str = ""
    identity: str = ""
    tech_stack: str = ""
    endpoints: str = ""
    data_types: str = ""
    ai_usage: str = ""
    existing_program: str = ""
    security_team: str = ""
    risk_appetite: str = ""
    notes: str = ""
    extra: dict[str, str] = Field(default_factory=dict)

    def is_empty(self) -> bool:
        return not any(getattr(self, f) for f, _, _ in QUESTIONS)

    def frameworks_list(self) -> list[str]:
        return [f.strip().lower() for f in self.frameworks.replace(";", ",").split(",") if f.strip()]

    def as_prompt(self) -> str:
        lines = ["ORGANIZATION PROFILE"]
        for field, question, _ in QUESTIONS:
            value = getattr(self, field)
            if value:
                lines.append(f"- {question}: {value}")
        for k, v in self.extra.items():
            lines.append(f"- {k}: {v}")
        if len(lines) == 1:
            lines.append("- (not provided — state assumptions explicitly)")
        return "\n".join(lines)


def load_profile(path: Path) -> OrgProfile:
    if not path.exists():
        return OrgProfile()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return OrgProfile.model_validate(data)


def save_profile(profile: OrgProfile, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(profile.model_dump(), sort_keys=False, allow_unicode=True), encoding="utf-8")
