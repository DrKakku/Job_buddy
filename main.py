"""Entrypoint helper for running the app during development.

Usage:
  python main.py --mode streamlit   # runs the Streamlit app via subprocess
  python main.py --mode api         # runs src.app via uvicorn if present

If dependencies are missing this helper will print the recommended commands to run.
"""
import argparse
import importlib
import shutil
import subprocess

ROOT_STREAMLIT = "src/streamlit_app.py"
ROOT_API_MODULE = "src.app"


def run_streamlit():
    if not shutil.which("streamlit"):
        print("Streamlit not found. Install with: pip install streamlit")
        print(f"Or run the app manually: streamlit run {ROOT_STREAMLIT}")
        return
    cmd = ["streamlit", "run", ROOT_STREAMLIT]
    print("Running:", " ".join(cmd))
    subprocess.run(cmd)


def run_api():
    try:
        uvicorn = importlib.import_module("uvicorn")
    except Exception:
        print("uvicorn not installed. Install with: pip install uvicorn[standard]")
        return

    try:
        importlib.import_module(ROOT_API_MODULE)
    except ModuleNotFoundError:
        print(f"API module '{ROOT_API_MODULE}' not found. Create src/app.py with a FastAPI app named 'app'.")
        return

    # run uvicorn programmatically
    uvicorn.run("src.app:app", host="127.0.0.1", port=8000, reload=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["streamlit", "api"], default="streamlit")
    args = p.parse_args()

    if args.mode == "streamlit":
        run_streamlit()
    else:
        run_api()
