from __future__ import annotations

import csv

import pytest

from grc_agent.agent import DataGuardError, GRCAgent, missing_sections, risk_rating
from grc_agent.exporters import write_csv
from grc_agent.guard import scan
from grc_agent.knowledge import KnowledgeBase, tokenize
from grc_agent.profile import OrgProfile, load_profile, save_profile


def test_knowledge_base_loads_bundled_docs(kb):
    names = set(kb.sources)
    assert "HIPAA_Acceptable_Use_Clause.md" in names
    assert "HIPAA_Azure_to_AWS_Migration_Checklist.csv" in names
    assert "CIS_Controls_Guide_v8.1.2.txt" in names


def test_search_finds_relevant_regulation(kb):
    hits = kb.search("automatic logoff session inactivity", k=3)
    assert hits
    assert any("logoff" in c.text.lower() for c, _ in hits)


def test_tokenizer_keeps_control_ids():
    assert "164.312" in tokenize("See 164.312(a)(2)(iii)")
    assert "6.5" in tokenize("CIS 6.5")


def test_context_block_is_bounded(kb):
    block = kb.context_block("encryption", k=10, max_chars=2000)
    assert block.startswith("[K1]")
    assert len(block) <= 2600


def test_policy_has_required_sections_and_uses_profile(agent, fake_llm):
    md = agent.draft_policy("Access Control Policy", {"Which IdP?": "Okta"})
    assert missing_sections(md) == []
    prompt = fake_llm.prompts[-1]
    assert "Acme" in prompt and "Okta" in prompt and "## Revision History" in prompt


def test_missing_sections_detected():
    assert "Scope" in missing_sections("## Policy Name\nx")


def test_gap_analysis_clamps_readiness(agent):
    report = agent.gap_analysis("soc2", "We have Okta but no access reviews.")
    assert report.readiness_percent == 100
    md = GRCAgent.gap_markdown("soc2", report, agent.today)
    assert "CC6.1" in md and "Readiness" in md


def test_risk_register_scores_locally_and_sorts(agent):
    rows = agent.risk_register(2)
    assert rows[0]["title"] == "Top one"
    assert rows[0]["likelihood"] == 5  # model's out-of-range 9 clamped
    assert rows[0]["inherent_score"] == 25 and rows[0]["inherent_rating"] == "Critical"
    assert rows[1]["inherent_rating"] == "Low"
    assert {r["risk_id"] for r in rows} == {"R-001", "R-002"}


@pytest.mark.parametrize("score,rating", [(25, "Critical"), (20, "Critical"), (12, "High"),
                                          (6, "Medium"), (5, "Low")])
def test_risk_rating_bands(score, rating):
    assert risk_rating(score) == rating


def test_crosswalk_and_ai_inventory(agent):
    assert agent.crosswalk("access control").rows[0].soc2 == "CC6.1"
    assert agent.ai_inventory(1)[0]["ai_id"] == "AI-001"


def test_guard_detects_secrets_and_ids():
    kinds = {f.kind for f in scan("ssn 123-45-6789 key AKIAABCDEFGHIJKLMNOP card 4111 1111 1111 1111")}
    assert {"US SSN", "AWS access key", "Payment card number"} <= kinds
    assert scan("Policy 164.312 requires MFA by 2026-12-12") == []


def test_guard_blocks_without_approval(agent):
    with pytest.raises(DataGuardError):
        agent.chat_reply([], "Patient SSN is 123-45-6789")


def test_guard_allows_with_approval(fake_llm, kb):
    a = GRCAgent(fake_llm, kb, OrgProfile(), guard_hook=lambda findings: True)
    assert "MFA" in a.chat_reply([], "SSN 123-45-6789 example")


def test_csv_export_neutralises_formulas(tmp_path):
    path = write_csv([{"a": "=HYPERLINK(\"x\")", "b": "-5", "c": True}], tmp_path / "x.csv")
    row = next(csv.DictReader(path.open(encoding="utf-8-sig")))
    assert row["a"].startswith("'=") and row["b"] == "-5" and row["c"] == "Yes"


def test_profile_round_trip(tmp_path):
    p = OrgProfile(org_name="Acme", frameworks="SOC2; iso42001")
    save_profile(p, tmp_path / "p.yaml")
    loaded = load_profile(tmp_path / "p.yaml")
    assert loaded.org_name == "Acme"
    assert loaded.frameworks_list() == ["soc2", "iso42001"]


def test_empty_knowledge_folder(tmp_path):
    kb = KnowledgeBase.from_folder(tmp_path / "missing")
    assert kb.search("anything") == [] and kb.context_block("x") == ""
