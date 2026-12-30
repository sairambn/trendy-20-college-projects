FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV PORT=8110 HOST=0.0.0.0
EXPOSE 8110
CMD ["python", "-m", "app.server", "--port", "8110"]
