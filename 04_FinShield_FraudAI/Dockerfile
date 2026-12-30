FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8104

COPY app ./app
COPY static ./static
COPY requirements.txt LICENSE README.md ./

RUN mkdir -p /app/data && useradd -m finshield && chown -R finshield:finshield /app
USER finshield

EXPOSE 8104
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8104/api/health', timeout=2)" || exit 1

CMD ["python", "-m", "app.server", "--host", "0.0.0.0", "--port", "8104"]
