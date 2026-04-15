FROM python:3.11-slim

# Základní balíčky (pro případné další utility)
RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

# Nainstaluj Python knihovny
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Nakopíruj hlavní skript
COPY main.py /app/main.py
WORKDIR /app

CMD ["python3", "/app/main.py"]
