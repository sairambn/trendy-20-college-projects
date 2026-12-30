FROM python:3.12-slim

WORKDIR /app
COPY app ./app
COPY static ./static
COPY requirements.txt .

ENV HOST=0.0.0.0
ENV PORT=8101
EXPOSE 8101

VOLUME ["/app/data"]
CMD ["python", "app/server.py", "--host", "0.0.0.0", "--port", "8101"]
