"""Single entry point for the Web RAG Assistant application."""

import argparse
import signal
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.resolve()

# On Windows, npm/npx are .cmd files and require shell=True or explicit .cmd suffix
NPM_CMD = "npm.cmd" if sys.platform == "win32" else "npm"

# Prefer the venv Python so all dependencies are available
_venv_python = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
PYTHON = str(_venv_python) if _venv_python.exists() else sys.executable


def start_backend(host: str, port: int) -> subprocess.Popen[bytes]:
    """Start the FastAPI backend server via uvicorn."""
    cmd = [
        PYTHON, "-m", "uvicorn",
        "backend.api.app:app",
        "--host", host,
        "--port", str(port),
        "--reload",
    ]
    return subprocess.Popen(cmd, cwd=str(PROJECT_ROOT))


def start_frontend() -> subprocess.Popen[bytes]:
    """Start the React frontend development server."""
    frontend_dir = PROJECT_ROOT / "frontend"
    if not (frontend_dir / "node_modules").exists():
        print("[Frontend] Installing dependencies...")
        subprocess.run([NPM_CMD, "install"], cwd=str(frontend_dir), check=True)
    print("[Frontend] Starting development server...")
    return subprocess.Popen([NPM_CMD, "run", "dev"], cwd=str(frontend_dir))


def main() -> None:
    """Parse arguments and launch application services."""
    parser = argparse.ArgumentParser(description="Web RAG Assistant")
    parser.add_argument("--backend-only", action="store_true", help="Start only the backend")
    parser.add_argument("--frontend-only", action="store_true", help="Start only the frontend")
    parser.add_argument("--host", default="0.0.0.0", help="Backend host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Backend port (default: 8000)")
    args = parser.parse_args()

    # Ensure required directories exist
    (PROJECT_ROOT / "VectorDB").mkdir(exist_ok=True)
    (PROJECT_ROOT / "logs").mkdir(exist_ok=True)

    processes: list[subprocess.Popen[bytes]] = []

    def shutdown(signum: int, frame: object) -> None:
        """Gracefully shut down all child processes."""
        print("\n[Shutdown] Stopping services...")
        for proc in processes:
            proc.terminate()
        for proc in processes:
            proc.wait()
        sys.exit(0)

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    try:
        if args.frontend_only:
            print("[Run] Starting frontend only...")
            processes.append(start_frontend())
        elif args.backend_only:
            print(f"[Run] Starting backend on {args.host}:{args.port}...")
            processes.append(start_backend(args.host, args.port))
        else:
            print(f"[Run] Starting backend on {args.host}:{args.port}...")
            processes.append(start_backend(args.host, args.port))
            frontend_dir = PROJECT_ROOT / "frontend"
            if (frontend_dir / "package.json").exists():
                print("[Run] Starting frontend...")
                processes.append(start_frontend())
            else:
                print("[Run] Frontend not built. Run with --backend-only or build frontend first.")

        # Wait for all processes
        for proc in processes:
            proc.wait()

    except KeyboardInterrupt:
        shutdown(signal.SIGINT, None)


if __name__ == "__main__":
    main()
