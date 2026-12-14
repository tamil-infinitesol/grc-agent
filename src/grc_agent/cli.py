"""Command-line interface: `grc-agent --help`."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from . import __version__
from . import prompts as P
from .agent import DataGuardError, GRCAgent, missing_sections
from .config import Settings, global_env_file, load_settings, save_api_key
from .exporters import stamped, write_csv, write_md
from .guard import Finding
from .knowledge import KnowledgeBase
from .llm import LLMError
from .profile import QUESTIONS, OrgProfile, load_profile, save_profile

app = typer.Typer(
    help="GRC Agent - AI-assisted governance, risk and compliance (Gemini).",
    pretty_exceptions_show_locals=False,  # a traceback must never print the API key
)
kb_app = typer.Typer(help="Inspect the local knowledge base.")
app.add_typer(kb_app, name="kb")
console = Console()


def _print_version(value: bool) -> None:
    if value:
        console.print(f"grc-agent {__version__}", highlight=False)
        raise typer.Exit()


@app.callback(invoke_without_command=True)
def _main(
    ctx: typer.Context,
    _version: bool = typer.Option(False, "--version", "-V", callback=_print_version, is_eager=True,
                                  help="Print the version number and exit."),
) -> None:
    """Open interactive vCISO chat when invoked without a subcommand."""
    if ctx.invoked_subcommand is None:
        chat()

DATA_NOTICE = (
    "[bold]Data handling:[/bold] prompts go to the Google Gemini API. Do not enter PHI, CUI, customer "
    "data or secrets unless your Gemini terms (paid tier / Vertex AI with a BAA where required) and "
    "your AI policy allow it. Outputs are drafts: a qualified reviewer must approve them."
)


# -- helpers ---------------------------------------------------------------------------------------
def _interactive() -> bool:
    return sys.stdin.isatty() and os.getenv("GRC_NONINTERACTIVE", "").lower() not in {"1", "true", "yes"}


def _guard_hook(findings: list[Finding]) -> bool:
    console.print("[yellow]Possible sensitive data detected in what is about to be sent:[/yellow]")
    for f in findings:
        console.print(f"  - {f.kind}: {f.sample}")
    if not _interactive():
        return False
    return Confirm.ask("Send anyway?", default=False)


def _settings() -> Settings:
    return load_settings()


KEY_URL = "https://aistudio.google.com/apikey"


def _mask(key: str) -> str:
    return f"{key[:4]}...{key[-4:]}" if len(key) > 10 else "****"


def _prompt_for_key() -> str | None:
    """Ask for the Gemini key (hidden input), save it globally, and return it. None if skipped."""
    console.print(f"Get a Gemini API key from {KEY_URL}")
    try:
        key = Prompt.ask("Paste your Gemini API key (input is hidden, Enter to skip)",
                         password=True, default="", show_default=False).strip()
    except (EOFError, KeyboardInterrupt):
        return None
    if not key:
        return None
    path = save_api_key(key)
    console.print(f"[green]Saved key[/green] {_mask(key)} to {path}")
    return key


def _agent(settings: Settings, need_profile: bool = False) -> GRCAgent:
    from .llm import GeminiLLM

    key = settings.api_key
    if not key and _interactive():
        console.print("[yellow]No Gemini API key found.[/yellow]")
        key = _prompt_for_key()
    if not key:
        console.print("[red]GEMINI_API_KEY is not set.[/red] Run [bold]grc setup[/bold] to save your key, "
                      "or export GEMINI_API_KEY in your shell.")
        raise typer.Exit(2)
    profile = load_profile(settings.profile_path)
    if profile.is_empty():
        console.print("[yellow]No organization profile found. Outputs will be generic.[/yellow]")
        if need_profile and _interactive() and Confirm.ask("Run the profile questionnaire now?", default=True):
            profile = _run_init(settings, profile)
    kb = KnowledgeBase.from_folder(settings.knowledge_dir)
    llm = GeminiLLM(api_key=key, model=settings.model, temperature=settings.temperature,
                    fallback_models=settings.fallback_models, on_fallback=_fallback_notice)
    return GRCAgent(llm, kb, profile, guard_hook=_guard_hook)


def _fallback_notice(old: str, new: str) -> None:
    console.print(f"[yellow]Model {old} is unavailable; using {new} instead.[/yellow] "
                  f"[dim]Set GEMINI_MODEL={new} in ~/.grc-agent/.env to make this permanent.[/dim]")


def _ask_all(questions: list[str]) -> dict[str, str]:
    answers: dict[str, str] = {}
    if not questions:
        return answers
    console.print("[dim]Answer each question (press Enter to skip).[/dim]")
    for i, q in enumerate(questions, start=1):
        answers[q] = Prompt.ask(f"[cyan]{i}.[/cyan] {q}", default="", show_default=False)
    return answers


def _run_init(settings: Settings, current: OrgProfile) -> OrgProfile:
    console.print(Panel("Organization profile - every output is tailored to these answers.", style="cyan"))
    data = current.model_dump()
    for field, question, example in QUESTIONS:
        default = data.get(field) or ""
        hint = f" [dim](e.g., {example})[/dim]" if example and not default else ""
        data[field] = Prompt.ask(f"{question}{hint}", default=default, show_default=bool(default))
    profile = OrgProfile.model_validate(data)
    save_profile(profile, settings.profile_path)
    console.print(f"[green]Saved[/green] {settings.profile_path}")
    return profile


def _run(fn):
    try:
        return fn()
    except DataGuardError as exc:
        console.print(f"[red]{exc}[/red] Remove the sensitive data and try again.")
        raise typer.Exit(3) from exc


# -- commands --------------------------------------------------------------------------------------
@app.command()
def version() -> None:
    """Show the version, model, API key status, knowledge base and profile."""
    key_in_env = bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    s = _settings()
    console.print(f"[bold]GRC Agent[/bold] {__version__}")
    rows: list[tuple[str, str]] = [("Model", s.model)]
    if s.api_key:
        rows.append(("API key", f"[green]set[/green] ({_mask(s.api_key)}, from {_key_source(key_in_env)})"))
    else:
        rows.append(("API key", "[red]not set[/red] - run [bold]grc setup[/bold]"))
    docs = _count_docs(s.knowledge_dir)
    rows.append(("Knowledge", f"{docs} documents in {_short(s.knowledge_dir)}" if docs else
                 f"[yellow]no documents found[/yellow] in {_short(s.knowledge_dir)}"))
    rows.append(("Profile", _short(s.profile_path) if s.profile_path.exists() else
                 "[yellow]not set up[/yellow] - run [bold]grc init[/bold]"))
    for label, value in rows:
        console.print(f"  {label:<10} {value}", highlight=False, soft_wrap=True)


def _short(path: Path) -> str:
    """Show paths under the home folder as ~/..., for shorter, more readable output."""
    try:
        return str(Path("~") / Path(path).resolve().relative_to(Path.home().resolve()))
    except ValueError:
        return str(path)


def _key_source(key_in_env: bool) -> str:
    if key_in_env:
        return "environment variable"
    local = Path.cwd() / ".env"
    if local.is_file() and "GEMINI_API_KEY" in local.read_text(encoding="utf-8", errors="ignore"):
        return _short(local)
    return _short(global_env_file())


def _count_docs(folder: Path) -> int:
    from .knowledge import SUPPORTED

    if not folder.is_dir():
        return 0
    return sum(1 for p in folder.rglob("*") if p.suffix.lower() in SUPPORTED
               and not p.name.startswith(("README", "NOTICE")))


@app.command()
def setup() -> None:
    """Save or replace your Gemini API key (stored in ~/.grc-agent/.env)."""
    s = _settings()
    if s.api_key:
        console.print(f"Current key: {_mask(s.api_key)}. Paste a new one to replace it, or press Enter to keep it.")
    if _prompt_for_key() is None:
        if s.api_key:
            console.print("Kept the current key.")
        else:
            console.print(f"[yellow]No key saved.[/yellow] Run [bold]grc setup[/bold] again when you have one "
                          f"(or put GEMINI_API_KEY=... in {global_env_file()}).")
            raise typer.Exit(2)


@app.command()
def init() -> None:
    """Create or update the organization profile (~/.grc-agent, or .grc/ if this folder has one)."""
    s = _settings()
    _run_init(s, load_profile(s.profile_path))


@app.command()
def policy(
    title: str = typer.Argument(..., help='Policy title, e.g. "Access Control Policy"'),
    questions: bool = typer.Option(True, "--questions/--no-questions", help="Ask clarifying questions first."),
) -> None:
    """Draft an audit-ready policy in the standard 8-section format."""
    s = _settings()
    agent = _agent(s, need_profile=True)
    console.print(DATA_NOTICE)
    answers: dict[str, str] = {}
    if questions and _interactive():
        with console.status("Preparing clarifying questions..."):
            qs = agent.policy_questions(title)
        answers = _ask_all(qs)
    with console.status(f"Drafting {title}..."):
        text = _run(lambda: agent.draft_policy(title, answers))
    gaps = missing_sections(text)
    if gaps:
        console.print(f"[yellow]Warning: missing sections {gaps}. Review before use.[/yellow]")
    path = write_md(text, stamped(s.output_dir / "policies", title, "md"))
    console.print(Markdown(text[:3000] + ("\n\n..." if len(text) > 3000 else "")))
    console.print(f"\n[green]Saved[/green] {path}")


@app.command()
def gap(
    framework: str = typer.Argument(..., help=f"One of: {', '.join(P.FRAMEWORKS)}"),
    state: Path | None = typer.Option(None, help="File describing your current state (md/txt)."),
    scope: str = typer.Option("", help='Limit scope, e.g. "Access control" or "Annex A.8".'),
    max_items: int = typer.Option(25, help="Maximum findings to return."),
    questions: int = typer.Option(10, help="Questionnaire length when no --state file is given (0 to skip)."),
) -> None:
    """Run a framework gap analysis and export CSV + Markdown."""
    framework = framework.lower()
    if framework not in P.FRAMEWORKS:
        console.print(f"[red]Unknown framework.[/red] Choose from: {', '.join(P.FRAMEWORKS)}")
        raise typer.Exit(1)
    s = _settings()
    agent = _agent(s, need_profile=True)
    console.print(DATA_NOTICE)
    current = state.read_text(encoding="utf-8") if state else ""
    if not current and questions and _interactive():
        with console.status("Building current-state questionnaire..."):
            qs = agent.gap_questions(framework, scope, questions)
        current = "\n".join(f"Q: {q}\nA: {a or '(no answer)'}" for q, a in _ask_all(qs).items())
    with console.status(f"Analysing gaps against {P.framework_label(framework)}..."):
        report = _run(lambda: agent.gap_analysis(framework, current, scope, max_items))
    base = s.output_dir / "gap-analysis"
    csv_path = write_csv([i.model_dump() for i in report.items], stamped(base, f"{framework}-gaps", "csv"))
    md_path = write_md(GRCAgent.gap_markdown(framework, report, agent.today),
                       stamped(base, f"{framework}-gap-report", "md"))
    table = Table(title=f"{framework.upper()} readiness {report.readiness_percent}%")
    for col in ("Control", "Status", "Risk", "Remediation"):
        table.add_column(col, overflow="fold")
    for i in report.items[:15]:
        table.add_row(f"{i.control_id} {i.control_name}", i.status, i.risk_level, i.remediation)
    console.print(table)
    console.print(f"[green]Saved[/green] {csv_path}\n[green]Saved[/green] {md_path}")


@app.command("map")
def map_controls(
    topic: str = typer.Argument(..., help='Domain to crosswalk, e.g. "access control" or "all"'),
    frameworks: str = typer.Option("", help="Comma list; default = profile frameworks or SOC2/ISO27001/CMMC/42001."),
    max_items: int = typer.Option(20, help="Maximum rows."),
) -> None:
    """Build a cross-framework control mapping matrix (CSV)."""
    s = _settings()
    agent = _agent(s)
    fws = [f.strip() for f in frameworks.split(",") if f.strip()] or None
    with console.status(f"Mapping controls for {topic}..."):
        cw = agent.crosswalk(topic, fws, max_items)
    path = write_csv([r.model_dump() for r in cw.rows], stamped(s.output_dir / "control-mapping", topic, "csv"))
    table = Table(title=f"Crosswalk - {topic}")
    for col in ("Objective", "SOC 2", "ISO 27001", "CMMC", "ISO 42001"):
        table.add_column(col, overflow="fold")
    for r in cw.rows[:15]:
        table.add_row(r.control_objective, r.soc2, r.iso27001, r.cmmc, r.iso42001)
    console.print(table)
    console.print(f"[green]Saved[/green] {path}")


@app.command()
def risk(
    count: int = typer.Option(15, help="Number of risks to generate."),
    focus: str = typer.Option("", help='Optional focus, e.g. "Azure to AWS migration" or "generative AI".'),
) -> None:
    """Generate a scored starter risk register (5x5 likelihood x impact)."""
    s = _settings()
    agent = _agent(s, need_profile=True)
    with console.status("Building risk register..."):
        rows = _run(lambda: agent.risk_register(count, focus))
    path = write_csv(rows, stamped(s.output_dir / "risk-register", focus or "risk-register", "csv"))
    table = Table(title="Risk register (sorted by inherent score)")
    for col in ("ID", "Risk", "L", "I", "Score", "Rating", "Owner"):
        table.add_column(col, overflow="fold")
    for r in rows:
        table.add_row(r["risk_id"], r["title"], str(r["likelihood"]), str(r["impact"]),
                      str(r["inherent_score"]), r["inherent_rating"], r["owner"])
    console.print(table)
    console.print(f"[green]Saved[/green] {path}")


@app.command()
def inventory(
    kind: str = typer.Argument("ai", help="ai = AI system inventory (ISO 42001); data = data inventory"),
    count: int = typer.Option(10, help="Number of starter entries."),
) -> None:
    """Generate a starter Data or AI System inventory (CSV)."""
    s = _settings()
    agent = _agent(s, need_profile=True)
    kind = kind.lower()
    if kind not in {"ai", "data"}:
        console.print("[red]kind must be 'ai' or 'data'[/red]")
        raise typer.Exit(1)
    with console.status(f"Building {kind} inventory..."):
        rows = agent.ai_inventory(count) if kind == "ai" else agent.data_inventory(count)
    path = write_csv(rows, stamped(s.output_dir / "inventories", f"{kind}-inventory", "csv"))
    console.print(f"[green]{len(rows)} entries saved[/green] {path}")


@app.command()
def chat() -> None:
    """Interactive vCISO chat grounded in your knowledge base. Type /exit to quit."""
    s = _settings()
    agent = _agent(s)
    console.print(Panel(f"GRC Agent chat | {s.model} | {len(agent.kb.chunks)} knowledge chunks\n{DATA_NOTICE}",
                        style="cyan"))
    history: list[tuple[str, str]] = []
    transcript: list[str] = []
    while True:
        try:
            msg = Prompt.ask("[bold cyan]you[/bold cyan]")
        except (EOFError, KeyboardInterrupt):
            break
        if msg.strip() in {"/exit", "/quit"}:
            break
        if msg.strip() == "/save":
            path = write_md("\n\n".join(transcript), stamped(s.output_dir / "chats", "chat", "md"))
            console.print(f"[green]Saved[/green] {path}")
            continue
        if not msg.strip():
            continue
        try:
            with console.status("Thinking..."):
                reply = agent.chat_reply(history, msg)
        except DataGuardError as exc:
            console.print(f"[red]{exc}[/red]")
            continue
        except LLMError as exc:
            console.print(f"[red]{exc}[/red]")
            continue
        history += [("user", msg), ("model", reply)]
        history = history[-20:]  # keep the last 10 exchanges
        transcript += [f"**You:** {msg}", f"**GRC Agent:**\n\n{reply}"]
        console.print(Markdown(reply))


@kb_app.command("list")
def kb_list() -> None:
    """List documents loaded into the knowledge base."""
    s = _settings()
    kb = KnowledgeBase.from_folder(s.knowledge_dir)
    table = Table(title=f"Knowledge base: {s.knowledge_dir}")
    table.add_column("Document")
    table.add_column("Chunks", justify="right")
    for name, n in sorted(kb.sources.items()):
        table.add_row(name, str(n))
    console.print(table)


@kb_app.command("search")
def kb_search(query: str, k: int = typer.Option(5, "--k", "-k", help="Number of results.")) -> None:
    """Search the knowledge base locally (no API call)."""
    s = _settings()
    kb = KnowledgeBase.from_folder(s.knowledge_dir)
    for chunk, score in kb.search(query, k):
        console.print(Panel(chunk.text[:700], title=f"{chunk.citation} | score {score:.2f}", title_align="left"))


def main() -> None:
    """Console entry point: show actionable errors instead of tracebacks."""
    try:
        app()
    except LLMError as exc:
        console.print(f"[red]{exc}[/red]")
        sys.exit(4)
    except KeyboardInterrupt:
        console.print("\nCancelled.")
        sys.exit(130)
    except Exception as exc:
        if os.getenv("GRC_DEBUG", "").lower() in {"1", "true", "yes"}:
            raise
        console.print(f"[red]Unexpected error:[/red] {type(exc).__name__}: {exc}\n"
                      "[dim]Run again with GRC_DEBUG=1 for full details, and report it if it keeps happening.[/dim]")
        sys.exit(1)


if __name__ == "__main__":
    main()
