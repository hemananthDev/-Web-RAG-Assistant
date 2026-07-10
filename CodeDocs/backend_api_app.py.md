# backend/api/app.py — Line-by-Line Documentation

## Purpose
FastAPI application factory. Creates, configures, and exports the main `app` instance with CORS middleware, lifespan events, and API routes.

---

## Line-by-Line Explanation

```python
"""FastAPI application factory and configuration."""
```
- **Line 1**: Module docstring.

```python
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
```
- **Line 3**: `AsyncGenerator` — Type hint for async generator functions (used by the lifespan handler).
- **Line 4**: `asynccontextmanager` — Decorator that converts an async generator function into a context manager (for setup/teardown logic).

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
```
- **Line 6**: `FastAPI` — The main framework class for building the web application.
- **Line 7**: `CORSMiddleware` — Middleware that handles Cross-Origin Resource Sharing headers, allowing the frontend (on a different port) to make API requests.

```python
from backend.api.routes import router
from backend.utils.logging import setup_logging
```
- **Line 9**: Imports the `router` — an `APIRouter` containing all endpoint definitions.
- **Line 10**: Imports `setup_logging` — function that configures structured logging with file rotation.

---

### Lifespan Handler

```python
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: setup and teardown."""
    setup_logging()
    yield
```
- **Line 13**: `@asynccontextmanager` — Makes this function usable as FastAPI's lifespan context manager.
- **Line 14**: The function receives the FastAPI `app` instance and yields nothing (`None, None`).
- **Line 16**: **Startup logic** — Calls `setup_logging()` to configure all loggers, file handlers, and rotation when the app starts.
- **Line 17**: `yield` — Separates startup from shutdown. Code before `yield` runs on startup; code after `yield` (if any) runs on shutdown. Here there's no shutdown cleanup needed.

---

### Application Factory

```python
def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    application = FastAPI(
        title="Web RAG Assistant",
        description="Intelligent Web Knowledge Assistant with Agentic RAG",
        version="1.0.0",
        lifespan=lifespan,
    )
```
- **Line 20**: Factory function that builds and returns a fully configured FastAPI instance.
- **Lines 22-27**: Creates the FastAPI application with:
  - `title` — Shown in auto-generated docs (Swagger UI).
  - `description` — Detailed description in docs.
  - `version` — API version string.
  - `lifespan` — The lifespan context manager defined above, controlling startup/shutdown behavior.

```python
    application.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
```
- **Lines 29-35**: Adds CORS middleware to allow cross-origin requests:
  - `allow_origins` — Only allows requests from the React dev server (port 3000 for npm start, port 5173 for Vite dev).
  - `allow_credentials=True` — Allows cookies/auth headers in cross-origin requests.
  - `allow_methods=["*"]` — Allows all HTTP methods (GET, POST, DELETE, etc.).
  - `allow_headers=["*"]` — Allows all request headers.

```python
    application.include_router(router, prefix="/api")
```
- **Line 37**: Mounts all API routes under the `/api` prefix. For example, a route defined as `/health` in the router becomes `/api/health`.

```python
    return application
```
- **Line 39**: Returns the fully configured application.

---

### Module-level Instance

```python
app = create_app()
```
- **Line 42**: Creates the global `app` instance. This is what uvicorn imports and serves (`backend.api.app:app`).

---

## Key Concepts

- **Application Factory Pattern**: The `create_app()` function allows creating multiple app instances (useful for testing) rather than relying on a module-level singleton.
- **Lifespan Events**: Replace the deprecated `@app.on_event("startup")` pattern. They ensure resources are properly initialized before handling requests.
- **CORS**: Without this middleware, browsers would block the React frontend from calling the backend API because they run on different ports.
