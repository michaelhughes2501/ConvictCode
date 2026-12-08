# syntax=docker/dockerfile:1
# Behind antivirus or a proxy that intercepts TLS: docker build --secret id=ca,src=/path/to/ca.crt .
FROM python:3.12-slim AS deps
WORKDIR /app
ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt ./
RUN --mount=type=secret,id=ca,required=false \
    if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi && \
    python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.12-slim AS runtime
WORKDIR /app
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 FLASK_APP=app.py FLASK_DEBUG=0
RUN useradd --create-home --uid 1001 appuser && mkdir -p /app/instance && chown -R appuser:appuser /app
COPY --from=deps /opt/venv /opt/venv
COPY --chown=appuser:appuser . .
USER appuser
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/resources', timeout=2)"
EXPOSE 5000
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--worker-class", "sync", "--timeout", "60", "app:app"]
