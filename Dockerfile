# Use Python 3.10 slim image
FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt requirements-gurobi.txt ./

# Install Python dependencies
# Build with --build-arg REQUIREMENTS=requirements-gurobi.txt to include Gurobi
ARG REQUIREMENTS=requirements.txt
RUN pip install --no-cache-dir -r $REQUIREMENTS

# Copy source code
COPY src/ ./src/
COPY inputs/ ./inputs/

# Create directories for results and cache
RUN mkdir -p /app/results /app/data

# Expose port
EXPOSE 8000

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app
ENV DISTANCE_CACHE_DB=/app/data/distance_cache.db

# Run the application
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]
