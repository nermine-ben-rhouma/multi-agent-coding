FROM python:3.11-slim
RUN pip install --no-cache-dir fastapi uvicorn httpx pytest ruff
RUN useradd -m runner
USER runner
WORKDIR /workspace
ENV PYTHONDONTWRITEBYTECODE=1