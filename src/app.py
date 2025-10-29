from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from pathlib import Path
from src.storage import file_store

app = FastAPI(title="Job Buddy API")


class JobCreate(BaseModel):
    company: str
    title: str
    posting: Optional[str] = None


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/jobs")
async def create_job(payload: JobCreate):
    try:
        jobs_root = Path("jobs")
        meta = {"company": payload.company, "title": payload.title}
        job_dir = file_store.create_job_folder(meta, payload.posting, jobs_root)
        return {"job": job_dir.name, "path": str(job_dir)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/jobs")
async def list_jobs():
    jobs = file_store.list_jobs(Path("jobs"))
    return {"count": len(jobs), "jobs": [p.name for p in jobs]}

