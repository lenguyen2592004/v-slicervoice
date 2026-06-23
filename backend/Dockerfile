FROM python:3.10-slim

WORKDIR /app

# 1. Install only runtime libraries needed by ffmpeg (used by faster-whisper).
#    We do NOT install build tools because all Python packages come from
#    pre-built wheels (av==12.0.0, llama-cpp-python has wheels, etc.).
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsndfile1 \
    && rm -rf /var/lib/apt/lists/*

# 2. Upgrade pip so it can find the newest pre-built wheels.
RUN pip install --upgrade pip

# 3. Install Python dependencies first to leverage Docker layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4. Copy application code and pre-downloaded model placeholders.
COPY . .

# Cloud Run (and most container platforms) inject the PORT environment variable.
# Expose 8080 as the conventional default.
EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
