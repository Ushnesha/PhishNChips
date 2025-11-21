# PhishNChips Quick Reference

## Essential Commands

```bash
# Start everything
make quick-start

# Start services only
make start

# Stop services
make stop

# View logs
make logs

# Check status
make status

# Clean everything
make clean
```

## Services URLs

| Service | URL | Purpose |
|---------|-----|---------|
| Kibana | http://localhost:5601 | Dashboards & Visualization |
| API Docs | http://localhost:8000/docs | Interactive API Documentation |
| API Health | http://localhost:8000 | Health Check |
| Elasticsearch US | http://localhost:9200 | ES Node 1 |
| Elasticsearch EU | http://localhost:9201 | ES Node 2 |
| Elasticsearch Asia | http://localhost:9202 | ES Node 3 |

## API Quick Examples

### Submit a Phishing Report

```bash
curl -X POST http://localhost:8000/report \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://suspicious-site.tk",
    "risk_score": 0.85,
    "region": "US"
  }'
```

### Query Recent Threats

```bash
# All regions
curl "http://localhost:8000/threats?limit=10"

# Specific region with risk filter
curl "http://localhost:8000/threats?region=US&min_risk_score=0.7"

# High-risk threats from last hour
curl "http://localhost:8000/threats?min_risk_score=0.8&hours=1"
```

### Get Regional Hotspots

```bash
curl "http://localhost:8000/hotspots"
```

### Check Cluster Health

```bash
curl "http://localhost:8000/cluster/health" | python3 -m json.tool
```

## Data Generation

```bash
# Generate 1,000 reports (balanced across regions)
python3 scripts/generate_data.py --count 1000 --send --balanced

# Generate 10,000 reports for US region
python3 scripts/generate_data.py --count 10000 --region US --send

# Generate without sending (save to file)
python3 scripts/generate_data.py --count 1000 --output data.json

# With delay between requests
python3 scripts/generate_data.py --count 500 --send --delay 0.01
```

## Testing

### Fault Tolerance

```bash
# Full test suite (all nodes)
make test-fault

# Test specific node
python3 scripts/test_fault_tolerance.py --node es-us-east

# Baseline performance only
python3 scripts/test_fault_tolerance.py --baseline-only
```

### Scalability

```bash
# Run scalability tests
make test-scale

# With custom request count
python3 scripts/test_scalability.py --requests 1000
```

## Elasticsearch Direct Queries

### Cluster Health

```bash
# Overall health
curl http://localhost:9200/_cluster/health?pretty

# Detailed node info
curl http://localhost:9200/_nodes/stats?pretty

# Shard allocation
curl http://localhost:9200/_cat/shards?v
```

### Index Operations

```bash
# List all indices
curl http://localhost:9200/_cat/indices/phish-*?v

# Get index stats
curl http://localhost:9200/phish-*/_stats?pretty

# Count documents
curl http://localhost:9200/phish-us/_count?pretty

# Search phish-us index
curl -X POST http://localhost:9200/phish-us/_search?pretty \
  -H "Content-Type: application/json" \
  -d '{
    "query": {
      "range": {
        "risk_score": { "gte": 0.8 }
      }
    },
    "size": 5
  }'
```

### Aggregations

```bash
# Threats by region
curl -X POST http://localhost:9200/phish-*/_search?pretty \
  -H "Content-Type: application/json" \
  -d '{
    "size": 0,
    "aggs": {
      "by_region": {
        "terms": { "field": "region" }
      }
    }
  }'

# Average risk score by region
curl -X POST http://localhost:9200/phish-*/_search?pretty \
  -H "Content-Type: application/json" \
  -d '{
    "size": 0,
    "aggs": {
      "regions": {
        "terms": { "field": "region" },
        "aggs": {
          "avg_risk": { "avg": { "field": "risk_score" } }
        }
      }
    }
  }'
```

## Browser Extension

### Installation

```bash
# Generate icons
make icons

# Then in Chrome:
# 1. chrome://extensions/
# 2. Enable Developer mode
# 3. Load unpacked → select browser-extension/
```

### Testing

1. Visit any website
2. Click PhishNChips icon
3. View risk analysis
4. Click "Report Threat" to submit manually

## Troubleshooting Quick Fixes

### Services Won't Start

```bash
# Check Docker
docker --version
docker-compose --version

# Check ports (should be free)
lsof -i :9200
lsof -i :5601
lsof -i :8000

# Restart Docker
# Mac: Docker Desktop → Restart
# Linux: sudo systemctl restart docker
```

### Elasticsearch Yellow/Red Status

```bash
# Wait a few minutes for initialization
sleep 60

# Check cluster health
curl http://localhost:9200/_cluster/health?pretty

# If still yellow after 5 minutes, check logs
docker-compose logs elasticsearch-us
```

### API Connection Errors

```bash
# Check if Elasticsearch is ready
curl http://localhost:9200

# Restart API service
docker-compose restart api-service

# Check API logs
docker-compose logs api-service
```

### Low Performance

```bash
# Check resource usage
docker stats

# Increase Docker memory
# Docker Desktop → Settings → Resources → Memory → 8GB+

# Reduce JVM heap if low on memory
# Edit docker-compose.yml: ES_JAVA_OPTS=-Xms256m -Xmx256m
```

### Clear All Data

```bash
# Stop and remove everything
make clean

# Or manually
docker-compose down -v
rm -rf es-*-data/

# Start fresh
make quick-start
```

## Performance Tuning

### For Low-Memory Systems (8GB RAM)

Edit `docker-compose.yml`:
```yaml
ES_JAVA_OPTS=-Xms256m -Xmx256m  # Reduce heap
number_of_replicas: 1            # Reduce replicas
```

### For High-Performance Testing

```yaml
ES_JAVA_OPTS=-Xms2g -Xmx2g      # Increase heap
number_of_shards: 4              # More shards
number_of_replicas: 2            # More replicas
```

## Common Workflows

### Initial Setup and Testing

```bash
make quick-start              # Start everything
make status                   # Verify cluster
make test-fault               # Run tests
```

### Daily Development

```bash
make start                    # Start services
make logs                     # Monitor logs
# ... do development ...
make stop                     # Stop when done
```

### Resetting Data

```bash
# Delete all data
curl -X DELETE http://localhost:9200/phish-*

# Recreate indices
python3 scripts/setup_elasticsearch.py

# Load fresh data
python3 scripts/generate_data.py --count 1000 --send --balanced
```

### Adding More Nodes

1. Edit `docker-compose.yml`
2. Add new service (copy existing node)
3. Update `discovery.seed_hosts`
4. Update `cluster.initial_master_nodes`
5. Restart: `make restart`

## File Locations

| Item | Path |
|------|------|
| Logs | `docker-compose logs` |
| Data | ES: volumes, API: container |
| Config | `config/` directory |
| Scripts | `scripts/` directory |
| Extension | `browser-extension/` |
| API Code | `backend/` |

## Useful Kibana Queries

Once in Kibana (http://localhost:5601):

1. **Create Index Pattern**: 
   - Management → Index Patterns → Create
   - Pattern: `phish-*`
   - Time field: `timestamp`

2. **Discover**: View all phishing reports
   - Analytics → Discover
   - Filter: `risk_score >= 0.8`

3. **Visualize**: Create charts
   - Analytics → Visualize
   - New visualization → Select type

4. **Dashboard**: Overview
   - Analytics → Dashboard
   - Import from `config/kibana_dashboards.ndjson`

## Getting Help

1. Check logs: `make logs`
2. Review [SETUP.md](SETUP.md) for detailed instructions
3. Review [ARCHITECTURE.md](ARCHITECTURE.md) for design details
4. Check cluster health: `make status`
5. Review [DEPLOYMENT.md](DEPLOYMENT.md) for production issues

## Key Files to Edit

| Purpose | File | Description |
|---------|------|-------------|
| API Logic | `backend/main.py` | Main API endpoints |
| Detection Logic | `browser-extension/background.js` | Phishing detection heuristics |
| Cluster Config | `docker-compose.yml` | Node configuration |
| Index Template | `config/elasticsearch_template.json` | Index settings |
| Data Generation | `scripts/generate_data.py` | Synthetic data patterns |

## Environment Variables

```bash
# Elasticsearch
ELASTICSEARCH_HOSTS=http://localhost:9200,http://localhost:9201,http://localhost:9202

# API
API_PORT=8000
DEFAULT_REGION=US

# Performance
ES_JAVA_OPTS=-Xms512m -Xmx512m
```

## Keyboard Shortcuts

In Kibana:
- `/` - Search
- `?` - Help
- `Ctrl+/` - Focus search bar

## Next Steps

1. ✅ Start cluster: `make quick-start`
2. ✅ Verify: Open http://localhost:5601
3. ✅ Explore API: http://localhost:8000/docs
4. ✅ Run tests: `make test-fault`
5. ✅ Install extension: `make icons` then load in Chrome
6. ✅ Read docs: [SETUP.md](SETUP.md), [ARCHITECTURE.md](ARCHITECTURE.md)

---

For more details, see the full documentation:
- **[SETUP.md](SETUP.md)** - Complete setup guide
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System architecture
- **[DEPLOYMENT.md](DEPLOYMENT.md)** - Production deployment

