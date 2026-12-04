FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    g++ \
    cmake \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
COPY tests/requirements-test.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install --no-cache-dir -r requirements-test.txt

# Copy application code
COPY core/ ./core/
COPY utils/ ./utils/
COPY tests/ ./tests/
COPY main.py .
COPY config.yml .

# Set Python path
ENV PYTHONPATH=/app

# Run tests by default
CMD ["/app/tests/run_tests.sh"]
