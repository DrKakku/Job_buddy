# Project Guidelines — Strict Standards for Agents & Developers

This document defines strict coding, style, testing, commit, and operational guidelines that all agents and developers must follow to ensure a consistent, maintainable codebase.

---
# 1. General Principles

1. **Clarity over cleverness.** Prefer clear, maintainable solutions. No one-liners that harm readability.
2. **Single Responsibility.** Every module/class/function should have a single responsibility.
3. **Fail-safe defaults.** Avoid destructive defaults; require explicit flags for overwrite or auto-fill actions.
4. **Idempotency.** Tools should be idempotent where possible; if not, create versioned outputs.

---
# 2. Coding Style & Formatting

- **Language:** Python 3.10+
- **Style Guide:** PEP8 + Black formatting. Use `black --line-length 88` and `ruff` for linting.
- **Type hints:** Strict use of typing for public functions and dataclasses. No `Any` in signatures unless justified.
- **Docstrings:** All public modules, classes, and functions must have Google-style docstrings.
- **Logging:** Use structured logging (`structlog` or `logging` with JSON formatter). Do not log secrets or raw keys.
- **Dependencies:** Minimal and explicit. Add dependencies to `requirements.txt` and explain why in PR description.

**Example function style**

```py
from pathlib import Path
from typing import Dict

def create_job_folder(metadata: Dict, root: Path) -> Path:
    \"\"\"Create a job folder and write metadata.yaml and job_posting.md.

    Args:
        metadata: Job metadata dict.
        root: Root jobs Path.

    Returns:
        Path to created job folder.
    \"\"\"
    ...
```

---
# 3. File & Naming Conventions

- **Project root**: `job-agent/`
- **Job folder naming:** `YYYY-MM-DD_{slugified_company}_{slugified_title}`
  - Use lowercase, hyphens for spaces, remove special chars.
- **Metadata file names:** `metadata.yaml`
- **Questions:** `questions.md` (human-readable) + `questions.yaml` (machine-friendly) if needed.
- **Resumes:** `resume.md`, `resume.pdf` (PDF produced by export pipeline).
- **Index file:** `data/jobs_index.yaml` and optionally `data/jobs_tracker.xlsx`.
- **Logs:** `logs/app.log` (structured logging), `logs/audit.log` (JSONL append-only).

---
# 4. Agent Behavior & Prompting Standards

- **Tool usage:** Agents MUST call the tool functions defined in `storage/file_store.py` and MUST NOT write directly to arbitrary file paths.
- **Confirmations:** For destructive operations (overwrite, delete, auto-fill), agent must ask for user confirmation and record the confirmation in `audit.log`.
- **Prompt templates:** Store all prompt templates under `/src/agents/prompts/` with clear versioned filenames (e.g., `orchestrator_v1.md`).
- **Tool call format:** When an agent decides to call a tool, it must output a JSON structure in a separate code block describing the tool name and parameters, for example:

```json
{
  "tool": "generate_resume_from_template",
  "args": {"master_resume": "master/master_resume.md", "replacements": {"company":"Acme"}, "dest":"jobs/2025-10-26_acme_senior-ml/"}
}
```

- **Post-tool behavior:** After a tool call, agent must produce a human-readable confirmation summarizing what was changed and list all generated files and their paths.

---
# 5. Testing & CI Requirements

- **Unit tests:** 100% for core file-store primitives; aim for >=80% for other modules.
- **Integration tests:** For end-to-end flows (create job → generate resume → export pdf → index update). Use temp directories to avoid polluting repo.
- **Test data:** Keep fixtures under `tests/fixtures/` with sample master resume and job posting.
- **CI pipeline:** GitHub Actions config must run lint (ruff/black), `pytest`, and basic static checks on PR. All tests must pass before merge.
- **Test nomenclature:** Tests should be named descriptively: `test_generate_resume_from_template_creates_pdf`.

---
# 6. Commit & PR Practices

- **Branching:** Feature branches: `feature/<short-description>`; bugfix branches: `bugfix/<short-desc>`.
- **Commit messages:** Use Conventional Commits format. Example: `feat(resume): add jinja templating support`.
- **PR template:** Every PR must include:
  - Short description of the change
  - List of files changed
  - Tests added/updated
  - Any migrations or manual steps required
  - Reviewer checklist
- **Code reviews:** Require at least one approval from a peer before merging. The reviewer must check tests and run a quick local smoke test for critical flows (if relevant).

---
# 7. Security & Secrets

- **Secrets:** All API keys and secrets MUST be stored in `.env` and never committed. Add `.env.example` with placeholders.
- **Encryption:** If user opts in, support encrypting `master` and `jobs` folders (document workflow for decrypting before running).
- **Logging:** Never log full text of job postings or resumes to public logs; use hashes if necessary.
- **Dependencies:** Regularly audit dependencies and avoid high-risk packages.

---
# 8. Prompts & Safety

- **No hallucinated file writes:** Agents must not claim they created files unless audit log shows the file. Use the file-store's return values to verify.
- **User clarity:** After agent actions, return a concise summary and a recommended next step.
- **Safety gates:** Auto-fill or web automation must always require explicit user opt-in and confirmation; log consent.

---
# 9. Documentation & Onboarding

- **README:** Keep a short README for dev onboarding with commands to set up env, run streamlit, run tests, run linters, and run pandoc if needed.
- **Design docs:** High-level design docs (this file + architecture) must remain up to date in `/docs/` and referenced in PRs for non-trivial changes.
- **Changelog:** Use `CHANGELOG.md` with Keep a Changelog format. Bump `UNRELEASED` with notable changes on each PR merge.

---
# 10. Monitoring, Metrics & Analytics

- **Instrument key events**: job created, resume exported, mock interview run, ATS scoring run — log these as structured events.
- **Local analytics**: Provide an analytics page that reads local files (no external telemetry) for conversion metrics.
- **Error reporting**: Capture stack traces in `logs/app.log` and summarize in a `logs/errors.log` for quick triage.

---
# 11. Miscellaneous — Helpful Practices

- **Idempotency tokens**: For remote or long-running calls, use idempotency tokens where applicable.
- **Timezones**: Always store timestamps in ISO8601 with tz offset. Local timezone is Asia/Kolkata for primary dev notes.
- **Backups**: Provide a `./scripts/backup.sh` to zip important folders for manual backups.
- **CLI utilities**: Provide small CLI tools under `src/cli/` for common maintenance tasks (reindex, rebuild-faiss, export-all-pdfs).

---
# Enforcement & Exceptions

- Exceptions to guidelines must be documented in PR description with explicit rationale and acceptance by reviewer.
- Non-compliant PRs should be blocked by CI (lint/tests) where possible; manual checks must ensure behavioral rules (audit logging, no secrets in commits).

---
# End of Project Guidelines
