from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from grc_agent.agent import GRCAgent
from grc_agent.knowledge import KnowledgeBase
from grc_agent.profile import OrgProfile
from grc_agent.schemas import (
    AIInventory,
    AISystem,
    Crosswalk,
    CrosswalkRow,
    DataAsset,
    DataInventory,
    GapItem,
    GapReport,
    Questions,
    RiskItem,
    RiskRegister,
)

ROOT = Path(__file__).resolve().parents[1]

POLICY_MD = "\n\n".join(
    f"## {s}\nText." for s in [
        "Policy Name", "Objective/Purpose", "Scope", "Roles & Responsibilities", "Policy Statements",
        "Compliance & Enforcement", "Related Documents", "Revision History",
    ]
)


class FakeLLM:
    """Records prompts and returns canned, schema-valid answers."""

    def __init__(self):
        self.prompts: list[str] = []

    def generate(self, prompt, system):
        self.prompts.append(prompt)
        return POLICY_MD

    def chat(self, history, system):
        self.prompts.append(history[-1][1])
        return "Use MFA for all remote access [K1]."

    def generate_structured(self, prompt, system, schema):
        self.prompts.append(prompt)
        if schema is Questions:
            return Questions(questions=["Which IdP do you use?", "Who approves access?"])
        if schema is GapReport:
            item = GapItem(control_id="CC6.1", control_name="Logical access", requirement="r",
                           current_state="c", status="Not Met", risk_level="High", remediation="Enforce MFA",
                           owner="IT", evidence_needed="IdP export", effort="M", phase="Implementation")
            return GapReport(executive_summary="Summary.", readiness_percent=140, items=[item])
        if schema is Crosswalk:
            row = CrosswalkRow(domain="IAM", control_objective="Unique IDs", soc2="CC6.1", iso27001="A.5.16",
                               cmmc="3.5.1", iso42001="", hipaa="164.312(a)(2)(i)", cis_v8="5.1", notes="",
                               confidence="High")
            return Crosswalk(rows=[row])
        if schema is RiskRegister:
            def risk(title, likelihood, impact):
                return RiskItem(title=title, description="d", asset="a", category="Technology",
                                likelihood=likelihood, impact=impact, existing_controls="", treatment="Mitigate",
                                treatment_plan="p", owner="CISO", related_controls="CC3.2", target_days=90)
            return RiskRegister(risks=[risk("Low one", 1, 2), risk("Top one", 9, 5)])
        if schema is AIInventory:
            sys_ = AISystem(system_name="Copilot", purpose="code", provider_model="x", deployment="SaaS",
                            data_used="code", personal_data=False, phi=False, decision_impact="low",
                            human_oversight="review", risk_tier="Limited", impact_assessment_status="Pending",
                            vendor_training_retention_terms="no training", monitoring="logs", owner="CTO",
                            iso42001_controls="A.6.2.4")
            return AIInventory(systems=[sys_])
        if schema is DataInventory:
            asset = DataAsset(asset_name="CRM", description="Customer records", classification="Confidential",
                              data_elements="name, email", system_of_record="Salesforce", owner="Sales Ops",
                              location="US", retention="7 years", regulations="GDPR", encryption="AES-256",
                              access="Role-based", third_parties="Salesforce")
            return DataInventory(assets=[asset])
        raise AssertionError(f"unexpected schema {schema}")


@pytest.fixture
def kb() -> KnowledgeBase:
    return KnowledgeBase.from_folder(ROOT / "knowledge")


@pytest.fixture
def fake_llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def agent(fake_llm, kb) -> GRCAgent:
    profile = OrgProfile(org_name="Acme", industry="Health SaaS", frameworks="soc2, hipaa")
    return GRCAgent(fake_llm, kb, profile, today=date(2026, 12, 12))
