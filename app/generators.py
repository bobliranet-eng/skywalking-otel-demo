"""Data generators for demo telemetry."""

import logging
import random
import time
from datetime import datetime
from typing import Dict, List, Tuple, Any

from opentelemetry import trace, metrics
from opentelemetry.trace import Status, StatusCode


# Operation types for trace simulation
OPERATION_TYPES: List[str] = ["http_request", "database_query", "cache_lookup", "api_call"]

# API endpoints for metrics
API_ENDPOINTS: List[str] = ["/api/users", "/api/orders", "/api/products"]

# HTTP methods
HTTP_METHODS: List[str] = ["GET", "POST", "PUT", "DELETE"]

# HTTP status codes
HTTP_STATUS_CODES: List[int] = [200, 201, 400, 404, 500]


class MetricInstruments:
    """Container for metric instruments."""
    
    def __init__(self, meter: metrics.Meter):
        """
        Initialize metric instruments.
        
        Args:
            meter: OpenTelemetry Meter instance.
        """
        self.requests_counter = meter.create_counter(
            name="demo_requests_total",
            description="Total number of demo requests",
            unit="1",
        )
        
        self.active_connections = meter.create_up_down_counter(
            name="demo_active_connections",
            description="Number of active connections",
            unit="1",
        )
        
        self.request_duration = meter.create_histogram(
            name="demo_request_duration_ms",
            description="Request duration in milliseconds",
            unit="ms",
        )
        
        # Observable gauges with callbacks
        self._cpu_value = random.uniform(10, 90)
        self._memory_value = random.uniform(100, 500)
        
        self.cpu_usage = meter.create_observable_gauge(
            name="demo_cpu_usage_percent",
            callbacks=[self._cpu_callback],
            description="CPU usage percentage",
            unit="%",
        )
        
        self.memory_usage = meter.create_observable_gauge(
            name="demo_memory_usage_mb",
            callbacks=[self._memory_callback],
            description="Memory usage in MB",
            unit="MB",
        )
    
    def _cpu_callback(self, options) -> List[metrics.Observation]:
        """Callback for CPU gauge."""
        self._cpu_value = random.uniform(10, 90)
        return [metrics.Observation(self._cpu_value, {"host": "demo-host"})]
    
    def _memory_callback(self, options) -> List[metrics.Observation]:
        """Callback for memory gauge."""
        self._memory_value = random.uniform(100, 500)
        return [metrics.Observation(self._memory_value, {"host": "demo-host"})]


def simulate_trace_operation(
    tracer: trace.Tracer,
    logger: logging.Logger,
    operation: str = None,
    simulate_delay: bool = True,
) -> Dict[str, Any]:
    """
    Simulate a traced operation with parent and child spans.
    
    Args:
        tracer: OpenTelemetry Tracer instance.
        logger: Python Logger instance.
        operation: Operation type (random if None).
        simulate_delay: Whether to simulate processing delays.
        
    Returns:
        Dictionary with operation details.
    """
    if operation is None:
        operation = random.choice(OPERATION_TYPES)
    
    result = {
        "operation": operation,
        "success": True,
        "error": None,
        "duration_ms": 0,
    }
    
    start_time = time.time()
    
    # Parent span
    with tracer.start_as_current_span(
        f"demo_{operation}",
        attributes={
            "operation.type": operation,
            "demo.timestamp": datetime.utcnow().isoformat(),
        }
    ) as parent_span:
        logger.info(f"Starting {operation} operation")
        
        if simulate_delay:
            time.sleep(random.uniform(0.01, 0.05))
        
        # Child span for sub-operation
        with tracer.start_as_current_span(
            f"demo_{operation}_processing",
            attributes={"processing.stage": "main"}
        ) as child_span:
            if simulate_delay:
                time.sleep(random.uniform(0.005, 0.02))
            
            # Sometimes add events
            if random.random() > 0.5:
                child_span.add_event(
                    "processing_checkpoint",
                    attributes={"checkpoint": "validation_complete"}
                )
            
            # Sometimes simulate an error (10% chance)
            if random.random() > 0.9:
                child_span.set_status(Status(StatusCode.ERROR, "Simulated error"))
                logger.error(f"Error in {operation}: Simulated failure")
                result["success"] = False
                result["error"] = "Simulated error"
            else:
                child_span.set_status(Status(StatusCode.OK))
        
        duration_ms = (time.time() - start_time) * 1000
        result["duration_ms"] = duration_ms
        
        parent_span.set_attribute("operation.success", result["success"])
        parent_span.set_attribute("operation.duration_ms", duration_ms)
        
        logger.info(f"Completed {operation} operation in {duration_ms:.2f}ms")
    
    return result


def update_metrics(
    instruments: MetricInstruments,
    logger: logging.Logger,
) -> Dict[str, Any]:
    """
    Update metric values with demo data.
    
    Args:
        instruments: MetricInstruments instance.
        logger: Python Logger instance.
        
    Returns:
        Dictionary with update details.
    """
    result = {
        "requests_added": 0,
        "connection_change": 0,
        "durations_recorded": 0,
    }
    
    # Increment request counter
    requests_count = random.randint(1, 10)
    instruments.requests_counter.add(
        requests_count,
        attributes={
            "endpoint": random.choice(API_ENDPOINTS),
            "method": random.choice(HTTP_METHODS),
            "status_code": random.choice(HTTP_STATUS_CODES),
        }
    )
    result["requests_added"] = requests_count
    
    # Update active connections
    connection_change = random.randint(-5, 5)
    instruments.active_connections.add(
        connection_change,
        attributes={"pool": "main"}
    )
    result["connection_change"] = connection_change
    
    # Record request durations
    duration_count = random.randint(3, 8)
    for _ in range(duration_count):
        instruments.request_duration.record(
            random.uniform(10, 500),
            attributes={
                "endpoint": random.choice(API_ENDPOINTS),
                "status": random.choice(["success", "error"]),
            }
        )
    result["durations_recorded"] = duration_count
    
    logger.info(
        f"Recorded {requests_count} requests, "
        f"connection change: {connection_change}, "
        f"durations: {duration_count}"
    )
    
    return result


# Log scenarios for demo
LOG_SCENARIOS: List[Tuple[int, str, Dict[str, Any]]] = [
    (logging.INFO, "Processing batch job", lambda: {"batch_id": random.randint(1000, 9999)}),
    (logging.INFO, "Cache hit for user data", lambda: {"cache_key": f"user_{random.randint(1, 100)}"}),
    (logging.WARNING, "High memory usage detected", lambda: {"usage_percent": round(random.uniform(70, 95), 2)}),
    (logging.INFO, "Database connection pool status", lambda: {"active": random.randint(5, 20), "idle": random.randint(0, 10)}),
    (logging.INFO, "External API call completed", lambda: {"api": "payment_gateway", "latency_ms": round(random.uniform(50, 300), 2)}),
    (logging.ERROR, "Failed to process message", lambda: {"queue": "orders", "error": "timeout"}),
    (logging.INFO, "Scheduled task executed", lambda: {"task": "cleanup", "records_processed": random.randint(10, 100)}),
]


def generate_demo_logs(
    logger: logging.Logger,
    count: int = None,
) -> int:
    """
    Generate various log messages for demo.
    
    Args:
        logger: Python Logger instance.
        count: Number of logs to generate (random 3-5 if None).
        
    Returns:
        Number of logs generated.
    """
    if count is None:
        count = random.randint(3, 5)
    
    for _ in range(count):
        level, message, extra_fn = random.choice(LOG_SCENARIOS)
        extra = extra_fn()
        logger.log(level, f"{message} - {extra}")
    
    return count
