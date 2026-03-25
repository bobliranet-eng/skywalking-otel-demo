"""Configuration module for OTEL Demo."""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class OTELConfig:
    """Configuration for OpenTelemetry exporters."""
    
    endpoint: str
    service_name: str
    service_instance: str
    service_version: str
    environment: str
    send_interval_seconds: int
    insecure: bool
    metric_export_interval_ms: int
    
    @classmethod
    def from_env(cls) -> "OTELConfig":
        """Create configuration from environment variables."""
        return cls(
            endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://localhost:11800"),
            service_name=os.getenv("OTEL_SERVICE_NAME", "python-otel-demo"),
            service_instance=os.getenv("OTEL_SERVICE_INSTANCE", "demo-instance-1"),
            service_version=os.getenv("OTEL_SERVICE_VERSION", "1.0.0"),
            environment=os.getenv("OTEL_ENVIRONMENT", "demo"),
            send_interval_seconds=int(os.getenv("SEND_INTERVAL_SECONDS", "60")),
            insecure=os.getenv("OTEL_INSECURE", "true").lower() == "true",
            metric_export_interval_ms=int(os.getenv("OTEL_METRIC_EXPORT_INTERVAL_MS", "30000")),
        )
    
    def validate(self) -> None:
        """Validate configuration values."""
        if not self.endpoint:
            raise ValueError("OTEL endpoint cannot be empty")
        if not self.service_name:
            raise ValueError("Service name cannot be empty")
        if self.send_interval_seconds < 1:
            raise ValueError("Send interval must be at least 1 second")
        if self.metric_export_interval_ms < 1000:
            raise ValueError("Metric export interval must be at least 1000ms")
