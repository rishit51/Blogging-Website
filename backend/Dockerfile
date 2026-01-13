FROM python:3.11-slim

WORKDIR /app

# optional but helpful for certain deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# install dependencies first (better layer caching)
COPY req.txt .
RUN pip install --no-cache-dir -r req.txt

# copy rest of the code
COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
