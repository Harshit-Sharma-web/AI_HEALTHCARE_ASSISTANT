"""CLI entry: launch Streamlit UI or Chatbot Assistant API."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from config import settings


def _run_streamlit() -> int:
    app = Path(__file__).resolve().parent / "app.py"
    cmd = [sys.executable, "-m", "streamlit", "run", str(app)]
    return subprocess.call(cmd)


def _run_api() -> None:
    import uvicorn

    uvicorn.run(
        "chatbot_assistant_api:app",
        host=settings.chatbot_api_host,
        port=int(settings.chatbot_api_port),
        reload=False,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Healthcare Assistant launcher")
    parser.add_argument(
        "target",
        nargs="?",
        default="ui",
        choices=["ui", "api"],
        help="Run Streamlit UI (default) or FastAPI Chatbot Assistant API",
    )
    args = parser.parse_args()
    if args.target == "ui":
        raise SystemExit(_run_streamlit())
    _run_api()


if __name__ == "__main__":
    main()
