# Use a lightweight Python base image
FROM python:3.11-slim

# Install build tools (required for some wheels)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential && rm -rf /var/lib/apt/lists/*

# Create a non‑root user for security
RUN useradd -m appuser
WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY . .

# Switch to non‑root user
USER appuser

# Expose the Flask port
EXPOSE 8080

# Run the application
CMD ["python", "main.py"]
