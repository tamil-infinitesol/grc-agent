"""Core GRC agent logic. Pure functions of (LLM, knowledge base, org profile) with no terminal I/O,
so every capability can be tested with a fake model and reused from the CLI or CI."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Sequence
from datetime import date

from . import prompts as P
from .guard import Finding, scan
from .knowledge import KnowledgeBase
from .llm import LLM, Turn
from .profile import OrgProfile
from .schemas import (
    AIInventory,
    Crosswalk,
    DataInventory,
    GapReport,
    Questions,
    RiskRegister,
)

GuardHook = Callable[[list[Finding]], bool]


class DataGuardError(RuntimeError):
    """Raised when outbound text contains sensitive data and the user did not approve sending it."""


def risk_rating(score: int) -> str:
    if score >= 20:
        return "Critical"
    if score >= 12:
        return "High"
    if score >= 6:
        return "Medium"
    return "Low"


def missing_sections(markdown: str) -> list[str]:
    lowered = markdown.lower()
    return [s for s in P.POLICY_SECTIONS if f"## {s.lower()}" not in lowered]


class GRCAgent:
    def __init__(
        self,
        llm: LLM,
        kb: KnowledgeBase,
        profile: OrgProfile,
        guard_hook: GuardHook | None = None,
        today: date | None = None,
    ):
        self.llm = llm
        self.kb = kb
        self.profile = profile
        self.guard_hook = guard_hook
        self.today = (today or date.today()).isoformat()

    # -- prompt assembly -----------------------------------------------------------------------
    def _context(self, query: str, k: int = 6) -> str:
        knowledge = self.kb.context_block(query, k=k)
        parts = [self.profile.as_prompt()]
        if knowledge:
            parts.append("KNOWLEDGE (cite as [K#])\n" + knowledge)
        return "\n\n".join(parts)

    def _check(self, text: str) -> None:
        findings = scan(text)
        if findings and not (self.guard_hook and self.guard_hook(findings)):
            kinds = ", ".join(sorted({f.kind for f in findings}))
            raise DataGuardError(f"Blocked: outbound text appears to contain {kinds}.")

    def _frameworks(self, override: Sequence[str] | None = None) -> list[str]:
        keys = [k.lower() for k in (override or self.profile.frameworks_list()) if k]
        return keys or ["soc2", "iso27001", "cmmc", "iso42001"]

    # -- policy drafting -----------------------------------------------------------------------
    def policy_questions(self, title: str) -> list[str]:
        prompt = f"{self.profile.as_prompt()}\n\n{P.POLICY_QUESTIONS.format(title=title)}"
        return self.llm.generate_structured(prompt, P.SYSTEM_PERSONA, Questions).questions[:6]

    def draft_policy(self, title: str, answers: dict[str, str] | None = None) -> str:
        qa = "\n".join(f"Q: {q}\nA: {a}" for q, a in (answers or {}).items() if a.strip())
        self._check(qa)
        frameworks = ", ".join(P.framework_label(f) for f in self._frameworks())
        prompt = "\n\n".join(
            filter(
                None,
                [
                    self._context(f"{title} policy {qa}", k=8),
                    f"CLARIFICATIONS FROM THE ORGANIZATION\n{qa}" if qa else "",
                    f"FRAMEWORKS IN SCOPE: {frameworks}",
                    P.POLICY_INSTRUCTIONS.format(
                        title=title,
                        sections="\n".join(f"## {s}" for s in P.POLICY_SECTIONS),
                        today=self.today,
                    ),
                ],
            )
        )
        return self.llm.generate(prompt, P.SYSTEM_PERSONA)

    # -- gap analysis --------------------------------------------------------------------------
    def gap_questions(self, framework: str, scope: str = "", n: int = 10) -> list[str]:
        scope_line = f" Focus on: {scope}." if scope else ""
        prompt = f"{self.profile.as_prompt()}\n\n" + P.GAP_QUESTIONNAIRE.format(
            n=n, framework=P.framework_label(framework), scope_line=scope_line
        )
        return self.llm.generate_structured(prompt, P.SYSTEM_PERSONA, Questions).questions[:n]

    def gap_analysis(
        self, framework: str, current_state: str, scope: str = "", max_items: int = 25
    ) -> GapReport:
        self._check(current_state)
        label = P.framework_label(framework)
        scope_line = f"Scope: {scope}." if scope else "Scope: the whole framework."
        prompt = "\n\n".join(
            [
                self._context(f"{label} {scope} {current_state[:500]}", k=8),
                f"CURRENT STATE (as described by the organization)\n{current_state or '(not provided)'}",
                P.GAP_INSTRUCTIONS.format(
                    framework=label,
                    scope_line=scope_line,
                    max_items=max_items,
                    phases=", ".join(P.PROGRAM_PHASES),
                ),
            ]
        )
        report = self.llm.generate_structured(prompt, P.SYSTEM_PERSONA, GapReport)
        report.readiness_percent = max(0, min(100, report.readiness_percent))
        return report

    @staticmethod
    def gap_markdown(framework: str, report: GapReport, today: str) -> str:
        from .exporters import md_table

        status = Counter(i.status for i in report.items)
        phases = Counter(i.phase for i in report.items if i.status != "Met")
        rows = [i.model_dump() for i in report.items]
        cols = ["control_id", "control_name", "status", "risk_level", "remediation", "owner", "phase"]
        return (
            f"# Gap Analysis — {P.framework_label(framework)}\n\n"
            f"*Generated {today} by GRC Agent. Draft for review by the GRC lead; verify control IDs.*\n\n"
            f"**Readiness:** {report.readiness_percent}%  \n"
            f"**Status:** " + ", ".join(f"{k}: {v}" for k, v in status.items()) + "  \n"
            "**Open items by phase:** " + ", ".join(f"{k}: {v}" for k, v in phases.items()) + "\n\n"
            f"## Executive summary\n\n{report.executive_summary}\n\n## Findings\n\n"
            + md_table(rows, cols)
        )

    # -- control mapping -----------------------------------------------------------------------
    def crosswalk(self, topic: str, frameworks: Sequence[str] | None = None, max_items: int = 20) -> Crosswalk:
        fw = ", ".join(P.framework_label(f) for f in self._frameworks(frameworks))
        prompt = "\n\n".join(
            [
                self._context(f"{topic} control mapping", k=6),
                P.MAP_INSTRUCTIONS.format(topic=topic, frameworks=fw, max_items=max_items),
            ]
        )
        return self.llm.generate_structured(prompt, P.SYSTEM_PERSONA, Crosswalk)

    # -- risk register -------------------------------------------------------------------------
    def risk_register(self, n: int = 15, focus: str = "") -> list[dict]:
        self._check(focus)
        focus_line = f", focusing on: {focus}" if focus else ""
        prompt = "\n\n".join(
            [self._context(f"risk {focus} threats vulnerabilities", k=6),
             P.RISK_INSTRUCTIONS.format(n=n, focus_line=focus_line)]
        )
        register = self.llm.generate_structured(prompt, P.SYSTEM_PERSONA, RiskRegister)
        rows = []
        for idx, r in enumerate(register.risks, start=1):
            likelihood = max(1, min(5, r.likelihood))
            impact = max(1, min(5, r.impact))
            score = likelihood * impact  # scored locally, never trusted from the model
            row = {"risk_id": f"R-{idx:03d}", **r.model_dump()}
            row.update(
                likelihood=likelihood,
                impact=impact,
                inherent_score=score,
                inherent_rating=risk_rating(score),
                residual_likelihood="",
                residual_impact="",
                residual_score="",
                status="Open",
                date_identified=self.today,
                last_reviewed=self.today,
            )
            rows.append(row)
        rows.sort(key=lambda x: x["inherent_score"], reverse=True)
        return rows

    # -- inventories ---------------------------------------------------------------------------
    def data_inventory(self, n: int = 12) -> list[dict]:
        prompt = "\n\n".join([self._context("data classification inventory retention", k=4),
                              P.DATA_INVENTORY_INSTRUCTIONS.format(n=n)])
        inv = self.llm.generate_structured(prompt, P.SYSTEM_PERSONA, DataInventory)
        return [{"asset_id": f"D-{i:03d}", **a.model_dump(), "last_reviewed": self.today}
                for i, a in enumerate(inv.assets, start=1)]

    def ai_inventory(self, n: int = 8) -> list[dict]:
        prompt = "\n\n".join([self._context("AI tools generative AI register risk assessment", k=4),
                              P.AI_INVENTORY_INSTRUCTIONS.format(n=n)])
        inv = self.llm.generate_structured(prompt, P.SYSTEM_PERSONA, AIInventory)
        return [{"ai_id": f"AI-{i:03d}", **s.model_dump(), "last_reviewed": self.today}
                for i, s in enumerate(inv.systems, start=1)]

    # -- chat ----------------------------------------------------------------------------------
    def chat_reply(self, history: list[Turn], message: str) -> str:
        self._check(message)
        grounded = f"{self._context(message, k=5)}\n\nQUESTION\n{message}"
        return self.llm.chat([*history, ("user", grounded)], P.SYSTEM_PERSONA)
