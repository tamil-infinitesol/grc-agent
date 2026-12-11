"""End-to-end CLI tests with the Gemini client replaced by the fake model."""

from __future__ import annotations

import csv

import pytest
from typer.testing import CliRunner

from grc_agent import cli, llm
from grc_agent.profile import OrgProfile, save_profile

from .conftest import ROOT, FakeLLM

runner = CliRunner()


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GRC_NONINTERACTIVE", "1")
    monkeypatch.setenv("GRC_KNOWLEDGE_DIR", str(ROOT / "knowledge"))
    monkeypatch.setattr(llm, "GeminiLLM", lambda **kw: FakeLLM())
    save_profile(OrgProfile(org_name="Acme", frameworks="soc2"), tmp_path / ".grc" / "org_profile.yaml")
    return tmp_path


def test_policy_command_writes_markdown(env):
    result = runner.invoke(cli.app, ["policy", "Access Control Policy"])
    assert result.exit_code == 0, result.output
    files = list((env / "output" / "policies").glob("access-control-policy_*.md"))
    assert files and "## Revision History" in files[0].read_text()


def test_gap_command_writes_csv_and_report(env):
    (env / "state.md").write_text("Okta SSO, no access reviews.")
    result = runner.invoke(cli.app, ["gap", "soc2", "--state", "state.md"])
    assert result.exit_code == 0, result.output
    out = env / "output" / "gap-analysis"
    assert list(out.glob("soc2-gaps_*.csv")) and list(out.glob("soc2-gap-report_*.md"))


def test_risk_command_scores(env):
    result = runner.invoke(cli.app, ["risk", "--count", "2"])
    assert result.exit_code == 0, result.output
    path = next((env / "output" / "risk-register").glob("*.csv"))
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig")))
    assert rows[0]["inherent_rating"] == "Critical"


def test_map_and_inventory(env):
    assert runner.invoke(cli.app, ["map", "access control"]).exit_code == 0
    assert runner.invoke(cli.app, ["inventory", "ai", "--count", "1"]).exit_code == 0
    assert list((env / "output" / "control-mapping").glob("*.csv"))
    assert list((env / "output" / "inventories").glob("ai-inventory_*.csv"))


def test_guard_blocks_in_non_interactive_mode(env):
    (env / "state.md").write_text("Admin password: Hunter2Secret!")
    result = runner.invoke(cli.app, ["gap", "soc2", "--state", "state.md"])
    assert result.exit_code == 3


def test_missing_key_exits_cleanly(env, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    result = runner.invoke(cli.app, ["risk"])
    assert result.exit_code == 2 and "GEMINI_API_KEY" in result.output


def test_unknown_framework(env):
    assert runner.invoke(cli.app, ["gap", "pci"]).exit_code == 1
