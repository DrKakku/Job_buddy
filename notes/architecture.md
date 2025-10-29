# Architecture Document — Job Tracker + Support Agents

## Purpose
This document describes the high-level architecture, data models (file-first), agent tool contracts, and diagrams required during development. The design is **local-first, file-first**, pluggable for LLM providers, and streamlit-based MVP ready to extend to cloud later.

---
# System Overview

The system is composed of three logical layers:
1. **UI (Streamlit)** — user-facing interface to view jobs, open job folders, run chat, and manage exports.
2. **Application / Agents** — orchestrator and specialized agents (Resume Agent, Tracker Agent, Interview Agent, Sync Agent). Agents call deterministic file-store tools and LLM providers as needed.
3. **Storage (file-first)** — file system layout (Markdown, YAML, Excel, PDFs); optional FAISS embeddings and vector indexes for similarity search.

```mermaid
flowchart LR
  UI[Streamlit UI] -->|calls| AppAPI[App / Agent Layer]
  AppAPI -->|reads/writes| FileStore[File Storage (MD / YAML / XLSX / PDF)]
  AppAPI -->|LLM calls| LLM[LLM Provider (Ollama / OpenAI / Gemini)]
  AppAPI -->|optional| FAISS[Vector DB (FAISS)]
  FileStore -->|export| Exports[Exports (PDF/CSV/ICS)]
  AppAPI -->|logs| Logs[Logs & Audit]
```

---
# Key Design Principles

- **File-first**: No SQL DB by default. All persistent state is represented as files under `/master`, `/jobs`, and `/data`.
- **Pedantic objects**: In-memory typed dataclasses/Pydantic models (Job, Resume, Question) that read/write files via `storage/file_store.py` helpers.
- **Pluggable LLM providers**: Environment-controlled switching (`LLM_PROVIDER=ollama|openai|gemini|mock`).
- **Tool-driven agents**: Agents call deterministic tools (Python functions) that modify files; after tool use, agents must append to `logs/audit.log`.
- **Idempotent file operations**: Tools should be safe to re-run (use existence checks and versioned file names).

---
# File Layout (canonical)

```
/project-root/
  /master/
    master_resume.md
    master_questions.md
    templates.yml
    metadata.yaml
  /jobs/
    YYYY-MM-DD_company_title/
      metadata.yaml
      job_posting.md
      resume.md
      resume.pdf
      questions.md
      notes.md
      mock_answers.md
  /data/
    jobs_tracker.xlsx   # optional excel index
    jobs_index.yaml
  /vectors/
    faiss.index
    embeddings.npy
  /logs/
    app.log
    audit.log
  /src/
    storage/
      file_store.py
      pedantic_models.py
    agents/
      orchestrator.py
      resume_agent.py
      tracker_agent.py
      interview_agent.py
    llm/
      provider.py
    utils/
      ats.py
      email_parser.py
      calendar.py
  requirements.txt
```

---
# Data Model Specifications (file-first)

All *metadata* files are YAML. All question banks and resumes are Markdown with optional frontmatter. Use `python-frontmatter` to parse.

## Job metadata (`jobs/.../metadata.yaml`)

```yaml
id: "2025-10-26_acme_senior-ml"
company: "Acme"
title: "Senior ML Engineer"
applied_date: "2025-10-26"
status: "applied" # applied, interviewing, offer, rejected, archived
source: "linkedin"
location: "Bengaluru, IN"
job_url: "https://..."
resume_used: "resume.md"
skills: ["mlops","python","pytorch"]
contacts:
  - name: "Jane Doe"
    email: "jane@acme.com"
notes_file: "notes.md"
created_at: "2025-10-26T12:00:00+05:30"
updated_at: "2025-10-26T12:05:00+05:30"
ats_score: 73
embeddings_id: null
```

## Global jobs index (`data/jobs_index.yaml`)

```yaml
jobs:
  - id: "2025-10-26_acme_senior-ml"
    company: "Acme"
    title: "Senior ML Engineer"
    applied_date: "2025-10-26"
    status: "applied"
    folder: "jobs/2025-10-26_acme_senior-ml/"
    resume_pdf: "jobs/2025-10-26_acme_senior-ml/resume.pdf"
```

## Question entry (in `questions.md` list or YAML frontmatter)

Each question item in `questions.md` should use fenced YAML frontmatter per-question or a compact YAML file to be machine-readable. Example compact YAML:

```yaml
- id: q-0001
  question: "Explain the differences between batch and streaming ML pipelines."
  answer: "Key differences: latency, state management, fault tolerance..."
  tags: ["mlops","data-engineering"]
  difficulty: 3
  company: "acme"
  asked_date: null
  created_at: "2025-10-26T12:05:00+05:30"
```

## Resume file (`resume.md`)

Markdown with Jinja-like placeholders that agents replace (use `{{placeholder}}`). Include frontmatter for metadata:

```md
---
name: "Yash Tripathi"
email: "yash@example.com"
phone: "+91-XXXXXXXXXX"
created_at: "2025-10-26T12:05:00+05:30"
---

# {{name}}

## Summary
{{summary}}

## Experience
- **Company** — Role (Dates)
  - Bullet 1
  - Bullet 2 tailored to {{company}}
```

---
# Agent Tool Contracts (function signatures)

Agents DO NOT edit files directly; they must call tools exposed from `storage/file_store.py`:

- `create_job_folder(metadata: dict, job_posting_text: str) -> Path`  
  Creates folder and writes metadata.yaml + job_posting.md. Returns folder path.

- `generate_resume_from_template(master_resume_path: Path, replacements: dict, dest_folder: Path) -> Path`  
  Creates `resume.md` and returns path.

- `export_resume_pdf(resume_md_path: Path) -> Path`  
  Produces PDF using Pandoc or markdown->HTML->PDF pipeline; returns pdf path.

- `create_question_bank(job_folder: Path, base_questions: list, generated_questions: list) -> Path`  
  Writes `questions.md` and returns path.

- `update_jobs_index(job_metadata: dict) -> None`  
  Reads/writes `data/jobs_index.yaml` and optionally `jobs_tracker.xlsx`.

- `log_agent_action(agent_name: str, action: str, details: dict) -> None`  
  Appends audit entries in `logs/audit.log` (structured JSON per line).

Agents must use these tools and must not perform arbitrary filesystem writes outside the designated folders without explicit permission from orchestrator.

---
# Sequence: Automated "Create Job" Flow

```mermaid
sequenceDiagram
  participant U as User
  participant O as Orchestrator Agent
  participant R as Resume Agent
  participant T as Tracker Agent
  participant S as File Store
  participant L as LLM Provider

  U->>O: "Create job for Senior ML at Acme" + job posting
  O->>O: validate metadata (ask clarifying Q if missing)
  O->>S: create_job_folder(metadata, job_posting)
  O->>L: generate role-specific bullets & Qs
  O->>R: generate_resume_from_template(master_resume, replacements)
  R->>S: write resume.md
  R->>S: export_resume_pdf(resume.md)
  O->>T: update_jobs_index(metadata)
  O->>S: create_question_bank(job_folder, base_questions, generated_questions)
  O-->>U: return links (resume.pdf, questions.md) + summary
```

---
# Optional: Vector Index Mapping (if enabled)

- Each `resume.md` and `job_posting.md` can be embedded and stored in `/vectors/`.
- Store mapping in `data/embeddings_map.yaml`:

```yaml
- id: "2025-10-26_acme_senior-ml:resume"
  filepath: "jobs/2025-10-26_acme_senior-ml/resume.md"
  vector_id: 12345
  created_at: "2025-10-26T12:30:00+05:30"
```

FAISS files: `vectors/faiss.index`, `vectors/metadata.pkl`.

---
# Operational concerns & developer notes

- **Idempotency**: Tools should check for file existence. When re-generating `resume.md`, create `resume.v2.md` or write with timestamp suffix unless `overwrite=True` is explicitly passed.
- **Versioning**: Keep a `versions.yaml` in each job folder if the agent updates core artifacts; store diffs or simple snapshots (small text diffs).
- **Testing**: File-store functions must have unit tests using `tmp_path` fixtures; agents should have integration tests that use a temporary project root.
- **Security**: Store API keys in `.env`; do not write secrets to logs. Audit logs should hash sensitive content if included.
- **Performance**: For large-scale vector ops, do batching and lazy loading; keep FAISS optional and rebuildable.
- **Backups**: Provide an export function to zip `/jobs` and `/master` for manual backup.

---
# Appendix: Useful snippets

### Example audit log line (JSONL)
```json
{"ts":"2025-10-26T12:10:00+05:30","agent":"orchestrator","action":"create_job_folder","job_id":"2025-10-26_acme_senior-ml","files":["metadata.yaml","job_posting.md"]}
```

### Example Jinja replacements (Python)
```py
replacements = {
  "company": "Acme",
  "title": "Senior ML Engineer",
  "skills_bullets": ["Built CI/CD pipelines for ML", "Deployed models to K8s"]
}
```

---
# End of Architecture Document
