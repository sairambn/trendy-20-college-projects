FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV PORT=8114 HOST=0.0.0.0
EXPOSE 8114
CMD ["python", "-m", "app.server", "--port", "8114"]
