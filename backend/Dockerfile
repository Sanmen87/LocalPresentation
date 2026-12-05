FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
WORKDIR /studio
COPY backend/requirements.lock backend/requirements.lock
RUN pip install --no-cache-dir -r backend/requirements.lock
# The Node runtime bundled with Playwright needs libatomic even to run its installer.
RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 && python -m playwright install --with-deps chromium && rm -rf /var/lib/apt/lists/*
COPY backend/ backend/
COPY config/ config/
RUN pip install --no-deps -e ./backend && useradd --create-home studio && mkdir -p /studio/data && chown -R studio:studio /studio/data /ms-playwright
USER studio
ENV LPS_DATA_DIR=/studio/data LPS_CONFIG=/studio/config/default.yaml
EXPOSE 8000
HEALTHCHECK --interval=20s --timeout=5s --start-period=15s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health',timeout=3)"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
