FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8105

WORKDIR /app
COPY . /app

RUN mkdir -p /app/data && useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8105
CMD ["python", "app/server.py", "--host", "0.0.0.0", "--port", "8105"]
