from pathlib import Path
from typing import Dict, List, Optional
import datetime
import re
import yaml
import shutil
import subprocess
from jinja2 import Template


# File name constants
METADATA_FILENAME = "metadata.yaml"
JOB_POSTING_FILENAME = "job_posting.md"
RESUME_FILENAME = "resume.md"
QUESTIONS_FILENAME = "questions.md"
NOTES_FILENAME = "notes.md"


def _sanitize_name(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = re.sub(r"-+", "-", s)
    return s.strip("-")


DEFAULT_JOBS_ROOT = Path("jobs")


def create_job_folder(metadata: Dict, posting_text: Optional[str] = None, jobs_root: Path = DEFAULT_JOBS_ROOT) -> Path:
    """Create a job folder and write metadata.yaml and job_posting.md.

    metadata: dict with keys: company, title, applied_date (ISO) optional, status optional
    posting_text: raw job posting markdown/text
    returns Path to created job folder
    """
    jobs_root.mkdir(parents=True, exist_ok=True)
    now = datetime.date.today().isoformat()
    company = metadata.get("company", "unknown-company")
    title = metadata.get("title", "job")
    name = f"{now}_{_sanitize_name(company)}_{_sanitize_name(title)}"
    job_dir = jobs_root / name
    job_dir.mkdir(exist_ok=True)

    # write metadata.yaml
    meta = dict(metadata)
    if "created_at" not in meta:
        # use timezone-aware UTC timestamp
        meta["created_at"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    meta_path = job_dir / METADATA_FILENAME
    with meta_path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(meta, f)

    # write job_posting.md if provided
    if posting_text:
        posting_path = job_dir / JOB_POSTING_FILENAME
        posting_path.write_text(posting_text, encoding="utf-8")

    # create placeholders for resume and questions
    (job_dir / RESUME_FILENAME).write_text("", encoding="utf-8")
    (job_dir / QUESTIONS_FILENAME).write_text("", encoding="utf-8")
    (job_dir / NOTES_FILENAME).write_text("", encoding="utf-8")

    return job_dir


def read_metadata(job_dir: Path) -> Dict:
    meta_path = Path(job_dir) / METADATA_FILENAME
    if not meta_path.exists():
        return {}
    with meta_path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def write_metadata(job_dir: Path, metadata: Dict) -> None:
    meta_path = Path(job_dir) / METADATA_FILENAME
    with meta_path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(metadata, f)


def list_jobs(jobs_root: Path = DEFAULT_JOBS_ROOT) -> List[Path]:
    jobs_root = Path(jobs_root)
    if not jobs_root.exists():
        return []
    return [p for p in jobs_root.iterdir() if p.is_dir()]


def generate_resume_from_template(master_resume_path: Path, replacements: Dict[str, str], dest_folder: Path) -> Path:
    """Generate a resume.md by rendering a Jinja2 template (master_resume_path) with replacements.

    master_resume_path: Path to master/master_resume.md
    replacements: dict of placeholder replacements (e.g., {'company': 'Acme', 'title': 'ML Eng'})
    dest_folder: job folder where resume.md will be written

    Returns the Path to the generated resume.md
    """
    master_resume_path = Path(master_resume_path)
    dest_folder = Path(dest_folder)
    if not master_resume_path.exists():
        raise FileNotFoundError(f"Master resume not found: {master_resume_path}")
    content = master_resume_path.read_text(encoding="utf-8")
    try:
        template = Template(content)
        rendered = template.render(**replacements)
    except Exception:
        # fallback: simple key replacement using {{key}} tokens
        rendered = content
        for k, v in replacements.items():
            rendered = rendered.replace("{{" + k + "}}", str(v))
            rendered = rendered.replace("{{ " + k + " }}", str(v))

    dest_folder.mkdir(parents=True, exist_ok=True)
    out_path = dest_folder / RESUME_FILENAME
    out_path.write_text(rendered, encoding="utf-8")
    return out_path


def export_resume_to_pdf(resume_md_path: Path, backend: str = "pandoc") -> Path:
    """Export a resume markdown file to PDF using the selected backend.

    Currently supports 'pandoc' (requires system pandoc). Returns path to resume.pdf.
    """
    resume_md_path = Path(resume_md_path)
    if not resume_md_path.exists():
        raise FileNotFoundError(f"Resume not found: {resume_md_path}")
    dest = resume_md_path.with_suffix(".pdf")

    if backend == "pandoc":
        if not shutil.which("pandoc"):
            raise RuntimeError("pandoc not found on PATH. Install pandoc or choose another backend.")
        cmd = ["pandoc", str(resume_md_path), "-o", str(dest)]
        subprocess.run(cmd, check=True)
        return dest
    else:
        raise NotImplementedError(f"PDF backend '{backend}' not implemented")
