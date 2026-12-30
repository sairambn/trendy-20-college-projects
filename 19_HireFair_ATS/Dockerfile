FROM python:3.12-slim
WORKDIR /app
COPY . .
ENV PORT=8119 HOST=0.0.0.0
EXPOSE 8119
CMD ["python", "-m", "app.server", "--port", "8119"]
