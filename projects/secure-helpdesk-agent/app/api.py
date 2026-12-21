"""HTTP API.

Controls: API key auth (only SHA-256 hashes stored, constant-time compare),
deny-by-default roles, rate limits per key and per client IP, request size limit,
strict schemas, security headers, no-store caching, generic errors, request IDs,
and no interactive docs outside dev.
"""

import hashlib
import hmac
import logging
import threading
import time
import uuid
from collections import defaultdict
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Path, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from .agent import Agent
from .audit import AuditLog
from .config import Settings, get_settings
from .llm import make_planner
from .tools import HelpdeskStore, ToolDenied, decide_approval

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("api")

SECURITY_HEADERS = {
    "Cache-Control": "private, no-store",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Referrer-Policy": "no-referrer",
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


class RateLimiter:
    """Fixed-window limiter in memory. Fine for one replica; see docs/adr/0001."""

    def __init__(self, per_min: int) -> None:
        self.per_min = per_min
        self.hits: dict[str, list[float]] = defaultdict(list)
        self.lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self.lock:
            window = [t for t in self.hits[key] if now - t < 60]
            if len(window) >= self.per_min:
                self.hits[key] = window
                return False
            window.append(now)
            self.hits[key] = window
            return True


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
    store = HelpdeskStore()
    audit = AuditLog(s.audit_path)
    agent = Agent(s, make_planner(s), store, audit)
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
        resp.headers["X-Request-ID"] = request.state.request_id
        return resp

    def caller(request: Request) -> Caller:
        if not s.api_key_hashes:
            raise HTTPException(503, "Service not configured.")  # fail closed
        auth = request.headers.get("authorization", "")
        scheme, _, token = auth.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise HTTPException(401, "Missing or invalid credentials.")
        digest = hashlib.sha256(token.encode()).hexdigest()
        role = None
        for stored, r in s.api_key_hashes.items():
            if hmac.compare_digest(stored, digest):
                role = r
        if role is None:
            audit.write("auth_failed", "anonymous", request.state.request_id, {})
            raise HTTPException(401, "Missing or invalid credentials.")
        if not key_limiter.allow(digest):
            raise HTTPException(429, "Too many requests.")
        return Caller(role=role, actor=f"key:{digest[:12]}")

    def need(*roles: str) -> Any:
        def check(c: Annotated[Caller, Depends(caller)]) -> Caller:
            if c.role not in roles:
                raise HTTPException(403, "Not allowed.")
            return c

        return check

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/v1/chat")
    def chat(body: ChatIn, request: Request, c: Annotated[Caller, Depends(need("agent", "approver"))]) -> dict[str, Any]:
        return agent.run(body.message, c.role, c.actor, request.state.request_id)

    @app.get("/v1/approvals")
    def approvals(c: Annotated[Caller, Depends(need("approver"))]) -> list[dict[str, Any]]:
        with store.lock:
            return [a for a in store.approvals.values() if a["status"] == "pending"]

    @app.post("/v1/approvals/{approval_id}")
    def decide(
        approval_id: Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{8,32}$")],
        body: DecisionIn,
        request: Request,
        c: Annotated[Caller, Depends(need("approver"))],
    ) -> dict[str, Any]:
        try:
            result = decide_approval(store, approval_id, c.actor, body.approve)
        except ToolDenied as e:
            audit.write("approval_denied", c.actor, request.state.request_id, {"id": approval_id, "reason": str(e)})
            raise HTTPException(409, str(e)) from None
        audit.write("approval_decided", c.actor, request.state.request_id, {"id": approval_id, "status": result["status"]})
        return result

    @app.get("/v1/audit/verify")
    def verify(c: Annotated[Caller, Depends(need("approver"))]) -> dict[str, Any]:
        ok, n = audit.verify()
        return {"intact": ok, "entries_checked" if ok else "first_bad_entry": n}

    return app


app = create_app()
