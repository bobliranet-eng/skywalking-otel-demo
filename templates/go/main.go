// OpenTelemetry gRPC Template for Apache SkyWalking
// This template demonstrates sending traces, metrics, and logs to SkyWalking via OTLP/gRPC

package main

import (
	"context"
	"fmt"
	"log"
	"math/rand"
	"os"
	"time"

	"go.opentelemetry.io/otel"
	"go.opentelemetry.io/otel/attribute"
	"go.opentelemetry.io/otel/codes"
	"go.opentelemetry.io/otel/exporters/otlp/otlplog/otlploggrpc"
	"go.opentelemetry.io/otel/exporters/otlp/otlpmetric/otlpmetricgrpc"
	"go.opentelemetry.io/otel/exporters/otlp/otlptrace/otlptracegrpc"
	"go.opentelemetry.io/otel/log/global"
	"go.opentelemetry.io/otel/metric"
	sdklog "go.opentelemetry.io/otel/sdk/log"
	sdkmetric "go.opentelemetry.io/otel/sdk/metric"
	"go.opentelemetry.io/otel/sdk/resource"
	sdktrace "go.opentelemetry.io/otel/sdk/trace"
	semconv "go.opentelemetry.io/otel/semconv/v1.26.0"
	"go.opentelemetry.io/otel/trace"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
)

// Config holds application configuration
type Config struct {
	OTLPEndpoint    string
	ServiceName     string
	ServiceInstance string
	SendInterval    time.Duration
}

func getConfig() Config {
	endpoint := os.Getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
	if endpoint == "" {
		endpoint = "localhost:11800"
	}

	serviceName := os.Getenv("OTEL_SERVICE_NAME")
	if serviceName == "" {
		serviceName = "go-otel-demo"
	}

	serviceInstance := os.Getenv("OTEL_SERVICE_INSTANCE")
	if serviceInstance == "" {
		serviceInstance = "go-instance-1"
	}

	return Config{
		OTLPEndpoint:    endpoint,
		ServiceName:     serviceName,
		ServiceInstance: serviceInstance,
		SendInterval:    60 * time.Second,
	}
}

// createResource creates the OTEL resource with service attributes
func createResource(ctx context.Context, cfg Config) (*resource.Resource, error) {
	return resource.New(ctx,
		resource.WithAttributes(
			semconv.ServiceName(cfg.ServiceName),
			semconv.ServiceInstanceID(cfg.ServiceInstance),
			semconv.ServiceVersion("1.0.0"),
			attribute.String("service.layer", "GENERAL"), // Required by SkyWalking
			attribute.String("deployment.environment", "demo"),
		),
	)
}

// setupTracing configures the trace provider with OTLP gRPC exporter
func setupTracing(ctx context.Context, res *resource.Resource, cfg Config) (*sdktrace.TracerProvider, error) {
	// Create gRPC connection
	conn, err := grpc.NewClient(cfg.OTLPEndpoint,
		grpc.WithTransportCredentials(insecure.NewCredentials()),
	)
	if err != nil {
		return nil, fmt.Errorf("failed to create gRPC connection: %w", err)
	}

	// Create OTLP trace exporter
	exporter, err := otlptracegrpc.New(ctx, otlptracegrpc.WithGRPCConn(conn))
	if err != nil {
		return nil, fmt.Errorf("failed to create trace exporter: %w", err)
	}

	// Create TracerProvider
	tp := sdktrace.NewTracerProvider(
		sdktrace.WithResource(res),
		sdktrace.WithBatcher(exporter),
	)

	// Set global tracer provider
	otel.SetTracerProvider(tp)

	return tp, nil
}

// setupMetrics configures the meter provider with OTLP gRPC exporter
func setupMetrics(ctx context.Context, res *resource.Resource, cfg Config) (*sdkmetric.MeterProvider, error) {
	// Create gRPC connection
	conn, err := grpc.NewClient(cfg.OTLPEndpoint,
		grpc.WithTransportCredentials(insecure.NewCredentials()),
	)
	if err != nil {
		return nil, fmt.Errorf("failed to create gRPC connection: %w", err)
	}

	// Create OTLP metric exporter
	exporter, err := otlpmetricgrpc.New(ctx, otlpmetricgrpc.WithGRPCConn(conn))
	if err != nil {
		return nil, fmt.Errorf("failed to create metric exporter: %w", err)
	}

	// Create MeterProvider
	mp := sdkmetric.NewMeterProvider(
		sdkmetric.WithResource(res),
		sdkmetric.WithReader(sdkmetric.NewPeriodicReader(exporter, sdkmetric.WithInterval(30*time.Second))),
	)

	// Set global meter provider
	otel.SetMeterProvider(mp)

	return mp, nil
}

// setupLogging configures the logger provider with OTLP gRPC exporter
func setupLogging(ctx context.Context, res *resource.Resource, cfg Config) (*sdklog.LoggerProvider, error) {
	// Create gRPC connection
	conn, err := grpc.NewClient(cfg.OTLPEndpoint,
		grpc.WithTransportCredentials(insecure.NewCredentials()),
	)
	if err != nil {
		return nil, fmt.Errorf("failed to create gRPC connection: %w", err)
	}

	// Create OTLP log exporter
	exporter, err := otlploggrpc.New(ctx, otlploggrpc.WithGRPCConn(conn))
	if err != nil {
		return nil, fmt.Errorf("failed to create log exporter: %w", err)
	}

	// Create LoggerProvider
	lp := sdklog.NewLoggerProvider(
		sdklog.WithResource(res),
		sdklog.WithProcessor(sdklog.NewBatchProcessor(exporter)),
	)

	// Set global logger provider
	global.SetLoggerProvider(lp)

	return lp, nil
}

// DemoMetrics holds all metric instruments
type DemoMetrics struct {
	RequestsCounter    metric.Int64Counter
	ActiveConnections  metric.Int64UpDownCounter
	RequestDuration    metric.Float64Histogram
}

// createMetrics creates metric instruments
func createMetrics(meter metric.Meter) (*DemoMetrics, error) {
	requestsCounter, err := meter.Int64Counter(
		"demo_requests_total",
		metric.WithDescription("Total number of demo requests"),
		metric.WithUnit("1"),
	)
	if err != nil {
		return nil, err
	}

	activeConnections, err := meter.Int64UpDownCounter(
		"demo_active_connections",
		metric.WithDescription("Number of active connections"),
		metric.WithUnit("1"),
	)
	if err != nil {
		return nil, err
	}

	requestDuration, err := meter.Float64Histogram(
		"demo_request_duration_ms",
		metric.WithDescription("Request duration in milliseconds"),
		metric.WithUnit("ms"),
	)
	if err != nil {
		return nil, err
	}

	return &DemoMetrics{
		RequestsCounter:   requestsCounter,
		ActiveConnections: activeConnections,
		RequestDuration:   requestDuration,
	}, nil
}

// simulateTraceOperations creates sample trace data
func simulateTraceOperations(ctx context.Context, tracer trace.Tracer) {
	operations := []string{"http_request", "database_query", "cache_lookup", "api_call"}
	operation := operations[rand.Intn(len(operations))]

	// Create parent span
	ctx, parentSpan := tracer.Start(ctx, fmt.Sprintf("demo_%s", operation),
		trace.WithAttributes(
			attribute.String("operation.type", operation),
			attribute.String("demo.timestamp", time.Now().UTC().Format(time.RFC3339)),
		),
	)
	defer parentSpan.End()

	// Simulate work
	time.Sleep(time.Duration(rand.Intn(400)+100) * time.Millisecond)

	// Create child span
	_, childSpan := tracer.Start(ctx, fmt.Sprintf("demo_%s_processing", operation),
		trace.WithAttributes(
			attribute.String("processing.stage", "main"),
		),
	)

	time.Sleep(time.Duration(rand.Intn(150)+50) * time.Millisecond)

	// Sometimes add events
	if rand.Float64() > 0.5 {
		childSpan.AddEvent("processing_checkpoint",
			trace.WithAttributes(attribute.String("checkpoint", "validation_complete")),
		)
	}

	// Simulate occasional errors
	if rand.Float64() > 0.9 {
		childSpan.SetStatus(codes.Error, "Simulated error")
	} else {
		childSpan.SetStatus(codes.Ok, "")
	}

	childSpan.End()

	parentSpan.SetAttributes(
		attribute.Bool("operation.success", rand.Float64() > 0.1),
		attribute.Float64("operation.duration_ms", rand.Float64()*900+100),
	)

	log.Printf("Completed %s operation", operation)
}

// updateMetrics records metric values
func updateMetrics(ctx context.Context, metrics *DemoMetrics) {
	endpoints := []string{"/api/users", "/api/orders", "/api/products"}
	methods := []string{"GET", "POST", "PUT"}
	statuses := []int{200, 201, 400, 500}

	// Increment request counter
	metrics.RequestsCounter.Add(ctx, int64(rand.Intn(10)+1),
		metric.WithAttributes(
			attribute.String("endpoint", endpoints[rand.Intn(len(endpoints))]),
			attribute.String("method", methods[rand.Intn(len(methods))]),
			attribute.Int("status_code", statuses[rand.Intn(len(statuses))]),
		),
	)

	// Update active connections
	metrics.ActiveConnections.Add(ctx, int64(rand.Intn(11)-5),
		metric.WithAttributes(attribute.String("pool", "main")),
	)

	// Record request durations
	for i := 0; i < rand.Intn(5)+3; i++ {
		metrics.RequestDuration.Record(ctx, rand.Float64()*490+10,
			metric.WithAttributes(
				attribute.String("endpoint", endpoints[rand.Intn(len(endpoints))]),
			),
		)
	}

	log.Println("Updated metrics")
}

func main() {
	ctx := context.Background()
	cfg := getConfig()

	fmt.Printf(`
╔══════════════════════════════════════════════════════════════════╗
║     Go OpenTelemetry Demo for Apache SkyWalking                  ║
║                                                                  ║
║  Endpoint: %-40s        ║
║  Service:  %-40s        ║
╚══════════════════════════════════════════════════════════════════╝
`, cfg.OTLPEndpoint, cfg.ServiceName)

	// Create resource
	res, err := createResource(ctx, cfg)
	if err != nil {
		log.Fatalf("Failed to create resource: %v", err)
	}
	log.Println("✓ Created OTEL resource")

	// Setup tracing
	tp, err := setupTracing(ctx, res, cfg)
	if err != nil {
		log.Fatalf("Failed to setup tracing: %v", err)
	}
	defer tp.Shutdown(ctx)
	log.Println("✓ Tracing configured with gRPC exporter")

	// Setup metrics
	mp, err := setupMetrics(ctx, res, cfg)
	if err != nil {
		log.Fatalf("Failed to setup metrics: %v", err)
	}
	defer mp.Shutdown(ctx)
	log.Println("✓ Metrics configured with gRPC exporter")

	// Setup logging
	lp, err := setupLogging(ctx, res, cfg)
	if err != nil {
		log.Fatalf("Failed to setup logging: %v", err)
	}
	defer lp.Shutdown(ctx)
	log.Println("✓ Logging configured with gRPC exporter")

	// Create tracer and meter
	tracer := otel.Tracer("demo")
	meter := otel.Meter("demo")

	// Create metric instruments
	metrics, err := createMetrics(meter)
	if err != nil {
		log.Fatalf("Failed to create metrics: %v", err)
	}
	log.Println("✓ Metric instruments created")

	log.Printf("\n🚀 Starting telemetry generation loop (every %v)...\n", cfg.SendInterval)

	ticker := time.NewTicker(cfg.SendInterval)
	defer ticker.Stop()

	iteration := 0
	for {
		iteration++
		log.Printf("\n========== Iteration %d at %s ==========\n", iteration, time.Now().UTC().Format(time.RFC3339))

		// Generate traces
		log.Println("📍 Generating traces...")
		for i := 0; i < rand.Intn(3)+2; i++ {
			simulateTraceOperations(ctx, tracer)
		}

		// Update metrics
		log.Println("📈 Updating metrics...")
		updateMetrics(ctx, metrics)

		log.Printf("✅ Completed iteration %d\n", iteration)

		<-ticker.C
	}
}
