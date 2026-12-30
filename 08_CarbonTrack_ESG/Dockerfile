FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV PORT=8108 HOST=0.0.0.0
EXPOSE 8108
CMD ["python", "-m", "app.server", "--port", "8108"]
