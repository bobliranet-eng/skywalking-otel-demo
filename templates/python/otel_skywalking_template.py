#!/usr/bin/env python3
"""
OpenTelemetry gRPC Template for Apache SkyWalking

This template demonstrates the minimal setup required to send
traces, metrics, and logs to Apache SkyWalking via OTLP/gRPC.

Usage:
    1. Install dependencies:
       pip install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp-proto-grpc

    2. Set environment variables (optional):
       export OTEL_EXPORTER_OTLP_ENDPOINT=http://skywalking-oap:11800
       export OTEL_SERVICE_NAME=your-service

    3. Run:
       python otel_skywalking_template.py
"""

import os
import logging
from typing import Optional

# OpenTelemetry imports
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_INSTANCE_ID
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor
from opentelemetry._logs import set_logger_provider


# =============================================================================
# Configuration
# =============================================================================

# Get configuration from environment or use defaults
OTEL_ENDPOINT = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:11800")
SERVICE_NAME_VALUE = os.getenv("OTEL_SERVICE_NAME", "my-python-service")
SERVICE_INSTANCE_VALUE = os.getenv("OTEL_SERVICE_INSTANCE", "instance-1")


# =============================================================================
# Resource Creation (Required by SkyWalking)
# =============================================================================

def create_resource() -> Resource:
    """
    Create OTEL resource with attributes required by SkyWalking.
    
    IMPORTANT: SkyWalking requires:
    - service.name: Name of your service
    - service.layer: Set to "GENERAL" for most services
    """
    return Resource.create({
        SERVICE_NAME: SERVICE_NAME_VALUE,
        SERVICE_INSTANCE_ID: SERVICE_INSTANCE_VALUE,
        "service.layer": "GENERAL",  # Required by SkyWalking!
        "service.version": "1.0.0",
        "deployment.environment": os.getenv("ENVIRONMENT", "development"),
    })


# =============================================================================
# Tracing Setup
# =============================================================================

def setup_tracing(resource: Resource) -> trace.Tracer:
    """
    Setup OpenTelemetry tracing with gRPC exporter to SkyWalking.
    
    Returns:
        Tracer instance for creating spans.
    """
    # Create OTLP gRPC exporter
    exporter = OTLPSpanExporter(
        endpoint=OTEL_ENDPOINT,
        insecure=True,  # Set to False for TLS in production
    )
    
    # Create and configure TracerProvider
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    
    # Set as global tracer provider
    trace.set_tracer_provider(provider)
    
    return trace.get_tracer(__name__)


# =============================================================================
# Metrics Setup
# =============================================================================

def setup_metrics(resource: Resource) -> metrics.Meter:
    """
    Setup OpenTelemetry metrics with gRPC exporter to SkyWalking.
    
    Returns:
        Meter instance for creating metric instruments.
    """
    # Create OTLP gRPC exporter
    exporter = OTLPMetricExporter(
        endpoint=OTEL_ENDPOINT,
        insecure=True,
    )
    
    # Create periodic reader (exports every 30 seconds)
    reader = PeriodicExportingMetricReader(
        exporter=exporter,
        export_interval_millis=30000,
    )
    
    # Create and configure MeterProvider
    provider = MeterProvider(resource=resource, metric_readers=[reader])
    
    # Set as global meter provider
    metrics.set_meter_provider(provider)
    
    return metrics.get_meter(__name__)


# =============================================================================
# Logging Setup
# =============================================================================

def setup_logging(resource: Resource) -> logging.Logger:
    """
    Setup OpenTelemetry logging with gRPC exporter to SkyWalking.
    
    Returns:
        Python Logger that sends logs to SkyWalking via OTEL.
    """
    # Create OTLP gRPC exporter
    exporter = OTLPLogExporter(
        endpoint=OTEL_ENDPOINT,
        insecure=True,
    )
    
    # Create LoggerProvider
    logger_provider = LoggerProvider(resource=resource)
    logger_provider.add_log_record_processor(BatchLogRecordProcessor(exporter))
    
    # Set as global logger provider
    set_logger_provider(logger_provider)
    
    # Create logging handler that sends to OTEL
    handler = LoggingHandler(level=logging.INFO, logger_provider=logger_provider)
    
    # Configure Python logger
    logger = logging.getLogger("otel_app")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    
    return logger


# =============================================================================
# Usage Examples
# =============================================================================

def example_trace_usage(tracer: trace.Tracer):
    """Example: Creating traces with spans."""
    
    # Simple span
    with tracer.start_as_current_span("process_request") as span:
        span.set_attribute("user.id", "12345")
        span.set_attribute("request.type", "api")
        
        # Nested span
        with tracer.start_as_current_span("database_query") as child_span:
            child_span.set_attribute("db.system", "postgresql")
            child_span.set_attribute("db.operation", "SELECT")
            # ... your database code here ...
            
        # Add event to span
        span.add_event("validation_complete", attributes={"status": "passed"})


def example_metrics_usage(meter: metrics.Meter):
    """Example: Creating and recording metrics."""
    
    # Counter - monotonically increasing
    request_counter = meter.create_counter(
        name="http_requests_total",
        description="Total HTTP requests",
        unit="1",
    )
    request_counter.add(1, attributes={"method": "GET", "path": "/api/users"})
    
    # Histogram - for distributions (latencies, sizes)
    latency_histogram = meter.create_histogram(
        name="http_request_duration_ms",
        description="HTTP request latency",
        unit="ms",
    )
    latency_histogram.record(42.5, attributes={"method": "GET"})
    
    # UpDownCounter - can increase or decrease
    active_connections = meter.create_up_down_counter(
        name="active_connections",
        description="Number of active connections",
        unit="1",
    )
    active_connections.add(1)   # Connection opened
    active_connections.add(-1)  # Connection closed


def example_logging_usage(logger: logging.Logger):
    """Example: Sending logs to SkyWalking."""
    
    logger.info("Application started")
    logger.warning("High memory usage detected", extra={"memory_percent": 85.5})
    logger.error("Failed to connect to database", extra={"db_host": "localhost"})


# =============================================================================
# Main
# =============================================================================

def main():
    """Initialize OTEL and run examples."""
    print(f"Connecting to SkyWalking at: {OTEL_ENDPOINT}")
    print(f"Service name: {SERVICE_NAME_VALUE}")
    
    # Create shared resource
    resource = create_resource()
    
    # Setup all telemetry
    tracer = setup_tracing(resource)
    meter = setup_metrics(resource)
    logger = setup_logging(resource)
    
    print("✓ OpenTelemetry initialized successfully!")
    
    # Run examples
    example_trace_usage(tracer)
    example_metrics_usage(meter)
    example_logging_usage(logger)
    
    print("✓ Sent example telemetry data")
    print("Check SkyWalking UI to see your data!")


if __name__ == "__main__":
    main()
