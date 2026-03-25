"""Tests for configuration module."""

import os
import pytest
from unittest.mock import patch

from app.config import OTELConfig


class TestOTELConfig:
    """Test cases for OTELConfig."""
    
    def test_default_values(self):
        """Test that default values are set correctly."""
        with patch.dict(os.environ, {}, clear=True):
            config = OTELConfig.from_env()
            
            assert config.endpoint == "http://localhost:11800"
            assert config.service_name == "python-otel-demo"
            assert config.service_instance == "demo-instance-1"
            assert config.service_version == "1.0.0"
            assert config.environment == "demo"
            assert config.send_interval_seconds == 60
            assert config.insecure is True
            assert config.metric_export_interval_ms == 30000
    
    def test_from_environment(self):
        """Test loading configuration from environment variables."""
        env_vars = {
            "OTEL_EXPORTER_OTLP_ENDPOINT": "http://skywalking:11800",
            "OTEL_SERVICE_NAME": "test-service",
            "OTEL_SERVICE_INSTANCE": "test-instance",
            "OTEL_SERVICE_VERSION": "2.0.0",
            "OTEL_ENVIRONMENT": "production",
            "SEND_INTERVAL_SECONDS": "30",
            "OTEL_INSECURE": "false",
            "OTEL_METRIC_EXPORT_INTERVAL_MS": "60000",
        }
        
        with patch.dict(os.environ, env_vars, clear=True):
            config = OTELConfig.from_env()
            
            assert config.endpoint == "http://skywalking:11800"
            assert config.service_name == "test-service"
            assert config.service_instance == "test-instance"
            assert config.service_version == "2.0.0"
            assert config.environment == "production"
            assert config.send_interval_seconds == 30
            assert config.insecure is False
            assert config.metric_export_interval_ms == 60000
    
    def test_validate_success(self):
        """Test that valid configuration passes validation."""
        config = OTELConfig(
            endpoint="http://localhost:11800",
            service_name="test",
            service_instance="instance-1",
            service_version="1.0.0",
            environment="test",
            send_interval_seconds=60,
            insecure=True,
            metric_export_interval_ms=30000,
        )
        
        # Should not raise
        config.validate()
    
    def test_validate_empty_endpoint(self):
        """Test that empty endpoint fails validation."""
        config = OTELConfig(
            endpoint="",
            service_name="test",
            service_instance="instance-1",
            service_version="1.0.0",
            environment="test",
            send_interval_seconds=60,
            insecure=True,
            metric_export_interval_ms=30000,
        )
        
        with pytest.raises(ValueError, match="endpoint cannot be empty"):
            config.validate()
    
    def test_validate_empty_service_name(self):
        """Test that empty service name fails validation."""
        config = OTELConfig(
            endpoint="http://localhost:11800",
            service_name="",
            service_instance="instance-1",
            service_version="1.0.0",
            environment="test",
            send_interval_seconds=60,
            insecure=True,
            metric_export_interval_ms=30000,
        )
        
        with pytest.raises(ValueError, match="Service name cannot be empty"):
            config.validate()
    
    def test_validate_invalid_send_interval(self):
        """Test that invalid send interval fails validation."""
        config = OTELConfig(
            endpoint="http://localhost:11800",
            service_name="test",
            service_instance="instance-1",
            service_version="1.0.0",
            environment="test",
            send_interval_seconds=0,
            insecure=True,
            metric_export_interval_ms=30000,
        )
        
        with pytest.raises(ValueError, match="Send interval must be at least 1 second"):
            config.validate()
    
    def test_validate_invalid_metric_interval(self):
        """Test that invalid metric export interval fails validation."""
        config = OTELConfig(
            endpoint="http://localhost:11800",
            service_name="test",
            service_instance="instance-1",
            service_version="1.0.0",
            environment="test",
            send_interval_seconds=60,
            insecure=True,
            metric_export_interval_ms=500,
        )
        
        with pytest.raises(ValueError, match="Metric export interval must be at least 1000ms"):
            config.validate()
