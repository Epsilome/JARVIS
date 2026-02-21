# syntax=docker/dockerfile:1
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    APP_HOME=/app

# Create working directory
WORKDIR $APP_HOME

# Install system dependencies required for pyaudio and other packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    portaudio19-dev \
    libasound-dev \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Copy python dependencies
COPY requirements.txt ./

# Install python dependencies from requirements file
# RUN pip install --no-cache-dir -r requirements.txt

# Or if the project installs from setup.py / pyproject.toml as indicated by 'pip install -e .' in README
COPY pyproject.toml .
# COPY src/ ./src/ 
RUN pip install --no-cache-dir -e .

# Copy application source code
COPY . .

# Run the assistant command by default
CMD ["assistant", "listen"]
