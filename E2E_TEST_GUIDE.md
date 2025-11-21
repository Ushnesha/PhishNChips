# End-to-End Testing Guide with 1 Million Records

## 📋 Overview

This guide demonstrates the complete functionality of the PhishNChips distributed database system with ~1 million phishing reports. The testing covers:

1. **Data Partitioning**: Hash-based sharding across regional indices
2. **Replication**: Multi-replica fault tolerance
3. **Query Processing**: Distributed search and aggregation
4. **Fault Tolerance**: Node failure and recovery
5. **Performance Metrics**: Throughput, latency, and scalability

---

## 🚀 Quick Start (Automated Testing)

### Option 1: Run Complete Automated Test Suite

```bash
# Make sure Docker containers are running
docker-compose up -d

# Wait for cluster to be ready
sleep 30

# Run the complete end-to-end test suite
python3 scripts/e2e_test_1m.py --count 1000000

# This will automatically:
# - Check cluster health
# - Load 1M records
# - Test query performance
# - Test data distribution
# - Test fault tolerance
# - Generate comprehensive report
```

The automated suite will create a `test_evidence/` directory with:
- `e2e_test_report.json` - Complete test results
- `bulk_load_stats.json` - Data loading statistics
- Performance metrics and logs

---

## 📊 Manual Step-by-Step Testing

### Prerequisites

```bash
# Ensure all dependencies are installed
pip3 install -r scripts/requirements.txt

# Start the Docker environment
docker-compose up -d

# Verify cluster is healthy
curl "http://localhost:9200/_cluster/health?pretty"
```

---

## Phase 1: Data Loading (1 Million Records)

### Step 1: Bulk Load Data

```bash
# Load 1 million records using optimized bulk loader
python3 scripts/bulk_load_1m.py \
  --count 1000000 \
  --batch-size 2000 \
  --chunk-size 500 \
  --es-host localhost:9200 \
  --verify \
  --stats-file test_evidence/load_stats.json
```

**Expected Output:**
```
====================================================================
Starting bulk indexing of 1,000,000 records
Batch size: 2000, Chunk size: 500
====================================================================

Batch    1 | Indexed:    4,000 / 1,000,000 | Rate:  2,500 docs/sec | ...
Batch    2 | Indexed:    8,000 / 1,000,000 | Rate:  2,600 docs/sec | ...
...
Batch  250 | Indexed: 1,000,000 / 1,000,000 | Rate:  2,800 docs/sec | ...

====================================================================
Bulk Indexing Completed!
====================================================================
Total indexed:     1,000,000 documents
Total failed:      0 documents
Total time:        6.50 minutes (390 seconds)
Average rate:      2,564 docs/sec
Peak rate:         3,200 docs/sec
====================================================================
```

### Step 2: Verify Data Distribution

```bash
# Check document counts per index
curl "http://localhost:9200/_cat/indices/phish-*?v&h=index,docs.count,store.size"

# Expected output (approximately equal distribution):
# index         docs.count store.size
# phish-us      333,333    120mb
# phish-eu      333,333    120mb
# phish-asia    333,334    120mb
# phish-global  1,000,000  360mb
```

```bash
# Check shard distribution across nodes
curl "http://localhost:9200/_cat/shards/phish-*?v"
```

### Step 3: Verify Data Quality

```bash
# Get sample data
curl -X GET "http://localhost:9200/phish-us/_search?pretty" -H 'Content-Type: application/json' -d'
{
  "size": 3,
  "query": {
    "match_all": {}
  }
}'
```

---

## Phase 2: Query Performance Testing

### Step 1: Run Performance Monitor

```bash
# Monitor cluster during query testing
python3 scripts/performance_monitor.py \
  --es-host localhost:9200 \
  --duration 300 \
  --interval 30 \
  --output test_evidence/query_performance.json \
  --query-latency
```

### Step 2: Test Query Scenarios

#### Scenario 1: Simple Term Query
```bash
time curl -X GET "http://localhost:9200/phish-*/_search?pretty" -H 'Content-Type: application/json' -d'
{
  "size": 100,
  "query": {
    "term": {
      "region": "US"
    }
  }
}'
```

**Expected:** Query latency < 50ms

#### Scenario 2: High-Risk Phishing Filter
```bash
time curl -X GET "http://localhost:9200/phish-*/_search?pretty" -H 'Content-Type: application/json' -d'
{
  "size": 1000,
  "query": {
    "range": {
      "risk_score": {
        "gte": 0.8
      }
    }
  },
  "sort": [
    {"risk_score": "desc"}
  ]
}'
```

**Expected:** Query latency < 100ms

#### Scenario 3: Complex Aggregation (Risk Distribution by Region)
```bash
time curl -X GET "http://localhost:9200/phish-*/_search?pretty" -H 'Content-Type: application/json' -d'
{
  "size": 0,
  "aggs": {
    "by_region": {
      "terms": {
        "field": "region"
      },
      "aggs": {
        "risk_buckets": {
          "histogram": {
            "field": "risk_score",
            "interval": 0.1
          }
        },
        "avg_risk": {
          "avg": {
            "field": "risk_score"
          }
        },
        "max_risk": {
          "max": {
            "field": "risk_score"
          }
        }
      }
    }
  }
}'
```

**Expected:** Aggregation latency < 200ms

#### Scenario 4: Cross-Index Time Series Query
```bash
time curl -X GET "http://localhost:9200/phish-*/_search?pretty" -H 'Content-Type: application/json' -d'
{
  "size": 0,
  "query": {
    "bool": {
      "must": [
        {
          "range": {
            "risk_score": {
              "gte": 0.7
            }
          }
        }
      ]
    }
  },
  "aggs": {
    "over_time": {
      "date_histogram": {
        "field": "timestamp",
        "calendar_interval": "day"
      },
      "aggs": {
        "avg_risk": {
          "avg": {
            "field": "risk_score"
          }
        }
      }
    }
  }
}'
```

**Expected:** Aggregation latency < 300ms

---

## Phase 3: Fault Tolerance Testing

### Step 1: Baseline Performance

```bash
# Record initial cluster state
curl "http://localhost:9200/_cluster/health?pretty" > test_evidence/cluster_health_before.json

# Count documents
curl "http://localhost:9200/_cat/count/phish-*?v"
```

### Step 2: Simulate Node Failure

```bash
# Stop one Elasticsearch node
docker-compose stop elasticsearch-asia

# Wait for cluster to detect failure
sleep 10

# Check cluster health during failure
curl "http://localhost:9200/_cluster/health?pretty"
```

**Expected:**
- Cluster status: `yellow` (primary shards available, some replicas unavailable)
- Data remains accessible
- Queries still work (may be slower)

### Step 3: Verify Data Availability During Failure

```bash
# Test read operations
time curl "http://localhost:9200/phish-*/_count?pretty"

# Test write operations (via API)
curl -X POST "http://localhost:8000/report" -H 'Content-Type: application/json' -d'
{
  "url": "http://phishing-test.tk/urgent",
  "risk_score": 0.95,
  "region": "US",
  "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'",
  "reported_by": "fault-test"
}'
```

**Expected:**
- Reads succeed with slightly higher latency
- Writes succeed (written to available nodes)

### Step 4: Node Recovery

```bash
# Restart the failed node
docker-compose start elasticsearch-asia

# Monitor recovery
watch -n 5 'curl -s "http://localhost:9200/_cluster/health?pretty" | grep status'

# Wait for green status
# This may take 30-60 seconds

# Verify cluster recovered
curl "http://localhost:9200/_cluster/health?pretty" > test_evidence/cluster_health_after.json
```

**Expected:**
- Cluster status returns to `green`
- All nodes rejoined
- Shards automatically reallocated

### Step 5: Verify Data Integrity

```bash
# Count documents after recovery
curl "http://localhost:9200/_cat/count/phish-*?v"

# Compare with baseline
diff test_evidence/cluster_health_before.json test_evidence/cluster_health_after.json
```

**Expected:** No data loss

---

## Phase 4: Horizontal Scalability Testing

### Step 1: Add a New Node (Optional)

```yaml
# Add to docker-compose.yml:
elasticsearch-new:
  image: docker.elastic.co/elasticsearch/elasticsearch:8.11.0
  container_name: es-new-node
  environment:
    - node.name=es-new-node
    - cluster.name=phishnchips-cluster
    - discovery.seed_hosts=elasticsearch-us,elasticsearch-eu,elasticsearch-asia
    - "ES_JAVA_OPTS=-Xms512m -Xmx512m"
    - xpack.security.enabled=false
  networks:
    - phish-network
```

```bash
# Start the new node
docker-compose up -d elasticsearch-new

# Monitor shard rebalancing
watch -n 5 'curl -s "http://localhost:9200/_cat/shards/phish-*?v"'
```

### Step 2: Measure Scalability Impact

```bash
# Run performance test before scaling
python3 scripts/performance_monitor.py --snapshot --query-latency > test_evidence/perf_before_scale.txt

# Add node (as above)

# Run performance test after scaling
python3 scripts/performance_monitor.py --snapshot --query-latency > test_evidence/perf_after_scale.txt

# Compare results
diff test_evidence/perf_before_scale.txt test_evidence/perf_after_scale.txt
```

---

## Phase 5: Kibana Visualization Testing

### Step 1: Access Kibana Dashboard

1. Open browser: `http://localhost:5601`
2. Navigate to "Discover"
3. Select index pattern: `phish-*`

### Step 2: Create Visualizations

#### Visualization 1: Risk Score Distribution
- Type: Vertical Bar Chart
- X-axis: Histogram on `risk_score` (interval: 0.1)
- Y-axis: Count

#### Visualization 2: Regional Threat Map
- Type: Data Table
- Rows: Terms on `region`
- Metrics: 
  - Count
  - Avg `risk_score`
  - Max `risk_score`

#### Visualization 3: Time Series Analysis
- Type: Line Chart
- X-axis: Date Histogram on `timestamp` (interval: 1 day)
- Y-axis: Count
- Split Series: Terms on `region`

### Step 3: Test Dashboard Responsiveness

```bash
# Generate dashboard update latency test
python3 scripts/performance_monitor.py \
  --es-host localhost:9200 \
  --duration 60 \
  --interval 5 \
  --output test_evidence/dashboard_latency.json
```

- Manually refresh Kibana dashboard every 5 seconds
- Measure time from data ingestion to visualization update

**Expected:** Dashboard updates within 1-2 seconds

---

## 📈 Performance Metrics Collection

### Metric 1: Indexing Throughput

```bash
# Collected automatically during bulk load
cat test_evidence/load_stats.json | jq '.stats.average_rate_per_sec'
```

**Target:** > 1,000 docs/sec (single client), > 5,000 docs/sec (multiple clients)

### Metric 2: Query Latency

```bash
# Run query latency test
python3 scripts/performance_monitor.py --snapshot --query-latency
```

**Targets:**
- Simple queries (P50): < 50ms
- Simple queries (P95): < 100ms
- Aggregations (P50): < 200ms
- Aggregations (P95): < 500ms

### Metric 3: Cluster Recovery Time

```bash
# Measured during fault tolerance testing
# Time from node stop to cluster green status
```

**Target:** < 60 seconds

### Metric 4: Data Availability

```bash
# Percentage of successful operations during node failure
# Calculated from fault tolerance test logs
```

**Target:** > 99.5% uptime during single node failure

---

## 📸 Collecting Evidence

### Create Evidence Directory Structure

```bash
mkdir -p test_evidence/{screenshots,metrics,logs,configs}
```

### Automated Evidence Collection Script

```bash
#!/bin/bash
# save_evidence.sh

EVIDENCE_DIR="test_evidence"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Cluster health
curl "http://localhost:9200/_cluster/health?pretty" > $EVIDENCE_DIR/metrics/cluster_health_${TIMESTAMP}.json

# Node stats
curl "http://localhost:9200/_nodes/stats?pretty" > $EVIDENCE_DIR/metrics/node_stats_${TIMESTAMP}.json

# Index stats
curl "http://localhost:9200/phish-*/_stats?pretty" > $EVIDENCE_DIR/metrics/index_stats_${TIMESTAMP}.json

# Shard allocation
curl "http://localhost:9200/_cat/shards/phish-*?v" > $EVIDENCE_DIR/metrics/shards_${TIMESTAMP}.txt

# Document counts
curl "http://localhost:9200/_cat/count/phish-*?v" > $EVIDENCE_DIR/metrics/counts_${TIMESTAMP}.txt

# Container logs
docker-compose logs --tail=100 elasticsearch-us > $EVIDENCE_DIR/logs/es-us_${TIMESTAMP}.log
docker-compose logs --tail=100 elasticsearch-eu > $EVIDENCE_DIR/logs/es-eu_${TIMESTAMP}.log
docker-compose logs --tail=100 elasticsearch-asia > $EVIDENCE_DIR/logs/es-asia_${TIMESTAMP}.log

echo "Evidence collected in $EVIDENCE_DIR with timestamp ${TIMESTAMP}"
```

```bash
chmod +x save_evidence.sh
./save_evidence.sh
```

### Manual Screenshots to Collect

1. **Kibana Dashboard** - Full view showing all visualizations
2. **Cluster Health** - Kibana Monitoring showing green status
3. **Index Management** - Showing all phish-* indices with doc counts
4. **Shard Allocation** - Visual shard distribution across nodes
5. **Query Performance** - Dev Tools showing query execution times
6. **Aggregation Results** - Complex aggregation output
7. **Fault Tolerance** - Cluster status during and after node failure
8. **Data Distribution** - Pie chart of regional distribution

---

## 🎯 Expected Results Summary

| Metric | Expected Target | How to Verify |
|--------|----------------|---------------|
| **Indexing Throughput** | > 2,000 docs/sec | `test_evidence/load_stats.json` |
| **Query Latency (P50)** | < 50ms | Performance monitor output |
| **Query Latency (P95)** | < 100ms | Performance monitor output |
| **Aggregation Latency** | < 200ms | Manual query timing |
| **Cluster Recovery Time** | < 60 seconds | Fault tolerance test logs |
| **Data Availability** | > 99.5% | Successful queries during failure |
| **Shard Distribution** | Balanced across nodes | `_cat/shards` output |
| **Regional Distribution** | ~333k per region | Index counts |
| **Dashboard Update** | < 2 seconds | Manual observation |
| **Fault Recovery Integrity** | 0 documents lost | Document counts before/after |

---

## 🐛 Troubleshooting

### Issue 1: Slow Bulk Loading

```bash
# Increase batch size and chunk size
python3 scripts/bulk_load_1m.py --count 1000000 --batch-size 5000 --chunk-size 1000

# Check cluster bottlenecks
curl "http://localhost:9200/_nodes/stats/thread_pool?pretty"
```

### Issue 2: Query Timeouts

```bash
# Increase request timeout
curl -X GET "http://localhost:9200/phish-*/_search?timeout=60s" ...

# Check cluster load
curl "http://localhost:9200/_nodes/stats/indices?pretty"
```

### Issue 3: Yellow Cluster Status

```bash
# Check unassigned shards
curl "http://localhost:9200/_cat/shards?v" | grep UNASSIGNED

# Check allocation explanation
curl "http://localhost:9200/_cluster/allocation/explain?pretty"

# Possible fix: Reduce replica count temporarily
curl -X PUT "http://localhost:9200/phish-*/_settings" -H 'Content-Type: application/json' -d'
{
  "index": {
    "number_of_replicas": 1
  }
}'
```

### Issue 4: Out of Memory

```bash
# Check heap usage
curl "http://localhost:9200/_nodes/stats/jvm?pretty"

# Increase heap size in docker-compose.yml
# "ES_JAVA_OPTS=-Xms1g -Xmx1g"
```

---

## 📦 Deliverables Checklist

- [ ] `test_evidence/e2e_test_report.json` - Complete automated test results
- [ ] `test_evidence/bulk_load_stats.json` - Data loading performance
- [ ] `test_evidence/query_performance.json` - Query latency metrics
- [ ] `test_evidence/cluster_health_*.json` - Cluster health snapshots
- [ ] `test_evidence/screenshots/` - Kibana dashboard screenshots
- [ ] `test_evidence/metrics/` - All performance metrics
- [ ] `test_evidence/logs/` - Container logs during testing

---

## 🚀 Next Steps

1. **Run the automated test suite**: `python3 scripts/e2e_test_1m.py --count 1000000`
2. **Collect all evidence**: Run `./save_evidence.sh` periodically
3. **Document observations**: Note any unexpected behavior or performance issues
4. **Generate final report**: Compile all metrics into final documentation
5. **Optional**: Test with larger datasets (2M, 5M) for scalability analysis

---

## 📞 Support

For issues or questions:
- Check container logs: `docker-compose logs`
- Verify cluster health: `curl http://localhost:9200/_cluster/health?pretty`
- Review Elasticsearch logs in `test_evidence/logs/`

