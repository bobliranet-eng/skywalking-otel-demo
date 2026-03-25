# OpenTelemetry to Apache SkyWalking Demo

This demo shows how to send **traces**, **metrics**, and **logs** from a Python application to **Apache SkyWalking** using **OpenTelemetry (OTLP) over gRPC**.

## Architecture

```
┌─────────────────────┐      gRPC (OTLP)      ┌─────────────────────┐
│                     │  ──────────────────►  │                     │
│  Python OTEL Demo   │      Port 11800       │  SkyWalking OAP     │
│  (Traces/Metrics/   │                       │  Server             │
│   Logs)             │                       │                     │
└─────────────────────┘                       └──────────┬──────────┘
                                                         │
                                                         │
                                              ┌──────────▼──────────┐
                                              │                     │
                                              │    BanyanDB         │
                                              │    (Storage)        │
                                              │                     │
                                              └─────────────────────┘
                                                         │
                                              ┌──────────▼──────────┐
                                              │                     │
                                              │  SkyWalking UI      │
                                              │  http://localhost:8080
                                              │                     │
                                              └─────────────────────┘
```

## Quick Start

### 1. Start the entire stack

```bash
docker-compose up -d
```

### 2. Check services are healthy

```bash
docker-compose ps
```

Wait until all services show "healthy" status (may take 1-2 minutes for SkyWalking OAP to fully start).

### 3. View SkyWalking UI

Open your browser to: **http://localhost:8080**

### 4. View Python demo logs

```bash
docker-compose logs -f otel-python-demo
```

## Services & Ports

| Service | Port | Description |
|---------|------|-------------|
| SkyWalking UI | 8080 | Web dashboard |
| SkyWalking OAP (gRPC) | 11800 | OTLP gRPC receiver for traces/metrics/logs |
| SkyWalking OAP (HTTP) | 12800 | REST API & GraphQL |
| BanyanDB | 17912 | Storage gRPC port |
| BanyanDB | 17913 | Storage HTTP port |

## What the Demo Does

Every **60 seconds** (configurable), the Python application:

1. **📍 Traces**: Creates parent-child spans simulating operations like:
   - HTTP requests
   - Database queries
   - Cache lookups
   - API calls

2. **📈 Metrics**: Records various metric types:
   - `demo_requests_total` (Counter)
   - `demo_active_connections` (UpDownCounter)
   - `demo_request_duration_ms` (Histogram)
   - `demo_cpu_usage_percent` (Gauge)
   - `demo_memory_usage_mb` (Gauge)

3. **📝 Logs**: Generates log entries at various levels (INFO, WARNING, ERROR)

## Configuration

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `OTEL_EXPORTER_OTLP_ENDPOINT` | `http://localhost:11800` | SkyWalking OAP gRPC endpoint |
| `OTEL_SERVICE_NAME` | `python-otel-demo` | Service name shown in SkyWalking |
| `OTEL_SERVICE_INSTANCE` | `demo-instance-1` | Instance identifier |
| `SEND_INTERVAL_SECONDS` | `60` | Interval between telemetry batches |

### SkyWalking OAP Configuration

The OAP server is configured with these OTEL handlers enabled:
- `otlp-traces` - For receiving traces
- `otlp-metrics` - For receiving metrics
- `otlp-logs` - For receiving logs

## Python Code Structure

```
app/
├── __init__.py
└── main.py          # Main application with OTEL setup
```

### Key Components in main.py

1. **Resource Creation**: Sets service attributes required by SkyWalking
2. **Trace Setup**: Configures `TracerProvider` with `OTLPSpanExporter`
3. **Metrics Setup**: Configures `MeterProvider` with `OTLPMetricExporter`
4. **Logs Setup**: Configures `LoggerProvider` with `OTLPLogExporter`

## Using This as a Template

### For Your Own Python App

```python
from opentelemetry import trace, metrics
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource, SERVICE_NAME
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter

# Create resource
resource = Resource.create({
    SERVICE_NAME: "your-service-name",
    "service.instance": "instance-1",
    "service.layer": "GENERAL",  # Required for SkyWalking
})

# Setup tracing
trace_exporter = OTLPSpanExporter(
    endpoint="http://skywalking-oap:11800",
    insecure=True,
)
trace_provider = TracerProvider(resource=resource)
trace_provider.add_span_processor(BatchSpanProcessor(trace_exporter))
trace.set_tracer_provider(trace_provider)

# Get tracer
tracer = trace.get_tracer(__name__)

# Use tracer
with tracer.start_as_current_span("my-operation") as span:
    span.set_attribute("key", "value")
    # your code here
```

## Troubleshooting

### Check OAP Server Status

```bash
curl http://localhost:12800/internal/l7check
```

### View OAP Logs

```bash
docker-compose logs skywalking-oap
```

### Verify OTEL Receivers Are Enabled

Look for this line in OAP logs:
```
receiver-otel enabledHandlers: otlp-metrics,otlp-logs,otlp-traces
```

### No Data in SkyWalking UI?

1. Wait 2-3 minutes for data to appear
2. Make sure the Python demo is running: `docker-compose logs otel-python-demo`
3. Check that OAP is healthy: `docker-compose ps`
4. In UI, select the correct time range (last 15 minutes)

## Cleanup

```bash
docker-compose down -v
```

## Development

### Install Dev Dependencies

```bash
pip install -r requirements-dev.txt
# or
make install-dev
```

### Run Tests

```bash
# Run all tests
make test

# Run with coverage
make test-cov
```

### Code Quality

```bash
# Format code
make format

# Run linters
make lint
```

### Project Structure

```
skywalking-otel-demo/
├── app/
│   ├── __init__.py
│   ├── config.py          # Configuration dataclass
│   ├── telemetry.py        # OTEL setup functions
│   ├── generators.py       # Demo data generators
│   └── main.py             # Application entry point
├── tests/
│   ├── test_config.py      # Config tests
│   ├── test_generators.py  # Generator tests
│   └── test_telemetry.py   # Telemetry setup tests
├── templates/
│   ├── go/                 # Go OTEL template
│   └── python/             # Standalone Python template
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
└── Makefile
```

## References

- [Apache SkyWalking Docs](https://skywalking.apache.org/docs/)
- [OpenTelemetry Python](https://opentelemetry.io/docs/languages/python/)
- [OTLP Specification](https://opentelemetry.io/docs/specs/otlp/)
