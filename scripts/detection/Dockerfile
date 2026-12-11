FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1

ENV OMP_NUM_THREADS=1
ENV OPENBLAS_NUM_THREADS=1
ENV MKL_NUM_THREADS=1

COPY requirements-worker.txt .

RUN pip install --no-cache-dir -r requirements-worker.txt

COPY detection_worker.py .
COPY es_reader.py .
COPY live_features.py .
COPY ml_inference.py .
COPY kan59_rules.py .
COPY hybrid_detector.py .
COPY alert_builder.py .
COPY alert_repository.py .

ENTRYPOINT ["python", "detection_worker.py"]

CMD ["--interval", "120"]
