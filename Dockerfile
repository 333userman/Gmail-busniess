FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends clamav clamav-freshclam yara ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /var/lib/clamav /tmp/appvault
EXPOSE 10000
CMD ["sh","-c","freshclam || true; uvicorn server:app --host 0.0.0.0 --port ${PORT:-10000}"]
