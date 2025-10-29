# Phase-wise Breakdown — Job Tracker + Support Agents

This file gives a phase-by-phase decomposition suitable for LLM agents and developers. Each phase lists goals, tasks, acceptance criteria, testing notes, and expected outputs. The phases are ordered to allow rework without breaking later phases.

---
## Phase 0 — Project Kickoff & Core File-First Infrastructure (PRIORITY: High)

**Goal:** Create a runnable skeleton with file-store primitives, Streamlit skeleton, and LLM provider wiring (mock).

**Tasks:**
1. Repo scaffolding: create project structure and install base deps.
2. Implement `storage/file_store.py` :
   - create_job_folder(metadata, posting_text)
   - read_metadata(path)
   - write_metadata(path, metadata)
   - list_jobs(root_jobs_dir)
3. Implement `pedantic_models.py` (Pydantic dataclasses): Job, Resume, Question.
4. Streamlit skeleton (`streamlit_app.py`):
   - Dashboard: lists `/jobs` folders by reading `data/jobs_index.yaml` or scanning `jobs/`
   - Job viewer: open job folder, view files, download buttons
   - Chat panel: send user text (calls orchestrator stub)
5. LLM provider skeleton (`src/llm/provider.py`) with `mock` implementation and env-switch.
6. Logging setup (structured JSON logs) and `logs/audit.log` append-only.
7. Unit tests for file store functions using `pytest` + `tmp_path`.

**Acceptance criteria:**
- Running `streamlit run streamlit_app.py` shows dashboard and can create job folder via UI form.
- File store unit tests pass locally.
- Audit log records job folder creation events.

---
## Phase 1 — Resume Module & Export (PRIORITY: High)

**Goal:** Implement master resume template handling, templating/replacement, and PDF export.

**Tasks:**
1. Implement `generate_resume_from_template(master_resume, replacements, dest_folder)`.
2. Support Jinja-style templating for `master_resume.md`.
3. Implement `export_resume_pdf(resume_md_path)` using `pandoc` or HTML->PDF fallback (`weasyprint`/`pdfkit`). Add instructions for local dependency installation.
4. Add Streamlit UI elements to preview resume.md and download PDF.
5. Add unit/integration tests for the resume pipeline (mock pandoc if necessary).

**Acceptance criteria:**
- User can create a job and click "Generate Resume" which creates `resume.md` and `resume.pdf` in job folder.
- Resume PDF is downloadable and matches the rendered markdown content (basic visual check).
- Tests cover templating logic and file outputs.

---
## Phase 2 — Tracker Index & Excel Export (PRIORITY: Medium)

**Goal:** Provide a flat index for overview and CSV/Excel export for external usage.

**Tasks:**
1. Implement `update_jobs_index(job_metadata)` to maintain `data/jobs_index.yaml` and optionally `data/jobs_tracker.xlsx` (pandas + openpyxl).
2. Add Streamlit filters: status, company, date-range. Enable CSV/XLSX export.
3. Implement tests for index update logic and export correctness.

**Acceptance criteria:**
- Index file updates on job creation and edit.
- UI can export CSV/XLSX representing current filtered view.

---
## Phase 3 — Question Bank & Mock Interview (PRIORITY: High)

**Goal:** Build Q-bank CRUD and a mock-interview flow where the user can practice and save answers.

**Tasks:**
1. Implement `create_question_bank(job_folder, base_questions, generated_questions)` which writes `questions.md` and `questions.yaml`.
2. Implement Interview Agent flow to run questions sequentially and store answers (`mock_answers.md`).
3. Implement an LLM rubric scorer for answers in `utils/` (can be model-based or heuristic).
4. Add UI controls for starting a mock interview, recording answers, and viewing scored feedback.
5. Unit/integration tests for Q-bank read/write, interview flow, and scoring.

**Acceptance criteria:**
- Agent can generate questions for a job and save them.
- User can run a mock interview via UI and get a scored feedback summary saved under the job folder.

---
## Phase 4 — Full Orchestrator & Agent Tooling (PRIORITY: High)

**Goal:** Implement orchestrator agent that automates the workflow: job folder creation → resume generation → question creation → index update → audit logging.

**Tasks:**
1. Build `agents/orchestrator.py`. It accepts structured user input (or raw text + parsing) and coordinates calls to `file_store` tools.
2. Implement robust parsing/validation: if required fields are missing, orchestrator asks clarifying question (UI or conversational).
3. Add unit tests for orchestrator (use mock LLM provider and temp filesystem).
4. Implement prompt templates under `/src/agents/prompts/` and document tool contract in comments.
5. Integrate `log_agent_action` after each tool invocation.

**Acceptance criteria:**
- User can send a single command: "Prepare job for X" and end-to-end artifacts (resume, pdf, questions) are created and indexed.
- All actions recorded in audit log with timestamps and file lists.

---
## Phase 5 — LLM Provider Integration & Config (PRIORITY: Medium)

**Goal:** Replace mock provider with configurable real providers (OLLAMA / OpenAI / Gemini), and add embeddings support (pluggable).

**Tasks:**
1. Implement `src/llm/provider.py` adapters:
   - Ollama HTTP adapter
   - OpenAI (chat & embeddings)
   - Google Gemini (if API available)
   - A common `generate()` and `embed()` interface
2. Add env configuration and secure key handling.
3. Add integration tests that run conditionally (use `pytest` markers) or mocked network calls.
4. Implement embeddings pipeline and optional FAISS index builder (local).

**Acceptance criteria:**
- Switching `LLM_PROVIDER` env var changes provider used without code edits.
- Embeddings produced and optionally persisted to `vectors/` for similarity queries.

---
## Phase 6 — ATS Scoring, Analytics, Calendar (PRIORITY: Medium)

**Goal:** Add ATS heuristics scoring, analytics dashboard, and calendar follow-ups (ICS + Google Calendar integration).

**Tasks:**
1. Implement `utils/ats.py` heuristic functions and add UI scoring view with improvement suggestions.
2. Build analytics UI page: applications funnel, time-in-stage, per-template success rates (read-only, using files).
3. Implement calendar export (ICS) and optional Google Calendar OAuth integration for events.
4. Tests for ATS heuristics (unit) and ICS creation (integration).

**Acceptance criteria:**
- ATS score is shown per-resume, saved in `metadata.yaml`.
- Analytics page renders charts from local files (use Python charting libs compatible with Streamlit).
- Calendar events exportable as `.ics` and can be pushed to Google Calendar after OAuth consent.

---
## Phase 7 — Email & Portal Parsing, Auto-fill (PRIORITY: Low)

**Goal:** Implement email/job-posting parsing and optional auto-fill capabilities (Playwright).

**Tasks:**
1. Implement `utils/email_parser.py` using regex + spaCy NER to extract job info from pasted emails or ingested messages.
2. Implement optional Playwright-based auto-fill module for job portals (explicit user opt-in only with confirmations).
3. Add tests for parser heuristics and guidelines for safe auto-fill operations (no credential exposure).

**Acceptance criteria:**
- Parser can reliably extract company, title, location, and contact from sample emails with reasonable accuracy (~70% for sample set).
- Auto-fill module is gated behind an explicit UI consent and a safety prompt flow.

---
## Phase 8 — Cloud-ready & Hardening (PRIORITY: Low)

**Goal:** Prepare the app for cloud deployment (GCP/AWS), containerization, and security hardening.

**Tasks:**
1. Add Dockerfile & docker-compose for local dev and cloud deployment patterns.
2. Add secrets handling (use GCP Secret Manager or AWS Secrets Manager examples in README).
3. Harden logging (don’t log secrets), add monitoring hooks and backup/export routines.
4. Performance tuning for vector operations and LLM batching.

**Acceptance criteria:**
- App is containerizable and cloud deployment README is provided.
- Secrets handling examples exist and CI does not leak keys.

---
# Cross-phase Requirements (non-negotiable)

- **Tests:** Every module must include unit tests. Integration tests for flows that involve multiple modules.
- **Audit logs:** All agent actions must be recorded with structured JSON entries and file path lists.
- **Idempotency & Versioning:** Tools should be idempotent or produce versioned outputs to avoid accidental overwrites.
- **Prompts & Tool Specs:** Keep prompts in `/src/agents/prompts/` and document tool contracts; do not hardcode endpoints into prompts.
- **CI / PR Rules:** PRs must include tests for new features; failing tests block merges.

---
# Deliverables per phase (short)**

- Phase 0: Repo skeleton, file-store primitives, Streamlit skeleton, basic tests.
- Phase 1: Resume pipeline and PDF export + UI preview.
- Phase 2: Jobs index & export capabilities.
- Phase 3: Q-bank & mock interview.
- Phase 4: Full orchestrator + agent logs.
- Phase 5: LLM Provider adapters & embeddings option.
- Phase 6: ATS scoring & analytics + calendar integration.
- Phase 7: Email parsing & optional autofill.
- Phase 8: Dockerized cloud-readiness + secrets examples.

---
# Notes for agents

- When making changes, leave hooks for future features (e.g., return embeddings metadata after generating docs).
- Prefer conservative defaults and explicit user confirmations for destructive operations (delete, overwrite, auto-fill).
- Keep operations transparent: after any creation the agent must return a short human-friendly summary and list of generated files.

---
# End of Phase-wise Breakdown
