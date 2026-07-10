# run.py — Line-by-Line Documentation

## Purpose
Single entry point for starting the entire Web RAG Assistant application. Handles launching both the FastAPI backend and React frontend as child processes, with graceful shutdown on Ctrl+C.

---

## Line-by-Line Explanation

```python
"""Single entry point for the Web RAG Assistant application."""
```
- **Line 1**: Module docstring.

```python
import argparse
import signal
import subprocess
import sys
from pathlib import Path
```
- **Line 3**: `argparse` — Python's built-in command-line argument parser.
- **Line 4**: `signal` — Allows registering handlers for OS signals (SIGINT, SIGTERM).
- **Line 5**: `subprocess` — Spawns and manages child processes (uvicorn, npm).
- **Line 6**: `sys` — Access to the Python interpreter path and platform info.
- **Line 7**: `Path` — OS-independent path handling.

```python
PROJECT_ROOT = Path(__file__).parent.resolve()
```
- **Line 9**: Computes the absolute path to the project root directory (where `run.py` lives).

```python
NPM_CMD = "npm.cmd" if sys.platform == "win32" else "npm"
```
- **Line 12**: On Windows, `npm` is a `.cmd` batch file. `subprocess` cannot locate it without the extension when `shell=False` (the default). This constant resolves to `npm.cmd` on Windows and `npm` on Linux/macOS, ensuring cross-platform compatibility.

```python
_venv_python = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
PYTHON = str(_venv_python) if _venv_python.exists() else sys.executable
```
- **Lines 15-16**: Resolves the correct Python interpreter to use for the backend:
  - First checks for `.venv/Scripts/python.exe` (the uv-managed virtual environment on Windows).
  - Falls back to `sys.executable` (the Python that launched `run.py`) if the venv isn't found.
  - This guarantees all installed packages (e.g. `sse_starlette`, `langchain`) are available to the backend process regardless of which Python the user invoked `run.py` with.

---

### `start_backend` function

```python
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
```
- **Line 19**: Function signature — takes host string and port integer, returns a Popen process handle.
- **Line 20**: Docstring.
- **Lines 21-28**: Builds the command to run uvicorn:
  - `PYTHON` — The resolved venv Python path (see above), ensuring the correct environment is used.
  - `"-m", "uvicorn"` — Runs uvicorn as a module.
  - `"backend.api.app:app"` — Import path to the FastAPI app object.
  - `"--host", host` — Network interface to bind to.
  - `"--port", str(port)` — Port to listen on.
  - `"--reload"` — Auto-restart on file changes (development mode).
- **Line 29**: Spawns the process with the working directory set to project root.

---

### `start_frontend` function

```python
def start_frontend() -> subprocess.Popen[bytes]:
    """Start the React frontend development server."""
    frontend_dir = PROJECT_ROOT / "frontend"
    if not (frontend_dir / "node_modules").exists():
        print("[Frontend] Installing dependencies...")
        subprocess.run([NPM_CMD, "install"], cwd=str(frontend_dir), check=True)
    print("[Frontend] Starting development server...")
    return subprocess.Popen([NPM_CMD, "run", "dev"], cwd=str(frontend_dir))
```
- **Line 32**: Function returns a Popen process handle.
- **Line 34**: Computes the path to the `frontend/` directory.
- **Lines 35-37**: If `node_modules/` doesn't exist, runs `npm install` first to install JavaScript dependencies. `check=True` raises an exception if npm install fails. Uses `NPM_CMD` for cross-platform compatibility.
- **Line 38**: Prints startup message.
- **Line 39**: Spawns `npm run dev` (which runs the Vite dev server) as a child process. Uses `NPM_CMD` for Windows compatibility. Note: the script name is `dev` (defined in `frontend/package.json`), not `start`.

---

### `main` function

```python
def main() -> None:
    """Parse arguments and launch application services."""
    parser = argparse.ArgumentParser(description="Web RAG Assistant")
    parser.add_argument("--backend-only", action="store_true", help="Start only the backend")
    parser.add_argument("--frontend-only", action="store_true", help="Start only the frontend")
    parser.add_argument("--host", default="0.0.0.0", help="Backend host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Backend port (default: 8000)")
    args = parser.parse_args()
```
- **Line 42**: Main function — orchestrates the full application startup.
- **Lines 44-49**: Defines CLI arguments:
  - `--backend-only`: Boolean flag — only starts the FastAPI server.
  - `--frontend-only`: Boolean flag — only starts the React dev server.
  - `--host`: Which network interface to bind the backend to.
  - `--port`: Which port for the backend.
- **Line 50**: Parses command-line arguments into `args` object.

```python
    # Ensure required directories exist
    (PROJECT_ROOT / "VectorDB").mkdir(exist_ok=True)
    (PROJECT_ROOT / "logs").mkdir(exist_ok=True)
```
- **Lines 52-54**: Creates `VectorDB/` and `logs/` directories if they don't already exist. `exist_ok=True` prevents errors if they already exist.

```python
    processes: list[subprocess.Popen[bytes]] = []
```
- **Line 56**: List to track all spawned child processes for later shutdown.

```python
    def shutdown(signum: int, frame: object) -> None:
        """Gracefully shut down all child processes."""
        print("\n[Shutdown] Stopping services...")
        for proc in processes:
            proc.terminate()
        for proc in processes:
            proc.wait()
        sys.exit(0)
```
- **Lines 58-65**: Inner function — signal handler for graceful shutdown:
  - First loop: Sends SIGTERM to each child process (asks them to stop).
  - Second loop: Waits for each process to actually exit (prevents zombie processes).
  - `sys.exit(0)`: Exits the main process with success code.

```python
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
```
- **Lines 67-68**: Registers the `shutdown` function to handle:
  - `SIGINT` — Sent when user presses Ctrl+C.
  - `SIGTERM` — Sent by `kill` command or system shutdown.

```python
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
```
- **Lines 70-86**: Main startup logic:
  - If `--frontend-only`: Only starts React.
  - If `--backend-only`: Only starts FastAPI.
  - Otherwise (default): Starts both, but only starts frontend if `package.json` exists (indicating the frontend has been set up).

```python
        # Wait for all processes
        for proc in processes:
            proc.wait()
```
- **Lines 88-90**: Blocks the main process until all child processes exit. Without this, the script would exit immediately and kill the children.

```python
    except KeyboardInterrupt:
        shutdown(signal.SIGINT, None)
```
- **Lines 92-93**: Fallback handler — catches Ctrl+C if the signal handler doesn't fire (edge case).

```python
if __name__ == "__main__":
    main()
```
- **Lines 96-97**: Standard Python idiom — only runs `main()` when the file is executed directly (not when imported as a module).

---

## Windows-Specific Notes

- **`npm.cmd`** — On Windows, npm is a batch script. Calling `["npm", ...]` in `subprocess` without `shell=True` raises `FileNotFoundError: [WinError 2]`. The `NPM_CMD` constant handles this automatically.
- **Venv Python** — Running `python run.py` from a terminal where the venv is not activated will use the system Python, which lacks the project's dependencies. The `PYTHON` constant explicitly resolves `.venv/Scripts/python.exe` so the backend always uses the correct environment.
- **`npm run dev`** — The frontend `package.json` defines a `dev` script (Vite), not `start`. Always use `npm run dev` to start the frontend dev server.

---

## Usage Examples

```bash
# Start everything (backend + frontend)
python run.py

# Backend only on custom port
python run.py --backend-only --port 9000

# Frontend only
python run.py --frontend-only

# Custom host
python run.py --host 127.0.0.1
```
