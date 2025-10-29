from pathlib import Path
from typing import Dict, Any

from src.storage import file_store
from src.utils.audit import log_agent_action
from src.llm.provider import get_provider


def orchestrator_create_job(metadata: Dict[str, Any], posting_text: str = None, master_resume_path: Path = Path("master/master_resume.md"), jobs_root: Path = Path("jobs")) -> Dict[str, Any]:
    """High-level orchestrator: create job folder, generate resume, export pdf and log actions.

    This is a small, deterministic coordinator intended for local/dev use. It uses the
    deterministic tool functions in storage/file_store.py and writes audit entries via
    utils.audit.log_agent_action.
    """
    result = {"steps": []}
    agent_name = "orchestrator"

    # 1) Create job folder
    job_dir = file_store.create_job_folder(metadata, posting_text, jobs_root)
    entry = log_agent_action(agent_name, "create_job_folder", {"job_id": job_dir.name, "metadata": metadata})
    result["steps"].append({"action": "create_job_folder", "job_dir": str(job_dir), "audit": entry})

    # 2) Generate resume from master template
    try:
        replacements = {"company": metadata.get("company", ""), "title": metadata.get("title", ""), "name": metadata.get("name", "")}
        out_resume = file_store.generate_resume_from_template(master_resume_path, replacements, job_dir)
        entry = log_agent_action(agent_name, "generate_resume", {"job_id": job_dir.name, "resume": str(out_resume)})
        result["steps"].append({"action": "generate_resume", "path": str(out_resume), "audit": entry})
    except Exception as e:
        entry = log_agent_action(agent_name, "generate_resume_failed", {"job_id": job_dir.name, "error": str(e)})
        result["steps"].append({"action": "generate_resume_failed", "error": str(e), "audit": entry})

    # 3) Export PDF (if pandoc available)
    try:
        resume_md = job_dir / "resume.md"
        if resume_md.exists():
            try:
                pdf_path = file_store.export_resume_to_pdf(resume_md)
                entry = log_agent_action(agent_name, "export_resume_pdf", {"job_id": job_dir.name, "pdf": str(pdf_path)})
                result["steps"].append({"action": "export_resume_pdf", "path": str(pdf_path), "audit": entry})
            except Exception as e:
                entry = log_agent_action(agent_name, "export_resume_pdf_failed", {"job_id": job_dir.name, "error": str(e)})
                result["steps"].append({"action": "export_resume_pdf_failed", "error": str(e), "audit": entry})
    except Exception:
        pass

    # 4) Final summary
    summary = {"job_dir": str(job_dir), "files": [p.name for p in job_dir.iterdir()]}
    entry = log_agent_action(agent_name, "orchestrator_complete", {"job_id": job_dir.name, "summary": summary})
    result["summary"] = summary
    result["audit"] = entry
    return result

