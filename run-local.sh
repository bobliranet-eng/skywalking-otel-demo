#!/bin/bash
# Run the Python OTEL demo locally (without Docker)
# Make sure SkyWalking is running first!

set -e

# Configuration
export OTEL_EXPORTER_OTLP_ENDPOINT="http://localhost:11800"
export OTEL_SERVICE_NAME="python-otel-demo-local"
export OTEL_SERVICE_INSTANCE="local-dev-1"
export SEND_INTERVAL_SECONDS="30"

# Create virtual environment if not exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -q -r requirements.txt

# Run the application
echo "Starting OTEL demo..."
python -m app.main
