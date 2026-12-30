FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8103

COPY app ./app
COPY static ./static
COPY requirements.txt ./

RUN mkdir -p /app/data

EXPOSE 8103

CMD ["python", "-m", "app.server", "--host", "0.0.0.0", "--port", "8103"]
