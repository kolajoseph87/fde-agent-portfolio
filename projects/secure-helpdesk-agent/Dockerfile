# Build from the projects/ folder, so the agent-guardrails package can be installed:
#   docker build -f secure-helpdesk-agent/Dockerfile -t secure-helpdesk-agent ..
# ../.dockerignore is an allow-list: only the files named there are sent to the build.
# Pin the base image by digest in production (Dependabot keeps it current): python:3.13-slim@sha256:<digest>
FROM python:3.13-slim AS build
WORKDIR /build
COPY agent-guardrails /build/agent-guardrails
COPY secure-helpdesk-agent/requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt /build/agent-guardrails

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_ENV=prod \
    AUDIT_PATH=/app/var/audit.jsonl
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
WORKDIR /app
COPY --from=build /install /usr/local
COPY secure-helpdesk-agent/app ./app
COPY secure-helpdesk-agent/data ./data
COPY secure-helpdesk-agent/ui ./ui
COPY secure-helpdesk-agent/scripts/selftest.py ./scripts/selftest.py
RUN mkdir -p /app/var && chown app:app /app/var
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2).status==200 else 1)"
CMD ["uvicorn", "app.api:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--no-server-header"]
