# GRC Agent

An AI governance, risk and compliance assistant for the command line, powered by **Google Gemini**.
It acts as a vCISO / Lead GRC Consultant across **SOC 2, ISO/IEC 27001, CMMC 2.0, ISO/IEC 42001, HIPAA and
CIS Controls v8.1**, and grounds its answers in your own documents.

| Command | What you get |
|---|---|
| `grc-agent init` | Organization profile questionnaire (industry, size, stack, data types, frameworks…) used to tailor every output |
| `grc-agent policy "Access Control Policy"` | Asks clarifying questions, then drafts an audit-ready policy in the standard 8-section format → Markdown |
| `grc-agent gap soc2` | Current-state questionnaire (or `--state file.md`), then scored gap analysis with remediation, owner, evidence and phase → CSV + Markdown report |
| `grc-agent map "access control"` | Cross-framework control crosswalk (SOC 2 / ISO 27001 / CMMC / ISO 42001 / HIPAA / CIS) → CSV |
| `grc-agent risk --focus "Azure to AWS migration"` | Starter risk register, scored locally on a 5×5 likelihood × impact matrix → CSV |
| `grc-agent inventory ai` / `inventory data` | ISO 42001 AI system inventory or data inventory → CSV |
| `grc-agent chat` | Interactive vCISO chat that cites your knowledge base as `[K1]`, `[K2]` (`/save` to export, `/exit` to quit) |
| `grc-agent kb list` / `kb search "query"` | Inspect and search the knowledge base locally (no API call) |

Every policy follows this structure: **Policy Name · Objective/Purpose · Scope · Roles & Responsibilities ·
Policy Statements · Compliance & Enforcement · Related Documents · Revision History**. The agent checks
the draft and warns you if a section is missing.

---

## Install

Windows (PowerShell):

```powershell
irm https://grc-agent-nine.vercel.app/install.ps1 | iex
```

macOS / Linux:

```bash
curl -LsSf https://grc-agent-nine.vercel.app/install.sh | sh
```

The installer asks for your Gemini API key and saves it to `~/.grc-agent/.env`. If you skip it, `grc` asks
the first time you run it; change it later with `grc setup`. Check the install with `grc version`.
To update, run the install command again.

Uninstall (asks before deleting your saved key and profile; set `GRC_PURGE=1` to delete them without asking):

```powershell
irm https://grc-agent-nine.vercel.app/uninstall.ps1 | iex      # Windows
```

```bash
curl -LsSf https://grc-agent-nine.vercel.app/uninstall.sh | sh  # macOS / Linux
```

### Model

The default model is `gemini-3.5-flash-lite`. Set `GEMINI_MODEL` in `~/.grc-agent/.env` to use another one.
If your model is retired for your key or overloaded, `grc` switches to the next one in
`GEMINI_FALLBACK_MODELS` (default `gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.5-flash`) and tells you.
Set `GEMINI_FALLBACK_MODELS=` (empty) to turn fallback off. Errors are shown as one-line messages; set
`GRC_DEBUG=1` to see the full traceback.

## 1. Quick start (from source)

Requirements: Python 3.10+ and a Gemini API key ([Google AI Studio](https://aistudio.google.com/apikey)).

```bash
git clone https://github.com/<you>/grc-agent.git
cd grc-agent
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e .
cp .env.example .env                                    # then paste your key into .env
grc-agent version                                       # confirms the key is detected
grc-agent init                                          # one-time organization profile
```

Then, for example:

```bash
grc-agent policy "Information Security Policy"
grc-agent gap iso27001 --scope "Annex A.8 technological controls"
grc-agent gap soc2 --state examples/current_state_example.md
grc-agent map all --frameworks soc2,iso27001,cmmc,iso42001
grc-agent risk --count 20 --focus "generative AI and PHI"
grc-agent inventory ai --count 10
grc-agent chat
```

Outputs are written to `output/` (git-ignored), date-stamped, for example
`output/policies/information-security-policy_2026-12-12.md`.

## 2. Knowledge base

Anything in `knowledge/` (`.md`, `.txt`, `.csv`, `.pdf`) is indexed locally with BM25 keyword search.
For each request only the most relevant excerpts (about 9 KB at most) are sent to Gemini and cited as `[K#]`. Bundled:

- CIS Critical Security Controls v8.1 guide (CC BY-NC-ND 4.0, see `knowledge/NOTICE.md`)
- HIPAA Acceptable Use clause, its evidence matrix, and the Azure → AWS migration checklist (45 CFR + Ohio)

Add your own policies, SOPs, prior audit reports or control matrices to make answers specific to you.

## 3. Hosting on GitHub

1. Create a **private** repository (the knowledge base contains internal documents and CIS content
   licensed for non-commercial use) and push this folder.
2. **Settings → Secrets and variables → Actions → New repository secret**
   - `GEMINI_API_KEY`: your key (required to run the agent in Actions)
   - `GRC_ORG_PROFILE`: optional; paste the contents of your local `.grc/org_profile.yaml`
   - Variable `GEMINI_MODEL`: optional; overrides the default model (`gemini-3.5-flash-lite`)
3. **CI** (`.github/workflows/ci.yml`) runs lint and the test suite on every push and pull request.
   It uses a fake model, so it never needs the key.
4. **Run the agent from the browser:** go to **Actions → Run GRC Agent → Run workflow**, pick a command and target
   (for example `policy` / `Incident Response Policy`). Results are attached to the run as a downloadable artifact.
   For gap analyses, commit a `current-state/<framework>.md` file (for example `current-state/soc2.md`) and it is used automatically.

Workflow inputs reach the shell only through environment variables, so a crafted input cannot inject commands. The
workflow runs with read-only repository permissions.

## 4. Security and data handling

- **API key:** kept in `.env` (git-ignored) locally and in GitHub Secrets in Actions. Never commit it.
  Restrict the key in Google Cloud (API restriction to the Generative Language API) and rotate it periodically.
- **What leaves your machine:** your prompt, your organization profile and the matching knowledge excerpts go to
  the Gemini API. Under Google's terms, content sent on the **free (unpaid) tier may be used to improve
  Google's products and may be reviewed by people**. For anything sensitive, use a paid tier or Vertex AI under
  terms your legal team has approved. PHI must not be sent without a BAA covering the service.
- **Outbound guard:** before sending, the agent scans for SSNs, card numbers (Luhn-checked), cloud and GitHub
  keys, private keys, password assignments and MRNs. When it finds a match it asks you to confirm, and in
  non-interactive mode (Actions) it blocks the request. It is a safety net, not a DLP control.
- **Output hygiene:** CSV cells that begin with `=`, `+`, `-` or `@` are escaped to prevent spreadsheet formula
  injection. Risk scores are computed locally, not taken from the model.
- **Human review:** every output is a draft. A qualified owner must review it, verify control IDs marked
  `(verify ID)`, and approve it before it becomes an official policy or audit artifact. This matches the
  human-review requirement in clause X.6(c) of your AUP.

## 5. Project layout

```
src/grc_agent/
  cli.py         Typer commands
  agent.py       Core logic (policy, gap, map, risk, inventory, chat), with no I/O, so it can be tested
  llm.py         Gemini wrapper (google-genai), structured JSON output, retry on 429/5xx
  knowledge.py   Document loader + BM25 retrieval with citations
  prompts.py     vCISO persona, policy template, framework catalogue, task prompts
  schemas.py     Pydantic schemas for structured outputs
  profile.py     Organization profile questionnaire + YAML storage
  guard.py       Outbound sensitive-data scanner
  exporters.py   CSV / Markdown writers
knowledge/       Documents the agent cites
examples/        Sample current-state input
tests/           Pytest suite (fake LLM, no network)
.github/workflows/  CI and the on-demand "Run GRC Agent" workflow
```

## 6. Development

```bash
pip install -e ".[dev]"
ruff check src tests
pytest -q
```

To add a framework, add it to `FRAMEWORKS` in `prompts.py`. For a new output type, add a schema in
`schemas.py`, a method in `agent.py` and a command in `cli.py`.

## 7. Limitations

- LLM output can be wrong. Control identifiers, regulatory citations and legal interpretations need checking
  by your GRC lead, auditor or counsel.
- Retrieval is keyword-based. It works well for control IDs and regulatory terms. For very large document
  sets, consider adding embeddings.
- This tool supports compliance work. It does not certify compliance.
