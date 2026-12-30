FROM python:3.12-slim

WORKDIR /app
COPY app ./app
COPY static ./static
COPY requirements.txt LICENSE ./

ENV HOST=0.0.0.0
ENV PORT=8102
ENV PHISHGUARD_DB_PATH=/app/data/phishguard.db

VOLUME ["/app/data"]
EXPOSE 8102

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8102/api/health', timeout=3)"

CMD ["python", "-m", "app.server"]
