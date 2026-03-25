"""Tests for telemetry setup module."""

import pytest
from unittest.mock import MagicMock, patch

from opentelemetry.sdk.resources import SERVICE_NAME, SERVICE_INSTANCE_ID
from opentelemetry.sdk.trace.export import SpanExporter
from opentelemetry.sdk.metrics.export import MetricExporter
from opentelemetry.sdk._logs.export import LogExporter

from app.config import OTELConfig
from app.telemetry import (
    create_resource,
    setup_tracing,
    setup_metrics,
    setup_logging,
    setup_telemetry,
    shutdown_telemetry,
    TelemetryComponents,
)


@pytest.fixture
def config():
    """Create a test configuration."""
    return OTELConfig(
        endpoint="http://localhost:11800",
        service_name="test-service",
        service_instance="test-instance",
        service_version="1.0.0",
        environment="test",
        send_interval_seconds=60,
        insecure=True,
        metric_export_interval_ms=30000,
    )


@pytest.fixture
def mock_span_exporter():
    """Create a mock span exporter."""
    exporter = MagicMock(spec=SpanExporter)
    exporter.shutdown = MagicMock()
    return exporter


@pytest.fixture
def mock_metric_exporter():
    """Create a mock metric exporter."""
    exporter = MagicMock(spec=MetricExporter)
    exporter.shutdown = MagicMock()
    exporter._preferred_temporality = {}
    exporter._preferred_aggregation = {}
    return exporter


@pytest.fixture
def mock_log_exporter():
    """Create a mock log exporter."""
    exporter = MagicMock(spec=LogExporter)
    exporter.shutdown = MagicMock()
    return exporter


class TestCreateResource:
    """Test cases for create_resource."""
    
    def test_creates_resource(self, config):
        """Test that resource is created."""
        resource = create_resource(config)
        assert resource is not None
    
    def test_contains_service_name(self, config):
        """Test that resource contains service name."""
        resource = create_resource(config)
        attrs = dict(resource.attributes)
        
        assert SERVICE_NAME in attrs
        assert attrs[SERVICE_NAME] == "test-service"
    
    def test_contains_service_instance(self, config):
        """Test that resource contains service instance."""
        resource = create_resource(config)
        attrs = dict(resource.attributes)
        
        assert SERVICE_INSTANCE_ID in attrs
        assert attrs[SERVICE_INSTANCE_ID] == "test-instance"
    
    def test_contains_service_layer(self, config):
        """Test that resource contains service.layer (required by SkyWalking)."""
        resource = create_resource(config)
        attrs = dict(resource.attributes)
        
        assert "service.layer" in attrs
        assert attrs["service.layer"] == "GENERAL"
    
    def test_contains_version(self, config):
        """Test that resource contains service version."""
        resource = create_resource(config)
        attrs = dict(resource.attributes)
        
        assert "service.version" in attrs
        assert attrs["service.version"] == "1.0.0"
    
    def test_contains_environment(self, config):
        """Test that resource contains deployment environment."""
        resource = create_resource(config)
        attrs = dict(resource.attributes)
        
        assert "deployment.environment" in attrs
        assert attrs["deployment.environment"] == "test"


class TestSetupTracing:
    """Test cases for setup_tracing."""
    
    def test_returns_provider_and_tracer(self, config, mock_span_exporter):
        """Test that setup returns provider and tracer."""
        resource = create_resource(config)
        
        provider, tracer = setup_tracing(resource, config, exporter=mock_span_exporter)
        
        assert provider is not None
        assert tracer is not None
    
    def test_tracer_can_create_spans(self, config, mock_span_exporter):
        """Test that tracer can create spans."""
        resource = create_resource(config)
        provider, tracer = setup_tracing(resource, config, exporter=mock_span_exporter)
        
        with tracer.start_as_current_span("test-span") as span:
            assert span is not None


class TestSetupMetrics:
    """Test cases for setup_metrics."""
    
    def test_returns_provider_and_meter(self, config, mock_metric_exporter):
        """Test that setup returns provider and meter."""
        resource = create_resource(config)
        
        provider, meter = setup_metrics(resource, config, exporter=mock_metric_exporter)
        
        assert provider is not None
        assert meter is not None
    
    def test_meter_can_create_counter(self, config, mock_metric_exporter):
        """Test that meter can create counter."""
        resource = create_resource(config)
        provider, meter = setup_metrics(resource, config, exporter=mock_metric_exporter)
        
        counter = meter.create_counter("test_counter")
        assert counter is not None
    
    def test_meter_can_create_histogram(self, config, mock_metric_exporter):
        """Test that meter can create histogram."""
        resource = create_resource(config)
        provider, meter = setup_metrics(resource, config, exporter=mock_metric_exporter)
        
        histogram = meter.create_histogram("test_histogram")
        assert histogram is not None


class TestSetupLogging:
    """Test cases for setup_logging."""
    
    def test_returns_provider_and_logger(self, config, mock_log_exporter):
        """Test that setup returns provider and logger."""
        resource = create_resource(config)
        
        provider, logger = setup_logging(resource, config, exporter=mock_log_exporter)
        
        assert provider is not None
        assert logger is not None
    
    def test_logger_has_handlers(self, config, mock_log_exporter):
        """Test that logger has handlers configured."""
        resource = create_resource(config)
        provider, logger = setup_logging(resource, config, exporter=mock_log_exporter)
        
        assert len(logger.handlers) >= 1  # At least console handler


class TestTelemetryComponents:
    """Test cases for TelemetryComponents dataclass."""
    
    def test_dataclass_fields(self):
        """Test that dataclass has expected fields."""
        import dataclasses
        
        fields = {f.name for f in dataclasses.fields(TelemetryComponents)}
        
        assert "resource" in fields
        assert "tracer" in fields
        assert "meter" in fields
        assert "logger" in fields
        assert "tracer_provider" in fields
        assert "meter_provider" in fields
        assert "logger_provider" in fields


class TestShutdownTelemetry:
    """Test cases for shutdown_telemetry."""
    
    def test_calls_shutdown_on_providers(self):
        """Test that shutdown is called on all providers."""
        mock_tracer_provider = MagicMock()
        mock_meter_provider = MagicMock()
        mock_logger_provider = MagicMock()
        
        components = TelemetryComponents(
            resource=MagicMock(),
            tracer=MagicMock(),
            meter=MagicMock(),
            logger=MagicMock(),
            tracer_provider=mock_tracer_provider,
            meter_provider=mock_meter_provider,
            logger_provider=mock_logger_provider,
        )
        
        shutdown_telemetry(components)
        
        mock_tracer_provider.shutdown.assert_called_once()
        mock_meter_provider.shutdown.assert_called_once()
        mock_logger_provider.shutdown.assert_called_once()
    
    def test_handles_none_providers(self):
        """Test that shutdown handles None providers gracefully."""
        components = TelemetryComponents(
            resource=MagicMock(),
            tracer=MagicMock(),
            meter=MagicMock(),
            logger=MagicMock(),
            tracer_provider=None,
            meter_provider=None,
            logger_provider=None,
        )
        
        # Should not raise
        shutdown_telemetry(components)


class TestSetupTelemetry:
    """Test cases for setup_telemetry integration."""
    
    def test_validates_config(self):
        """Test that invalid config raises error."""
        invalid_config = OTELConfig(
            endpoint="",  # Invalid
            service_name="test",
            service_instance="test",
            service_version="1.0.0",
            environment="test",
            send_interval_seconds=60,
            insecure=True,
            metric_export_interval_ms=30000,
        )
        
        with pytest.raises(ValueError):
            setup_telemetry(invalid_config)
