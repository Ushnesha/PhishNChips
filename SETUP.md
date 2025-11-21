# PhishNChips Setup Guide

This guide will walk you through setting up the PhishNChips distributed phishing intelligence platform.

## Prerequisites

- **Docker & Docker Compose**: Version 20.10 or higher
- **Python**: Version 3.11 or higher
- **Make**: Optional, for using Makefile commands
- **Chrome Browser**: For browser extension testing
- **System Resources**:
  - Minimum: 8GB RAM, 4 CPU cores
  - Recommended: 16GB RAM, 8 CPU cores
  - Disk Space: 10GB available

## Quick Start

For the fastest setup, use the Makefile:

```bash
# Clone or navigate to the project directory
cd Proj_app

# Start all services and load initial data
make quick-start

# Access the services:
# - Kibana Dashboard: http://localhost:5601
# - API Documentation: http://localhost:8000/docs
# - Elasticsearch: http://localhost:9200
```

That's it! Skip to [Accessing the System](#accessing-the-system) if this works.

## Manual Setup

If you prefer manual setup or don't have Make installed:

### Step 1: Install Python Dependencies

```bash
# Install backend dependencies
pip install -r backend/requirements.txt

# Install script dependencies
pip install -r scripts/requirements.txt
```

### Step 2: Start the Distributed Cluster

```bash
# Start Elasticsearch nodes, Kibana, and API service
docker-compose up -d

# Wait for services to be ready (about 30-60 seconds)
# You can monitor progress with:
docker-compose logs -f
```

### Step 3: Configure Elasticsearch

```bash
# Wait for Elasticsearch to be fully ready
sleep 30

# Setup indices and templates
python3 scripts/setup_elasticsearch.py
```

### Step 4: Generate Test Data

```bash
# Generate and load 1000 synthetic phishing reports
python3 scripts/generate_data.py --count 1000 --send --balanced

# For more data (e.g., 100,000 reports for performance testing):
python3 scripts/generate_data.py --count 100000 --send --balanced
```

### Step 5: Setup Browser Extension (Optional)

```bash
# Generate extension icons
python3 scripts/generate_icons.py

# Then in Chrome:
# 1. Navigate to chrome://extensions/
# 2. Enable "Developer mode"
# 3. Click "Load unpacked"
# 4. Select the browser-extension folder
```

## Accessing the System

### Kibana Dashboard

1. Open http://localhost:5601 in your browser
2. Wait for Kibana to initialize (first time takes 1-2 minutes)
3. Go to **Management** → **Stack Management** → **Index Patterns**
4. Create an index pattern: `phish-*` with time field `timestamp`
5. Navigate to **Analytics** → **Discover** to explore the data
6. Import dashboards from `config/kibana_dashboards.ndjson` (optional)

### API Documentation

1. Open http://localhost:8000/docs
2. Interactive API documentation with Swagger UI
3. Test endpoints directly from the browser

### Elasticsearch

- Main node: http://localhost:9200
- EU node: http://localhost:9201
- Asia node: http://localhost:9202

Check cluster health:
```bash
curl http://localhost:9200/_cluster/health?pretty
```

## Verifying Installation

### Check Cluster Status

```bash
# Using Make
make status

# Or manually
curl http://localhost:8000/cluster/health | python3 -m json.tool
```

Expected output:
```json
{
  "cluster_name": "phishnchips-cluster",
  "status": "green",
  "number_of_nodes": 3,
  "active_shards": 12,
  ...
}
```

### Check Data

```bash
# Get recent threats
curl "http://localhost:8000/threats?limit=5" | python3 -m json.tool

# Get regional hotspots
curl "http://localhost:8000/hotspots" | python3 -m json.tool
```

### Test Browser Extension

1. Install the extension (see Step 5 above)
2. Visit any website
3. Click the PhishNChips extension icon
4. You should see the current page analysis with risk score

## Running Tests

### Fault Tolerance Testing

Tests cluster behavior during node failures:

```bash
# Full test suite (tests each node failure)
make test-fault

# Or manually
python3 scripts/test_fault_tolerance.py

# Test specific node
python3 scripts/test_fault_tolerance.py --node es-us-east
```

### Scalability Testing

Tests performance and throughput:

```bash
# Run scalability tests
make test-scale

# Or manually
python3 scripts/test_scalability.py --requests 1000
```

## Common Operations

### View Logs

```bash
# All services
make logs

# Specific service
docker-compose logs -f elasticsearch-us
docker-compose logs -f api-service
```

### Restart Services

```bash
# Restart all
make restart

# Restart specific service
docker-compose restart api-service
```

### Generate More Data

```bash
# Generate 10,000 reports
python3 scripts/generate_data.py --count 10000 --send --balanced

# Generate data for specific region
python3 scripts/generate_data.py --count 1000 --region US --send

# Generate without sending (save to file)
python3 scripts/generate_data.py --count 1000 --output test_data.json
```

### Clean Up and Reset

```bash
# Stop services
make stop

# Complete cleanup (removes all data)
make clean

# Then start fresh
make quick-start
```

## Troubleshooting

### Elasticsearch Won't Start

**Problem**: Container starts but Elasticsearch doesn't respond

**Solution**:
```bash
# Check if you have enough memory
docker stats

# Increase Docker memory allocation to at least 8GB
# On Mac: Docker Desktop → Settings → Resources → Memory

# Try adjusting JVM heap size in docker-compose.yml:
# ES_JAVA_OPTS=-Xms256m -Xmx256m  # For low-memory systems
```

### "Cluster Status Yellow"

This is normal during initial startup or after node failure. Yellow means:
- All primary shards are allocated
- Some replica shards are not allocated yet

Wait 1-2 minutes and check again:
```bash
curl http://localhost:9200/_cluster/health?pretty
```

### API Returns Connection Errors

**Problem**: API can't connect to Elasticsearch

**Solution**:
```bash
# Check if Elasticsearch is ready
curl http://localhost:9200/_cluster/health

# If not ready, wait longer
# If still failing, check container logs
docker-compose logs elasticsearch-us
```

### Browser Extension Not Working

**Problem**: Extension shows errors

**Solutions**:
1. Make sure API is running: http://localhost:8000
2. Check browser console for CORS errors
3. Verify extension has necessary permissions
4. Reload the extension in chrome://extensions/

### Port Conflicts

**Problem**: Ports already in use

**Solution**: Edit `docker-compose.yml` to use different ports:
```yaml
ports:
  - "9200:9200"  # Change 9200 to another port like 9300
```

### Low Performance

**Problem**: Slow queries or ingestion

**Solutions**:
1. Increase replica shards after initial data load
2. Adjust refresh interval in index settings
3. Add more nodes to the cluster
4. Increase Docker resource allocation

## Performance Tuning

### For Development (Low Resources)

Edit `docker-compose.yml`:
```yaml
environment:
  - "ES_JAVA_OPTS=-Xms256m -Xmx256m"
  
settings:
  number_of_shards: 1
  number_of_replicas: 1
```

### For Testing (High Load)

```yaml
environment:
  - "ES_JAVA_OPTS=-Xms1g -Xmx1g"
  
settings:
  number_of_shards: 3
  number_of_replicas: 2
```

## Next Steps

1. **Explore Kibana Dashboards**: Create visualizations for your use case
2. **Run Performance Tests**: Use the testing scripts to measure performance
3. **Customize Detection**: Modify `browser-extension/background.js` to add custom heuristics
4. **Scale the Cluster**: Add a 4th node and measure improvements
5. **Implement ML Model**: Add actual phishing detection model (currently heuristic-based)

## Additional Resources

- **Elasticsearch Documentation**: https://www.elastic.co/guide/en/elasticsearch/reference/current/index.html
- **Kibana Documentation**: https://www.elastic.co/guide/en/kibana/current/index.html
- **FastAPI Documentation**: https://fastapi.tiangolo.com/

## Support

If you encounter issues:
1. Check the logs: `make logs`
2. Verify cluster health: `make status`
3. Review this troubleshooting guide
4. Check Docker container status: `docker-compose ps`

