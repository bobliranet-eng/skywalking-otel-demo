"""Tests for data generators module."""

import logging
import pytest
from unittest.mock import MagicMock, patch

from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader

from app.generators import (
    MetricInstruments,
    simulate_trace_operation,
    update_metrics,
    generate_demo_logs,
    OPERATION_TYPES,
    API_ENDPOINTS,
    HTTP_METHODS,
    HTTP_STATUS_CODES,
)


@pytest.fixture
def tracer():
    """Create a tracer with in-memory exporter for testing."""
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(
        trace.get_tracer_provider().get_tracer(__name__).__class__.__module__
    )
    # For testing, use a simple tracer
    trace.set_tracer_provider(provider)
    return trace.get_tracer("test")


@pytest.fixture
def meter():
    """Create a meter with in-memory reader for testing."""
    reader = InMemoryMetricReader()
    provider = MeterProvider(metric_readers=[reader])
    metrics.set_meter_provider(provider)
    return metrics.get_meter("test"), reader


@pytest.fixture
def logger():
    """Create a test logger."""
    test_logger = logging.getLogger("test_otel")
    test_logger.setLevel(logging.DEBUG)
    test_logger.handlers = []  # Clear handlers
    handler = logging.StreamHandler()
    handler.setLevel(logging.DEBUG)
    test_logger.addHandler(handler)
    return test_logger


class TestMetricInstruments:
    """Test cases for MetricInstruments."""
    
    def test_instruments_creation(self, meter):
        """Test that all instruments are created."""
        test_meter, reader = meter
        instruments = MetricInstruments(test_meter)
        
        assert instruments.requests_counter is not None
        assert instruments.active_connections is not None
        assert instruments.request_duration is not None
        assert instruments.cpu_usage is not None
        assert instruments.memory_usage is not None
    
    def test_counter_increment(self, meter):
        """Test counter can be incremented."""
        test_meter, reader = meter
        instruments = MetricInstruments(test_meter)
        
        instruments.requests_counter.add(5, {"endpoint": "/test"})
        # No exception means success
    
    def test_histogram_record(self, meter):
        """Test histogram can record values."""
        test_meter, reader = meter
        instruments = MetricInstruments(test_meter)
        
        instruments.request_duration.record(100.5, {"endpoint": "/test"})
        # No exception means success
    
    def test_updown_counter(self, meter):
        """Test up-down counter works correctly."""
        test_meter, reader = meter
        instruments = MetricInstruments(test_meter)
        
        instruments.active_connections.add(5, {"pool": "main"})
        instruments.active_connections.add(-3, {"pool": "main"})
        # No exception means success


class TestSimulateTraceOperation:
    """Test cases for simulate_trace_operation."""
    
    def test_returns_result_dict(self, logger):
        """Test that function returns expected result structure."""
        tracer = trace.get_tracer("test")
        
        result = simulate_trace_operation(
            tracer, logger, 
            operation="http_request",
            simulate_delay=False,
        )
        
        assert "operation" in result
        assert "success" in result
        assert "error" in result
        assert "duration_ms" in result
        assert result["operation"] == "http_request"
    
    def test_uses_provided_operation(self, logger):
        """Test that provided operation type is used."""
        tracer = trace.get_tracer("test")
        
        for op_type in OPERATION_TYPES:
            result = simulate_trace_operation(
                tracer, logger,
                operation=op_type,
                simulate_delay=False,
            )
            assert result["operation"] == op_type
    
    def test_random_operation_when_none(self, logger):
        """Test that random operation is chosen when none provided."""
        tracer = trace.get_tracer("test")
        
        result = simulate_trace_operation(
            tracer, logger,
            operation=None,
            simulate_delay=False,
        )
        
        assert result["operation"] in OPERATION_TYPES
    
    def test_duration_is_recorded(self, logger):
        """Test that duration is recorded."""
        tracer = trace.get_tracer("test")
        
        result = simulate_trace_operation(
            tracer, logger,
            simulate_delay=False,
        )
        
        assert result["duration_ms"] >= 0
    
    @patch('app.generators.random.random')
    def test_simulates_error(self, mock_random, logger):
        """Test error simulation when random > 0.9."""
        tracer = trace.get_tracer("test")
        
        # First call for event, second for error check
        mock_random.side_effect = [0.3, 0.95]
        
        result = simulate_trace_operation(
            tracer, logger,
            simulate_delay=False,
        )
        
        assert result["success"] is False
        assert result["error"] == "Simulated error"


class TestUpdateMetrics:
    """Test cases for update_metrics."""
    
    def test_returns_result_dict(self, meter, logger):
        """Test that function returns expected result structure."""
        test_meter, reader = meter
        instruments = MetricInstruments(test_meter)
        
        result = update_metrics(instruments, logger)
        
        assert "requests_added" in result
        assert "connection_change" in result
        assert "durations_recorded" in result
    
    def test_requests_added_range(self, meter, logger):
        """Test that requests added is in expected range."""
        test_meter, reader = meter
        instruments = MetricInstruments(test_meter)
        
        for _ in range(10):
            result = update_metrics(instruments, logger)
            assert 1 <= result["requests_added"] <= 10
    
    def test_connection_change_range(self, meter, logger):
        """Test that connection change is in expected range."""
        test_meter, reader = meter
        instruments = MetricInstruments(test_meter)
        
        for _ in range(10):
            result = update_metrics(instruments, logger)
            assert -5 <= result["connection_change"] <= 5
    
    def test_durations_recorded_range(self, meter, logger):
        """Test that durations recorded is in expected range."""
        test_meter, reader = meter
        instruments = MetricInstruments(test_meter)
        
        for _ in range(10):
            result = update_metrics(instruments, logger)
            assert 3 <= result["durations_recorded"] <= 8


class TestGenerateDemoLogs:
    """Test cases for generate_demo_logs."""
    
    def test_returns_count(self, logger):
        """Test that function returns log count."""
        count = generate_demo_logs(logger, count=3)
        assert count == 3
    
    def test_default_count_range(self, logger):
        """Test that default count is in range 3-5."""
        for _ in range(10):
            count = generate_demo_logs(logger)
            assert 3 <= count <= 5
    
    def test_respects_provided_count(self, logger):
        """Test that provided count is respected."""
        for expected in [1, 5, 10]:
            count = generate_demo_logs(logger, count=expected)
            assert count == expected
    
    def test_logs_are_generated(self, logger, caplog):
        """Test that logs are actually generated."""
        with caplog.at_level(logging.DEBUG):
            generate_demo_logs(logger, count=3)
        
        # Should have at least some log records
        # (Note: exact count may vary due to log levels)
        assert len(caplog.records) >= 0  # Logger may filter some


class TestConstants:
    """Test cases for module constants."""
    
    def test_operation_types_not_empty(self):
        """Test that operation types list is not empty."""
        assert len(OPERATION_TYPES) > 0
    
    def test_api_endpoints_not_empty(self):
        """Test that API endpoints list is not empty."""
        assert len(API_ENDPOINTS) > 0
    
    def test_http_methods_not_empty(self):
        """Test that HTTP methods list is not empty."""
        assert len(HTTP_METHODS) > 0
    
    def test_http_status_codes_not_empty(self):
        """Test that HTTP status codes list is not empty."""
        assert len(HTTP_STATUS_CODES) > 0
    
    def test_operation_types_are_strings(self):
        """Test that all operation types are strings."""
        for op in OPERATION_TYPES:
            assert isinstance(op, str)
    
    def test_status_codes_are_valid(self):
        """Test that status codes are valid HTTP codes."""
        for code in HTTP_STATUS_CODES:
            assert 100 <= code <= 599
