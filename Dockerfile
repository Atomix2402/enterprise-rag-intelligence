FROM python:3.12-slim

WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
ENV PYTHONPATH=/app/src
ENV DATA_DIR=/app/data/synthetic
ENV CHROMA_PERSIST_DIR=/app/storage/chroma
ENV USERS_DIR=/app/data/users

RUN python scripts/generate_synthetic_data.py

EXPOSE 8000
CMD ["sh", "-c", "python -c \"from enterprise_rag.pipeline.orchestrator import EnterpriseRAGPipeline; EnterpriseRAGPipeline().ingest()\" && uvicorn enterprise_rag.api.main:app --host 0.0.0.0 --port 8000"]
