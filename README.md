# Job Tracker + Support Agents — README

**Local-first, file-first job application tracker with LLM-driven agents.**
This project helps you manage job applications, auto-generate tailored resumes, build interview question banks, run mock interviews, and keep an audit trail — all using local files (Markdown / YAML / Excel) and a Streamlit UI. LLM usage is pluggable and configurable (Ollama, OpenAI, Gemini, or a mock provider).

> Repo status: design + specs ready. Starter skeleton and docs are included. Follow the Quick Start to get a working local skeleton and the Phase roadmap to finish features iteratively.

---

## Table of contents

* [What this is](#what-this-is)
* [Key principles](#key-principles)
* [Quick start (dev)](#quick-start-dev)
* [Environments & configuration (.env)](#environments--configuration-env)
* [Folder layout (file-first)](#folder-layout-file-first)
* [How the agents work — brief](#how-the-agents-work---brief)
* [Important workflows](#important-workflows)
* [Running tests & CI](#running-tests--ci)
* [PDF export & dependencies](#pdf-export--dependencies)
* [Optional features (vectors, calendar, email parsing)](#optional-features-vectors-calendar-email-parsing)
* [Logging, audit & backups](#logging-audit--backups)
* [Coding / PR / contribution standards](#coding--pr-contribution-standards)
* [Roadmap & priorities](#roadmap--priorities)
* [Troubleshooting & FAQs](#troubleshooting--faqs)
* [License](#license)
* [Docs](#docs)

---

## What this is

A modular system to:

* Create and maintain a **job folder** per application (Markdown + YAML + generated PDF).
* Generate tailored resumes from a **master Markdown template** (Jinja-style placeholders).
* Build and store **question banks** per job for interview prep and mock interviews.
* Provide a **Streamlit UI** for dashboard, job viewer, chat, and downloads.
* Use **LLM agents** (pluggable) to orchestrate tasks — create job folder, generate resume, update index, create questions.
* Store everything as files (no SQL DB) — optionally index with a vector DB (FAISS) for semantic search.

---

## Key principles

* **File-first**: data persists as files under `/master`, `/jobs`, `/data`, `/logs`.
* **Pedantic objects**: Pydantic/dataclass models in memory, persisted to files via `storage/file_store.py`.
* **Agent tools**: Agents must call deterministic tool functions to modify files; audit log records every change.
* **Pluggable LLMs**: `LLM_PROVIDER` environment variable chooses between `mock`, `ollama`, `openai`, `gemini`.
* **Idempotency & versioning**: Tools must be safe to re-run or create new versioned artifacts.

---

## Quick start (dev)

> Tested with Python 3.10+. Use a virtualenv.

```bash
# 1. Clone
git clone <repo-url>
cd job-agent

# 2. Create venv & install
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
# .venv\Scripts\activate         # Windows PowerShell

pip install -r requirements.txt

# 3. Copy .env example and fill keys
cp .env.example .env
# Edit .env to set LLM_PROVIDER and any API keys

# 4. Create required folders (if not provided)
mkdir -p master jobs data logs vectors exports

# 5. Put a master resume in `master/master_resume.md` (sample template provided)
#    Put a base question bank in `master/master_questions.md`

# 6. Run Streamlit UI
streamlit run src/streamlit_app.py
```

Open the Streamlit UI at the printed local URL (usually [http://localhost:8501](http://localhost:8501)).

---

## Environments & configuration (.env)

Create a `.env` file at project root. Example variables:

```env
# Core
PROJECT_ROOT=/path/to/job-agent
LLM_PROVIDER=mock        # mock | ollama | openai | gemini

# Ollama (if using)
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=ollama/model-name

# OpenAI
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

# Gemini (if using)
GEMINI_API_KEY=...

# Other options
FAISS_ENABLED=false
EXPORT_PDF_BACKEND=pandoc  # pandoc | weasyprint | wkhtmltopdf

# Logging
LOG_LEVEL=INFO
```

**Switch LLM provider** by changing `LLM_PROVIDER` and adding the provider-specific envs. No code changes required.

---

## Folder layout (file-first)

Canonical layout (examples):

```
/project-root/
  /master/
    master_resume.md
    master_questions.md
    templates.yml
    metadata.yaml
  /jobs/
    2025-10-26_acme_senior-ml/
      metadata.yaml
      job_posting.md
      resume.md
      resume.pdf
      questions.md
      notes.md
      mock_answers.md
  /data/
    jobs_index.yaml
    jobs_tracker.xlsx  # optional
  /vectors/
    faiss.index
    embeddings.npy
  /logs/
    app.log
    audit.log
  /exports/
  /src/
    storage/
      file_store.py
      pedantic_models.py
    agents/
      orchestrator.py
      resume_agent.py
      interview_agent.py
    llm/
      provider.py
    utils/
      ats.py
      calendar.py
      email_parser.py
    streamlit_app.py
  requirements.txt
  .env
```

---

## How the agents work — brief

Agents are LLM-driven orchestrators that perform high-level tasks by calling deterministic local tools. Example tools (exposed functions in `storage/file_store.py`):

* `create_job_folder(metadata, job_posting_text) -> Path`
* `generate_resume_from_template(master_resume_path, replacements, dest_folder) -> Path`
* `export_resume_pdf(resume_md_path) -> Path`
* `create_question_bank(job_folder, base_questions, generated_questions) -> Path`
* `update_jobs_index(job_metadata) -> None`
* `log_agent_action(agent_name, action, details) -> None`

**Rules for agents** (must be followed by all agent implementations):

* Do not write files directly to arbitrary paths; use tools.
* After each tool call, append an audit log entry (structured JSON).
* For destructive or irreversible actions, ask the user and record confirmation in the audit log.
* Provide a human-readable summary after any automated flow.

---

## Important workflows

### Create job (user-driven flow)

1. User provides job posting (paste) and minimal metadata (company, title) via UI or chat.
2. Orchestrator validates (asks clarifying Q if needed).
3. Orchestrator calls:

   * `create_job_folder(...)`
   * `generate_resume_from_template(...)` (using `master/master_resume.md`)
   * `export_resume_pdf(...)`
   * `create_question_bank(...)` (from `master/master_questions.md` + LLM-generated extra questions)
   * `update_jobs_index(...)`
4. System returns download links and a short summary + recommended next steps.

### Mock interview

* Interview agent reads `jobs/.../questions.md`, prompts user sequentially, stores answers in `mock_answers.md`, runs scoring (heuristic or LLM rubric), appends results to `notes.md`.

---

## Running tests & CI

Run unit tests with pytest:

```bash
# in venv
pytest -q
```

CI should run:

* `black --check`
* `ruff` / `flake8`
* `pytest`

Test guidelines:

* Use `tmp_path` fixtures for file IO tests (no repo pollution).
* Include fixtures under `tests/fixtures/`.

---

## PDF export & dependencies

Three options to render markdown → PDF:

1. **Pandoc** (recommended)

   * Install `pandoc` (system package) and use it to render `resume.md` → `resume.pdf`.
2. **WeasyPrint** (pure Python, depends on system libs)
3. **wkhtmltopdf** (HTML→PDF)

Set preference in `.env` (`EXPORT_PDF_BACKEND=pandoc`) and document installation requirements in README.

---

## Optional features & technical notes

* **Vector search (optional)**: Use FAISS to index resume / job posting embeddings for similarity search. Toggle via `.env` (`FAISS_ENABLED=true`).
* **Calendar integration**: Export ICS files and (optionally) push to Google Calendar via OAuth.
* **Email parsing**: Start with manual paste parsing; later add Gmail/IMAP ingestion + spaCy NER extraction.
* **Auto-fill**: Playwright-based auto-fill must be opt-in and gated with explicit confirmations.

---

## Logging, audit & backups

* **Structured logs**: `logs/app.log` (JSON) for ops; `logs/audit.log` append-only for agent actions (one JSON per line).
* **Backup**: Use `scripts/backup.sh` (zip `/master` + `/jobs`) for manual backups.
* **Audit log example**:

```json
{"ts":"2025-10-26T12:10:00+05:30","agent":"orchestrator","action":"create_job_folder","job_id":"2025-10-26_acme_senior-ml","files":["metadata.yaml","job_posting.md"]}
```

---

## Coding / PR / contribution standards (summary)

* Python 3.10+, follow **PEP8**, format with **black** (line length 88), lint with **ruff**.
* Use **type hints** and Pydantic/dataclasses for models.
* Docstrings: Google style for all public code.
* Tests required for new features; integration tests for flows.
* Branches: `feature/<name>`; PRs must follow **Conventional Commits** format and include a reviewer checklist and required test updates.

See full guidelines in `project_guidelines.md`.

---

## Roadmap & priorities (short)

**Phase 0 (now)**: File-store primitives + Streamlit skeleton + mock LLM provider.
**Phase 1**: Resume template + export PDF + UI preview.
**Phase 2**: Jobs index & CSV/XLSX export.
**Phase 3**: Question bank & mock interviews.
**Phase 4**: Full orchestrator agent.
**Phase 5**: Real LLM provider adapters & embeddings.
**Phase 6**: ATS scoring & analytics + calendar.
**Phase 7**: Email parsing & safe auto-fill.
**Phase 8**: Cloud readiness & hardening.

See `phase_breakdown.md` for details.

---

## Troubleshooting & FAQs

**Q: Streamlit doesn't start / missing module**
A: Activate your venv and `pip install -r requirements.txt`. If missing system dependencies for PDF export, install `pandoc` or appropriate tool per README.

**Q: LLM provider errors**
A: Check `.env` variables for correct keys and base URLs. Use `LLM_PROVIDER=mock` for offline testing.

**Q: Files not being generated**
A: Check `logs/audit.log` for audit entries and `logs/app.log` for errors. Ensure `master/master_resume.md` exists and is valid.

**Q: How to back up data**
A: Use `scripts/backup.sh` (will be provided) to zip `/jobs` and `/master` or manually copy these folders.

---

## License

This project is OSS-ready. Default: **MIT License**. Add `LICENSE` to the repo when you decide.

---

## Docs

You’ll find more detailed docs in these files (already created):

* `architecture.md` — architecture diagram, data model specs, tool contracts.
* `phase_breakdown.md` — phased development plan with acceptance criteria.
* `project_guidelines.md` — strict project coding & operational standards.

---

If you want, I can now:

* Generate a runnable Streamlit skeleton (`src/streamlit_app.py`) wired to the mock provider and basic file-store helpers, or
* Create `.env.example` and `requirements.txt` stubs, or
* Scaffold `storage/file_store.py` and `pedantic_models.py` with unit tests.

Pick one and I’ll produce the code and test files right here.
