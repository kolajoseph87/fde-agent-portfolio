"""HTTP API.

Controls: API keys (only SHA-256 hashes stored, constant-time compare), deny-by-default
roles, rate limits per key and per client IP, request size limit, strict schemas,
security headers, no-store caching, generic errors, request IDs, a daily token budget,
and no interactive docs outside dev. The small web page in ui/ gets its own strict
Content-Security-Policy: scripts and styles from this server only, nothing inline.
"""

import logging
import uuid
from dataclasses import asdict
from pathlib import Path as FsPath
from typing import Annotated, Any

from agent_guardrails import PolicyError, RateLimiter
from fastapi import Depends, FastAPI, HTTPException, Path, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from .agent import build_agent
from .auth import actor_id, find_role
from .config import Settings, get_settings

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("api")

UI_DIR = FsPath(__file__).resolve().parent.parent / "ui"

SECURITY_HEADERS = {
    "Cache-Control": "private, no-store",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}

# The web page may load its own script, style and talk to this API. Nothing else, nothing inline.
UI_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self'; "
    "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


class ChatIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: str = Field(min_length=1, max_length=4000)


class DecisionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approve: bool


class Caller(BaseModel):
    role: str
    actor: str


def create_app(settings: Settings | None = None) -> FastAPI:
    s = settings or get_settings()
    agent = build_agent(s)
    audit, policy = agent.audit, agent.policy
    key_limiter = RateLimiter(s.rate_limit_per_min)
    ip_limiter = RateLimiter(s.rate_limit_per_min * 2)

    app = FastAPI(
        title="Secure IT Service Desk Agent",
        docs_url="/docs" if s.is_dev else None,
        redoc_url=None,
        openapi_url="/openapi.json" if s.is_dev else None,
    )

    @app.middleware("http")
    async def edge(request: Request, call_next: Any) -> Any:
        request.state.request_id = uuid.uuid4().hex
        client = request.client.host if request.client else "unknown"
        if not ip_limiter.allow(client):
            resp: Any = JSONResponse({"error": "Too many requests."}, status_code=429)
        else:
            length = request.headers.get("content-length")
            if length and (not length.isdigit() or int(length) > s.max_body_bytes):
                resp = JSONResponse({"error": "Request too large."}, status_code=413)
            else:
                body = await request.body()
                if len(body) > s.max_body_bytes:
                    resp = JSONResponse({"error": "Request too large."}, status_code=413)
                else:
                    try:
                        resp = await call_next(request)
                    except Exception:  # never leak stack traces
                        log.exception("unhandled error request_id=%s", request.state.request_id)
                        resp = JSONResponse({"error": "Internal error."}, status_code=500)
        for k, v in SECURITY_HEADERS.items():
            resp.headers[k] = v
        if request.url.path == "/" or request.url.path.startswith("/ui/"):
            resp.headers["Content-Security-Policy"] = UI_CSP
        resp.headers["X-Request-ID"] = request.state.request_id
        return resp

    def caller(request: Request) -> Caller:
        if not s.api_key_hashes:
            raise HTTPException(503, "Service not configured.")  # fail closed
        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        role = find_role(token, s.api_key_hashes) if scheme.lower() == "bearer" else None
        if role is None:
            audit.write("auth_failed", "anonymous", request.state.request_id)
            raise HTTPException(401, "Missing or invalid credentials.")
        actor = actor_id(token)
        if not key_limiter.allow(actor):
            raise HTTPException(429, "Too many requests.")
        return Caller(role=role, actor=actor)

    def need(*roles: str) -> Any:
        def check(c: Annotated[Caller, Depends(caller)]) -> Caller:
            if c.role not in roles:
                raise HTTPException(403, "Not allowed.")
            return c

        return check

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/", include_in_schema=False)
    def home() -> FileResponse:
        return FileResponse(UI_DIR / "index.html", media_type="text/html")

    app.mount("/ui", StaticFiles(directory=UI_DIR), name="ui")

    @app.post("/v1/chat")
    def chat(body: ChatIn, request: Request, c: Annotated[Caller, Depends(need("agent", "approver"))]) -> dict[str, Any]:
        result = agent.run(body.message, c.role, c.actor, request.state.request_id)
        if result.get("reason") == "token_budget":
            raise HTTPException(429, result["answer"])
        return result

    @app.get("/v1/approvals")
    def approvals(c: Annotated[Caller, Depends(need("approver"))]) -> list[dict[str, Any]]:
        return [asdict(a) for a in policy.pending()]

    @app.post("/v1/approvals/{approval_id}")
    def decide(
        approval_id: Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{8,40}$")],
        body: DecisionIn,
        request: Request,
        c: Annotated[Caller, Depends(need("approver"))],
    ) -> dict[str, Any]:
        try:
            result = policy.decide(approval_id, c.actor, c.role, body.approve, request.state.request_id)
        except PolicyError as e:
            audit.write("approval_denied", c.actor, request.state.request_id, approval_id=approval_id, reason=str(e))
            raise HTTPException(409, str(e)) from None
        return result.to_dict()

    @app.get("/v1/audit/verify")
    def verify(c: Annotated[Caller, Depends(need("approver"))]) -> dict[str, Any]:
        ok, n = audit.verify()
        return {"intact": ok, "entries_checked" if ok else "first_bad_entry": n}

    return app


app = create_app()
