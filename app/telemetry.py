"""Telemetry setup module for OpenTelemetry with SkyWalking."""

import logging
import sys
from dataclasses import dataclass
from typing import Optional, Callable, List

from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SpanExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader, MetricExporter
from opentelemetry.sdk.resources import Resource, SERVICE_NAME, SERVICE_INSTANCE_ID
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter
from opentelemetry.exporter.otlp.proto.grpc._log_exporter import OTLPLogExporter
from opentelemetry.sdk._logs import LoggerProvider, LoggingHandler
from opentelemetry.sdk._logs.export import BatchLogRecordProcessor, LogExporter
from opentelemetry._logs import set_logger_provider

from .config import OTELConfig


@dataclass
class TelemetryComponents:
    """Container for all telemetry components."""
    
    resource: Resource
    tracer: trace.Tracer
    meter: metrics.Meter
    logger: logging.Logger
    tracer_provider: TracerProvider
    meter_provider: MeterProvider
    logger_provider: LoggerProvider


def create_resource(config: OTELConfig) -> Resource:
    """
    Create OTEL resource with service attributes.
    
    Args:
        config: Application configuration.
        
    Returns:
        Configured Resource instance.
    """
    return Resource.create({
        SERVICE_NAME: config.service_name,
        SERVICE_INSTANCE_ID: config.service_instance,
        "service.layer": "GENERAL",  # Required by SkyWalking
        "service.version": config.service_version,
        "deployment.environment": config.environment,
    })


def setup_tracing(
    resource: Resource,
    config: OTELConfig,
    exporter: Optional[SpanExporter] = None,
) -> tuple[TracerProvider, trace.Tracer]:
    """
    Setup OpenTelemetry tracing with gRPC exporter.
    
    Args:
        resource: OTEL resource.
        config: Application configuration.
        exporter: Optional custom exporter for testing.
        
    Returns:
        Tuple of (TracerProvider, Tracer).
    """
    if exporter is None:
        exporter = OTLPSpanExporter(
            endpoint=config.endpoint,
            insecure=config.insecure,
        )
    
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(BatchSpanProcessor(exporter))
    trace.set_tracer_provider(provider)
    
    return provider, trace.get_tracer(__name__)


def setup_metrics(
    resource: Resource,
    config: OTELConfig,
    exporter: Optional[MetricExporter] = None,
) -> tuple[MeterProvider, metrics.Meter]:
    """
    Setup OpenTelemetry metrics with gRPC exporter.
    
    Args:
        resource: OTEL resource.
        config: Application configuration.
        exporter: Optional custom exporter for testing.
        
    Returns:
        Tuple of (MeterProvider, Meter).
    """
    if exporter is None:
        exporter = OTLPMetricExporter(
            endpoint=config.endpoint,
            insecure=config.insecure,
        )
    
    metric_reader = PeriodicExportingMetricReader(
        exporter=exporter,
        export_interval_millis=config.metric_export_interval_ms,
    )
    
    provider = MeterProvider(resource=resource, metric_readers=[metric_reader])
    metrics.set_meter_provider(provider)
    
    return provider, metrics.get_meter(__name__)


def setup_logging(
    resource: Resource,
    config: OTELConfig,
    exporter: Optional[LogExporter] = None,
) -> tuple[LoggerProvider, logging.Logger]:
    """
    Setup OpenTelemetry logging with gRPC exporter.
    
    Args:
        resource: OTEL resource.
        config: Application configuration.
        exporter: Optional custom exporter for testing.
        
    Returns:
        Tuple of (LoggerProvider, Logger).
    """
    if exporter is None:
        exporter = OTLPLogExporter(
            endpoint=config.endpoint,
            insecure=config.insecure,
        )
    
    logger_provider = LoggerProvider(resource=resource)
    logger_provider.add_log_record_processor(BatchLogRecordProcessor(exporter))
    set_logger_provider(logger_provider)
    
    # Create OTEL logging handler
    otel_handler = LoggingHandler(level=logging.INFO, logger_provider=logger_provider)
    
    # Setup Python logger
    logger = logging.getLogger("otel_demo")
    logger.setLevel(logging.INFO)
    logger.addHandler(otel_handler)
    
    # Add console handler for local visibility
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    ))
    logger.addHandler(console_handler)
    
    return logger_provider, logger


def setup_telemetry(config: OTELConfig) -> TelemetryComponents:
    """
    Setup all telemetry components.
    
    Args:
        config: Application configuration.
        
    Returns:
        TelemetryComponents containing all initialized components.
    """
    config.validate()
    
    resource = create_resource(config)
    tracer_provider, tracer = setup_tracing(resource, config)
    meter_provider, meter = setup_metrics(resource, config)
    logger_provider, logger = setup_logging(resource, config)
    
    return TelemetryComponents(
        resource=resource,
        tracer=tracer,
        meter=meter,
        logger=logger,
        tracer_provider=tracer_provider,
        meter_provider=meter_provider,
        logger_provider=logger_provider,
    )


def shutdown_telemetry(components: TelemetryComponents) -> None:
    """
    Gracefully shutdown all telemetry components.
    
    Args:
        components: TelemetryComponents to shutdown.
    """
    if components.tracer_provider:
        components.tracer_provider.shutdown()
    if components.meter_provider:
        components.meter_provider.shutdown()
    if components.logger_provider:
        components.logger_provider.shutdown()
