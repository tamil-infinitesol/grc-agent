"""End-to-end CLI tests with the Gemini client replaced by the fake model."""

from __future__ import annotations

import csv

import pytest
from typer.testing import CliRunner

from grc_agent import cli, config, llm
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
    monkeypatch.setattr(config, "GLOBAL_HOME", tmp_path / "home")  # never touch the real ~/.grc-agent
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
    assert runner.invoke(cli.app, ["inventory", "data", "--count", "1"]).exit_code == 0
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


def test_missing_key_prompts_and_saves(env, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(cli, "_interactive", lambda: True)
    monkeypatch.setattr(cli.Prompt, "ask", lambda *a, **kw: "  AIzaNewKey123456  ")
    result = runner.invoke(cli.app, ["risk"])
    assert result.exit_code == 0, result.output
    assert (env / "home" / ".env").read_text().strip() == "GEMINI_API_KEY=AIzaNewKey123456"


def test_setup_replaces_key_and_keeps_other_lines(env, monkeypatch):
    home = env / "home"
    home.mkdir()
    (home / ".env").write_text("GEMINI_MODEL=gemini-2.5-pro\nGEMINI_API_KEY=old\n")
    monkeypatch.setattr(cli.Prompt, "ask", lambda *a, **kw: "AIzaReplacement999")
    result = runner.invoke(cli.app, ["setup"])
    assert result.exit_code == 0, result.output
    lines = (home / ".env").read_text().splitlines()
    assert lines == ["GEMINI_MODEL=gemini-2.5-pro", "GEMINI_API_KEY=AIzaReplacement999"]


def test_setup_skip_without_key_exits_2(env, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr(cli.Prompt, "ask", lambda *a, **kw: "")
    result = runner.invoke(cli.app, ["setup"])
    assert result.exit_code == 2
    assert not (env / "home" / ".env").exists()


def test_version_reports_status_in_ascii(env):
    result = runner.invoke(cli.app, ["version"])
    assert result.exit_code == 0, result.output
    assert result.output.isascii(), result.output
    assert "API key" in result.output and "test-key" not in result.output  # never print the full key
    assert "environment variable" in result.output


def test_version_without_key_points_to_setup(env, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    result = runner.invoke(cli.app, ["version"])
    assert result.exit_code == 0 and "not set" in result.output and "grc setup" in result.output


def test_version_flag(env):
    result = runner.invoke(cli.app, ["--version"])
    assert result.exit_code == 0 and result.output.strip() == f"grc-agent {cli.__version__}"


def test_cli_source_prints_ascii_only():
    src = (ROOT / "src" / "grc_agent" / "cli.py").read_text(encoding="utf-8")
    assert src.isascii(), [ch for ch in src if not ch.isascii()][:5]


def test_chat_survives_model_errors(env, monkeypatch):
    class FailingLLM(FakeLLM):
        def chat(self, history, system):
            raise cli.LLMError("Gemini is overloaded or unavailable right now. Try again in a minute.")

    monkeypatch.setattr(llm, "GeminiLLM", lambda **kw: FailingLLM())
    result = runner.invoke(cli.app, ["chat"], input="hello\n/exit\n")
    assert result.exit_code == 0, result.output
    assert "overloaded" in result.output and "Traceback" not in result.output


def test_main_turns_model_errors_into_exit_code_4(env, monkeypatch, capsys):
    def boom():
        raise cli.LLMError("The model 'x' is not available for your API key.")

    monkeypatch.setattr(cli, "app", boom)
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 4
    assert "not available" in capsys.readouterr().out


def test_unknown_framework(env):
    assert runner.invoke(cli.app, ["gap", "pci"]).exit_code == 1
