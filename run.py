#!/usr/bin/env python3
"""
run.py — RADAGAST
Entry point for the web server and CLI utilities.

Usage:
    python run.py               # start web server (default: localhost:8000)
    python run.py --port 9000
    python run.py --host 0.0.0.0 --port 8080
    python run.py --rebuild-db  # rebuild vertebrate_ecology.json
"""
import argparse
import logging
import subprocess
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("radagast")


def main():
    parser = argparse.ArgumentParser(
        prog="radagast",
        description="RADAGAST — Vertebrate Detection Probability Tool",
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--reload", action="store_true", default=False,
                        help="Enable hot-reload (development only)")
    parser.add_argument("--rebuild-db", action="store_true",
                        help="Rebuild the vertebrate ecology database and exit")
    args = parser.parse_args()

    if args.rebuild_db:
        script = Path(__file__).parent / "scripts" / "build_vertebrate_db.py"
        logger.info("Rebuilding vertebrate database…")
        subprocess.run([sys.executable, str(script)], check=True)
        return

    db_path = Path(__file__).parent / "data" / "vertebrate_ecology.json"
    if not db_path.exists():
        logger.info("Database not found — building now…")
        script = Path(__file__).parent / "scripts" / "build_vertebrate_db.py"
        subprocess.run([sys.executable, str(script)], check=True)

    try:
        import uvicorn
    except ImportError:
        logger.error("uvicorn not installed. Run: pip install uvicorn[standard]")
        sys.exit(1)

    logger.info("Starting RADAGAST on http://%s:%d", args.host, args.port)
    uvicorn.run(
        "app.api:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level="info",
    )


if __name__ == "__main__":
    main()
