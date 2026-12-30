FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV PORT=8111 HOST=0.0.0.0
EXPOSE 8111
CMD ["python", "-m", "app.server", "--port", "8111"]
