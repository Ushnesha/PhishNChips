FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Run the application
# Default to main_cloud_ready (supports both local and cloud)
# Can be overridden in docker-compose.yml
CMD ["uvicorn", "main_cloud_ready:app", "--host", "0.0.0.0", "--port", "8000"]

