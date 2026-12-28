FROM python:3.12-slim

# Install FFmpeg (with libass + drawtext fonts) for smooth satellite zoom MP4 rendering
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fonts-dejavu-core \
    fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT=8080
ENV PYTHONUNBUFFERED=1

EXPOSE 8080

CMD ["sh", "-c", "uvicorn shorts_crew.dashboard:app --host 0.0.0.0 --port ${PORT}"]
