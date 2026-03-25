#!/usr/bin/env python3
"""
OpenTelemetry Demo Application for Apache SkyWalking

This application demonstrates sending OTEL data (traces, metrics, logs) 
to Apache SkyWalking via gRPC every 1 minute.

Usage:
    python -m app.main

Environment Variables:
    OTEL_EXPORTER_OTLP_ENDPOINT: SkyWalking OAP endpoint (default: http://localhost:11800)
    OTEL_SERVICE_NAME: Service name (default: python-otel-demo)
    OTEL_SERVICE_INSTANCE: Instance ID (default: demo-instance-1)
    SEND_INTERVAL_SECONDS: Interval between data generation (default: 60)
"""

import random
import signal
import sys
import time
from datetime import datetime
from typing import Optional

from .config import OTELConfig
from .telemetry import setup_telemetry, shutdown_telemetry, TelemetryComponents
from .generators import (
    MetricInstruments,
    simulate_trace_operation,
    update_metrics,
    generate_demo_logs,
)


# Global for graceful shutdown
_shutdown_requested = False


def signal_handler(signum: int, frame) -> None:
    """Handle shutdown signals gracefully."""
    global _shutdown_requested
    _shutdown_requested = True
    print("\n⚠️  Shutdown signal received, finishing current iteration...")


def print_banner(config: OTELConfig) -> None:
    """Print application banner."""
    print(f"""
╔══════════════════════════════════════════════════════════════════╗
║     OpenTelemetry Demo for Apache SkyWalking                     ║
║                                                                  ║
║  Endpoint: {config.endpoint:<52} ║
║  Service:  {config.service_name:<52} ║
║  Instance: {config.service_instance:<52} ║
║  Interval: {config.send_interval_seconds} seconds{' ' * 47}║
╚══════════════════════════════════════════════════════════════════╝
    """)


def run_iteration(
    iteration: int,
    components: TelemetryComponents,
    instruments: MetricInstruments,
) -> dict:
    """
    Run a single telemetry generation iteration.
    
    Args:
        iteration: Current iteration number.
        components: Telemetry components.
        instruments: Metric instruments.
        
    Returns:
        Dictionary with iteration results.
    """
    timestamp = datetime.utcnow().isoformat()
    results = {
        "iteration": iteration,
        "timestamp": timestamp,
        "traces": [],
        "metrics": None,
        "logs_count": 0,
    }
    
    print(f"\n{'='*60}")
    print(f"📊 Iteration {iteration} at {timestamp}")
    print(f"{'='*60}")
    
    # Generate traces (2-5 operations)
    print("\n📍 Generating traces...")
    trace_count = random.randint(2, 5)
    for _ in range(trace_count):
        trace_result = simulate_trace_operation(
            components.tracer,
            components.logger,
        )
        results["traces"].append(trace_result)
    
    # Update metrics
    print("\n📈 Updating metrics...")
    results["metrics"] = update_metrics(instruments, components.logger)
    
    # Generate logs
    print("\n📝 Generating logs...")
    results["logs_count"] = generate_demo_logs(components.logger)
    
    print(f"\n✅ Completed iteration {iteration}")
    print(f"   - Traces: {len(results['traces'])}")
    print(f"   - Requests recorded: {results['metrics']['requests_added']}")
    print(f"   - Logs generated: {results['logs_count']}")
    
    return results


def main() -> int:
    """
    Main application entry point.
    
    Returns:
        Exit code (0 for success, 1 for error).
    """
    global _shutdown_requested
    
    # Setup signal handlers for graceful shutdown
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Load configuration
    config = OTELConfig.from_env()
    
    try:
        config.validate()
    except ValueError as e:
        print(f"❌ Configuration error: {e}")
        return 1
    
    print_banner(config)
    
    # Initialize telemetry
    components: Optional[TelemetryComponents] = None
    try:
        print("Initializing telemetry...")
        components = setup_telemetry(config)
        print(f"✓ Created OTEL resource for service: {config.service_name}")
        print("✓ Tracing configured with gRPC exporter")
        print("✓ Metrics configured with gRPC exporter")
        print("✓ Logging configured with gRPC exporter")
        
        # Create metric instruments
        instruments = MetricInstruments(components.meter)
        print("✓ Metric instruments created")
        
        print(f"\n🚀 Starting telemetry generation loop (every {config.send_interval_seconds}s)...")
        print("   Press Ctrl+C to stop\n")
        
        iteration = 0
        while not _shutdown_requested:
            iteration += 1
            
            try:
                run_iteration(iteration, components, instruments)
            except Exception as e:
                print(f"\n❌ Error in iteration {iteration}: {e}")
                components.logger.exception("Error in telemetry generation")
            
            if not _shutdown_requested:
                print(f"\n⏳ Waiting {config.send_interval_seconds} seconds until next iteration...")
                
                # Sleep in small increments to allow for graceful shutdown
                for _ in range(config.send_interval_seconds * 10):
                    if _shutdown_requested:
                        break
                    time.sleep(0.1)
        
        print("\n👋 Shutting down gracefully...")
        return 0
        
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        return 1
        
    finally:
        if components:
            print("Flushing telemetry data...")
            shutdown_telemetry(components)
            print("✓ Telemetry shutdown complete")


if __name__ == "__main__":
    sys.exit(main())
