#!/bin/bash
# Test connectivity to SkyWalking OAP server

echo "Testing SkyWalking OAP connectivity..."
echo "======================================="

# Test HTTP endpoint
echo -n "HTTP (12800): "
if curl -s -o /dev/null -w "%{http_code}" http://localhost:12800/internal/l7check | grep -q "200"; then
    echo "✅ OK"
else
    echo "❌ FAILED"
fi

# Test gRPC port is open
echo -n "gRPC (11800): "
if nc -z localhost 11800 2>/dev/null; then
    echo "✅ Port Open"
else
    echo "❌ Port Closed"
fi

# Check Docker containers
echo ""
echo "Docker Container Status:"
echo "========================"
docker-compose ps 2>/dev/null || echo "Docker Compose not running"

echo ""
echo "SkyWalking UI: http://localhost:8080"
