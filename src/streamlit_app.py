import os
from pathlib import Path
import streamlit as st
from src.storage import file_store

st.set_page_config(page_title="Job Buddy — Dashboard")

st.title("Job Buddy — Dashboard")

jobs_root = Path(os.getenv("JOBS_ROOT", "jobs"))
master_resume_path = Path(os.getenv("MASTER_RESUME", "master/master_resume.md"))

st.sidebar.header("Create Job")
with st.sidebar.form("create_job"):
    company = st.text_input("Company")
    title = st.text_input("Job title")
    posting = st.text_area("Paste job posting (optional)")
    submitted = st.form_submit_button("Create job folder")
    if submitted:
        if not company or not title:
            st.sidebar.error("Company and title are required")
        else:
            meta = {"company": company, "title": title}
            job_dir = file_store.create_job_folder(meta, posting, jobs_root)
            st.sidebar.success(f"Created job: {job_dir.name}")

st.header("Jobs")
jobs = file_store.list_jobs(jobs_root)
if not jobs:
    st.info("No jobs yet. Use the sidebar to create a job folder.")
else:
    for j in sorted(jobs):
        st.subheader(j.name)
        meta = file_store.read_metadata(j)
        st.write(meta)
        cols = st.columns([3,1])
        with cols[0]:
            if (j / "job_posting.md").exists():
                st.markdown("**Job posting**")
                st.text((j / "job_posting.md").read_text(encoding='utf-8'))
            if (j / "resume.md").exists():
                st.markdown("**Resume (preview)**")
                st.text((j / "resume.md").read_text(encoding='utf-8'))
        with cols[1]:
            if (j / "resume.pdf").exists():
                st.download_button("Download PDF", (j / "resume.pdf").read_bytes(), file_name=f"{j.name}_resume.pdf")
            elif (j / "resume.md").exists():
                st.download_button("Download resume.md", (j / "resume.md").read_text(encoding='utf-8'), file_name=f"{j.name}_resume.md")

        # Resume generation controls
        with st.expander("Resume actions"):
            gen_col1, gen_col2 = st.columns(2)
            with gen_col1:
                if st.button(f"Generate resume from master for: {j.name}"):
                    try:
                        replacements = {"company": meta.get("company", ""), "title": meta.get("title", "")}
                        out = file_store.generate_resume_from_template(master_resume_path, replacements, j)
                        st.success(f"Generated {out.name}")
                    except Exception as e:
                        st.error(f"Failed to generate resume: {e}")
            with gen_col2:
                if st.button(f"Export resume PDF for: {j.name}"):
                    try:
                        backend = os.getenv("EXPORT_PDF_BACKEND", "pandoc")
                        resume_md = j / "resume.md"
                        if not resume_md.exists():
                            st.error("resume.md not found — generate it first")
                        else:
                            pdf_path = file_store.export_resume_to_pdf(resume_md, backend=backend)
                            st.success(f"Exported PDF: {pdf_path.name}")
                            st.download_button("Download PDF", pdf_path.read_bytes(), file_name=pdf_path.name)
                    except Exception as e:
                        st.error(f"PDF export failed: {e}")

st.sidebar.markdown("---")
st.sidebar.caption("Phase 0 skeleton — Streamlit UI")

