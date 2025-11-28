# Complete Metrics Measurement Guide

This guide provides step-by-step instructions to measure all performance and reliability metrics for the PhishNChips distributed phishing intelligence platform.

---

## Prerequisites

1. **Environment Setup:**
   ```bash
   # Ensure API is running
   curl http://localhost:8000/health
   
   # Ensure ES Cloud is accessible
   python3 scripts/test_cloud_connection.py
   ```

2. **Required Scripts:**
   - `scripts/performance_monitor.py`
   - `scripts/measure_horizontal_scalability.py`
   - `scripts/measure_replication_lag.py`
   - `scripts/measure_query_latency.py`
   - `scripts/fault_tolerance_demo_script.py`
   - `scripts/benchmark_throughput.py`

3. **Kibana Access:**
   - Ensure Kibana is accessible (ES Cloud Kibana URL)
   - Have a dashboard configured with real-time visualizations

---

## Metric 1: Cluster Recovery Time (RTO)

**Target:** < 30s (1 node failure), < 60s (2 nodes failure)

### Step 1: Baseline Measurement

```bash
# Get initial cluster state
curl "http://localhost:8000/cluster/health" | jq '.status'

# Record baseline timestamp
BASELINE_TIME=$(date +%s)
echo "Baseline time: $BASELINE_TIME"
```

### Step 2: Simulate Node Failure

```bash
# Run fault tolerance demo script
python3 PhishNChips/scripts/fault_tolerance_demo_script.py --api-url http://localhost:8000
```

**Or manually simulate using ES Cloud console:**
1. Go to ES Cloud console
2. Temporarily exclude a node from allocation:
   ```bash
   # Get node name
   curl -X GET "$ENDPOINT/_cat/nodes?v" -H "Authorization: ApiKey $API_KEY"
   
   # Exclude node (replace NODE_NAME)
   curl -X PUT "$ENDPOINT/_cluster/settings" \
     -H "Authorization: ApiKey $API_KEY" \
     -H "Content-Type: application/json" \
     -d '{
       "persistent": {
         "cluster.routing.allocation.exclude._name": "NODE_NAME"
       }
     }'
   ```

### Step 3: Monitor Recovery Time

```bash
# Create recovery monitoring script
cat > measure_recovery_time.sh << 'EOF'
#!/bin/bash
START_TIME=$(date +%s)
echo "Monitoring cluster recovery..."
echo "Start time: $(date)"

while true; do
  STATUS=$(curl -s "http://localhost:8000/cluster/health" | jq -r '.status')
  CURRENT_TIME=$(date +%s)
  ELAPSED=$((CURRENT_TIME - START_TIME))
  
  echo "[$ELAPSED s] Cluster status: $STATUS"
  
  if [ "$STATUS" = "green" ]; then
    echo "✓ Cluster recovered to GREEN in $ELAPSED seconds"
    break
  fi
  
  sleep 1
done
EOF

chmod +x measure_recovery_time.sh
./measure_recovery_time.sh
```

### Step 4: Restore Node

```bash
# Remove exclusion
curl -X PUT "$ENDPOINT/_cluster/settings" \
  -H "Authorization: ApiKey $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "persistent": {
      "cluster.routing.allocation.exclude._name": ""
    }
  }'
```

### Step 5: Record Results

```bash
# Recovery time is the elapsed time from failure to GREEN status
# Expected: < 30s for 1 node, < 60s for 2 nodes
```

**Evidence to Collect:**
- Screenshot of cluster health during failure
- Recovery time log
- Cluster health API responses

---

## Metric 2: Data Availability During Failure

**Target:** > 99.9% (1 node failure), > 95% (2 nodes failure)

**Definition:** Percentage of time data remains queryable during node failures. This validates DDS fault tolerance.

### Method 1: Using Automated Script (Recommended)

```bash
# Run comprehensive availability measurement
python3 scripts/measure_data_availability.py \
  --scenario all \
  --duration 300 \
  --query-interval 0.5 \
  --output data_availability_results.json

# Or test specific scenarios:
# 1-node failure only
python3 scripts/measure_data_availability.py \
  --scenario 1-node \
  --duration 300 \
  --output data_availability_1node.json

# 2-node failure only
python3 scripts/measure_data_availability.py \
  --scenario 2-node \
  --duration 300 \
  --output data_availability_2node.json

# For local Docker, specify node names:
python3 scripts/measure_data_availability.py \
  --scenario 1-node \
  --nodes es-us-east \
  --duration 300
```

**What the script does:**
1. Measures baseline availability (before failure)
2. Simulates node failure (1 or 2 nodes)
3. Continuously queries data during failure period
4. Calculates availability percentage
5. Restores nodes and verifies recovery
6. Generates detailed JSON report

**Expected Output:**
```
MEASURING DATA AVAILABILITY DURING 1-NODE FAILURE
================================================================================
[1] BASELINE MEASUREMENT (Before Failure)
  Baseline query 5/20: 5/5 successful
  ...
  Availability: 100.00%
  
[2] SIMULATING 1-NODE FAILURE
  Excluding 1 node(s) from allocation: instance-0000000000
  
[3] MEASURING AVAILABILITY DURING FAILURE
  Duration: 300 seconds
  [10s] Queries: 20, Success: 20, Failed: 0, Availability: 100.00%
  ...
  
[4] RESTORING NODES
  Restored node allocation
  
[5] VERIFYING RECOVERY
  Recovery Availability: 100.00%

RESULTS - 1-NODE FAILURE
================================================================================
Data Availability: 99.95%
Target: >99.9%
Target Met: ✓ YES
```

### Method 2: Manual Measurement

### Step 1: Baseline Query Test

```bash
# Count total documents before failure
BASELINE_COUNT=$(curl -s "http://localhost:8000/cluster/health" | jq '.documents')
echo "Baseline document count: $BASELINE_COUNT"
```

### Step 2: Simulate Failure and Test Queries

```bash
# Create availability test script
cat > test_data_availability.sh << 'EOF'
#!/bin/bash
TOTAL_REQUESTS=1000
SUCCESSFUL=0
FAILED=0

echo "Testing data availability during failure..."
echo "Sending $TOTAL_REQUESTS requests..."

for i in $(seq 1 $TOTAL_REQUESTS); do
  RESPONSE=$(curl -s -w "%{http_code}" "http://localhost:8000/search?size=10" -o /dev/null)
  
  if [ "$RESPONSE" = "200" ]; then
    SUCCESSFUL=$((SUCCESSFUL + 1))
  else
    FAILED=$((FAILED + 1))
  fi
  
  if [ $((i % 100)) -eq 0 ]; then
    echo "Progress: $i/$TOTAL_REQUESTS (Success: $SUCCESSFUL, Failed: $FAILED)"
  fi
  
  sleep 0.1
done

AVAILABILITY=$(echo "scale=2; $SUCCESSFUL * 100 / $TOTAL_REQUESTS" | bc)
echo "Data Availability: $AVAILABILITY%"
echo "Successful: $SUCCESSFUL / $TOTAL_REQUESTS"
echo "Failed: $FAILED / $TOTAL_REQUESTS"
EOF

chmod +x test_data_availability.sh
./test_data_availability.sh
```

### Step 3: Verify Data Integrity

```bash
# Check document count during failure
FAILURE_COUNT=$(curl -s "http://localhost:8000/cluster/health" | jq '.documents')
echo "Document count during failure: $FAILURE_COUNT"
echo "Data loss: $((BASELINE_COUNT - FAILURE_COUNT))"
```

### Step 4: Calculate Availability Percentage

```python
# Calculate availability
availability_percent = (successful_requests / total_requests) * 100
# Expected: > 99.9% for 1 node, > 95% for 2 nodes
```

**Evidence to Collect:**
- Query success rate log
- Document count comparison
- API response times during failure

---

## Metric 3: Efficiency of Shard Reallocation

**Target:** < 2 min per shard, < 50% CPU

### Step 1: Monitor Shard Reallocation

```bash
# Create shard monitoring script
cat > monitor_shard_reallocation.sh << 'EOF'
#!/bin/bash
echo "Monitoring shard reallocation..."

while true; do
  echo "=== $(date) ==="
  
  # Get shard allocation status
  curl -s "$ENDPOINT/_cat/shards/phish-*?v&h=index,shard,prirep,state,node" \
    -H "Authorization: ApiKey $API_KEY" | grep -E "(RELOCATING|INITIALIZING)"
  
  # Get CPU usage
  curl -s "$ENDPOINT/_cat/nodes?v&h=name,cpu" \
    -H "Authorization: ApiKey $API_KEY"
  
  # Count relocating/initializing shards
  RELOCATING=$(curl -s "$ENDPOINT/_cat/shards/phish-*?v" \
    -H "Authorization: ApiKey $API_KEY" | grep -c RELOCATING)
  INITIALIZING=$(curl -s "$ENDPOINT/_cat/shards/phish-*?v" \
    -H "Authorization: ApiKey $API_KEY" | grep -c INITIALIZING)
  
  echo "Relocating shards: $RELOCATING"
  echo "Initializing shards: $INITIALIZING"
  
  if [ $RELOCATING -eq 0 ] && [ $INITIALIZING -eq 0 ]; then
    echo "All shards allocated!"
    break
  fi
  
  sleep 5
done
EOF

chmod +x monitor_shard_reallocation.sh
./monitor_shard_reallocation.sh
```

### Step 2: Measure Time per Shard

```python
# Use performance monitor
python3 scripts/performance_monitor.py --duration 300 --interval 5 --output shard_reallocation.json

# Analyze results
python3 << 'EOF'
import json
from datetime import datetime

with open('shard_reallocation.json', 'r') as f:
    data = json.load(f)

# Find when reallocation started and ended
start_time = None
end_time = None
relocating_shards = []

for sample in data:
    relocating = sample['shard_stats']['relocating']
    initializing = sample['shard_stats']['initializing']
    
    if relocating > 0 or initializing > 0:
        if start_time is None:
            start_time = datetime.fromisoformat(sample['timestamp'])
        relocating_shards.append(relocating + initializing)
    elif start_time is not None and end_time is None:
        end_time = datetime.fromisoformat(sample['timestamp'])

if start_time and end_time:
    duration = (end_time - start_time).total_seconds()
    max_shards = max(relocating_shards) if relocating_shards else 1
    time_per_shard = duration / max_shards
    
    print(f"Reallocation duration: {duration:.2f} seconds")
    print(f"Max shards reallocating: {max_shards}")
    print(f"Time per shard: {time_per_shard:.2f} seconds")
    print(f"Target: < 120 seconds per shard")
    print(f"Status: {'PASS' if time_per_shard < 120 else 'FAIL'}")
EOF
```

### Step 3: Monitor CPU Usage

```bash
# Monitor CPU during reallocation
python3 scripts/performance_monitor.py --duration 300 --interval 2 | \
  grep -E "(cpu|CPU)" | tee cpu_usage.log

# Check if CPU < 50%
# Expected: All nodes < 50% CPU during reallocation
```

**Evidence to Collect:**
- Shard reallocation timeline
- CPU usage graphs
- Time per shard calculation

---

## Metric 4: Horizontal Scalability

**Target:** ≈ 50% throughput ↑ with 50% node ↑

### Step 1: Measure Current Throughput

```bash
# Run scalability measurement
python3 PhishNChips/scripts/measure_horizontal_scalability.py \
  --test-reports 20000 \
  --output scalability_baseline.json
```

### Step 2: Analyze Results

```bash
# View results
cat scalability_baseline.json | jq '.scalability_analysis'

# Key metrics:
# - Current throughput per node
# - Theoretical scaling calculations
# - Scalability efficiency
```

### Step 3: Document Findings

The script automatically calculates:
- Throughput per node
- Theoretical scaling (3 nodes, 4 nodes)
- Scalability efficiency percentage

**Expected Output:**
```
Current: 2 nodes → 9,417 reports/sec
Per Node: 4,708 reports/sec/node

Theoretical with 3 nodes (+50%):
  Expected Throughput: 14,126 reports/sec
  Throughput Increase: 50.0%
  Scalability Efficiency: 100.0%
  Status: PASS
```

**Evidence to Collect:**
- `scalability_results_*.json` file
- Throughput measurements
- Node count and distribution

---

## Metric 5: Dashboard Update Latency

**Target:** < 3s total, < 1s refresh interval

**Definition:** End-to-end delay from report submission to when it appears in queries/visualizations. Validates near-real-time analytics.

### Method 1: Using Automated Script (Recommended)

```bash
# Run comprehensive dashboard latency measurement
python3 scripts/measure_dashboard_latency.py \
  --num-tests 10 \
  --delay 2.0 \
  --output dashboard_latency_results.json

# More tests for better statistics
python3 scripts/measure_dashboard_latency.py \
  --num-tests 20 \
  --delay 1.5
```

**What the script does:**
1. Checks Elasticsearch refresh interval setting
2. Submits multiple test reports with unique identifiers
3. Measures time from submission to when document is queryable
4. Calculates statistics (avg, min, max, percentiles)
5. Verifies targets are met
6. Generates detailed JSON report

**Expected Output:**
```
MEASURING DASHBOARD UPDATE LATENCY
================================================================================
[1] CHECKING REFRESH INTERVAL
  Refresh Interval: 1s
  Target: <= 1s
  Target Met: ✓ YES

[2] RUNNING 10 LATENCY TESTS
  [Test 1234567890-0] Submitting report...
  [Test 1234567890-0] Waiting for document via API...
  [Test 1234567890-0] ✓ Total latency: 1250ms
  ...

[3] CALCULATING STATISTICS
  Total Latency (Report → Queryable):
    Average: 1350ms (1.35s)
    Min: 1100ms
    Max: 1800ms
    P50: 1300ms
    P95: 1700ms
    P99: 1800ms
  
  Target: < 3s total latency
  Target Met: ✓ YES
```

### Method 2: Manual Measurement

### Step 1: Send Test Report

```bash
# Send a test report with timestamp
TEST_URL="http://dashboard-test-$(date +%s).example.com"
REPORT_TIME=$(date +%s%3N)  # Milliseconds

curl -X POST "http://localhost:8000/report" \
  -H "Content-Type: application/json" \
  -d "{
    \"url\": \"$TEST_URL\",
    \"region\": \"US\",
    \"risk_score\": 0.85,
    \"timestamp\": \"$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)\"
  }"

echo "Report sent at: $REPORT_TIME"
```

### Step 2: Monitor Kibana Dashboard

```bash
# Create dashboard latency test
cat > test_dashboard_latency.sh << 'EOF'
#!/bin/bash
REPORT_TIME=$(date +%s)
echo "Report sent at: $REPORT_TIME"

# Wait and check Kibana (manual or via API)
echo "Monitoring dashboard update..."
echo "1. Open Kibana dashboard"
echo "2. Note when the new report appears"
echo "3. Calculate: (appearance_time - report_time)"

# Alternative: Use Kibana API to check
# curl -X GET "$KIBANA_URL/api/search" \
#   -H "kbn-xsrf: true" \
#   -H "Authorization: ApiKey $KIBANA_API_KEY"
EOF

chmod +x test_dashboard_latency.sh
```

### Step 3: Measure Refresh Interval

```bash
# Check Elasticsearch refresh interval
curl -X GET "$ENDPOINT/phish-*/_settings/index.refresh_interval" \
  -H "Authorization: ApiKey $API_KEY" | jq

# Expected: refresh_interval should be <= 1s
```

### Step 4: End-to-End Test

```python
# Create end-to-end latency test
python3 << 'EOF'
import requests
import time
from datetime import datetime

api_url = "http://localhost:8000"
test_url = f"http://latency-test-{int(time.time())}.example.com"

# Step 1: Send report
report_start = time.time()
response = requests.post(
    f"{api_url}/report",
    json={
        "url": test_url,
        "region": "US",
        "risk_score": 0.85
    }
)
report_end = time.time()
report_latency = (report_end - report_start) * 1000

print(f"Report latency: {report_latency:.2f} ms")

# Step 2: Wait for indexing
time.sleep(2)

# Step 3: Query for the document
query_start = time.time()
search_response = requests.get(
    f"{api_url}/search",
    params={"q": test_url}
)
query_end = time.time()
query_latency = (query_end - query_start) * 1000

total_latency = (query_end - report_start) * 1000

print(f"Query latency: {query_latency:.2f} ms")
print(f"Total latency (report → queryable): {total_latency:.2f} ms")
print(f"Target: < 3000 ms")
print(f"Status: {'PASS' if total_latency < 3000 else 'FAIL'}")
EOF
```

**Evidence to Collect:**
- Report timestamp
- Dashboard appearance timestamp
- Refresh interval settings
- Total latency measurement

---

## Metric 6: Aggregation Efficiency

**Target:** < 200ms simple, < 500ms nested

### Step 1: Test Simple Aggregations

```bash
# Test simple aggregation (regional stats)
python3 PhishNChips/scripts/measure_query_latency.py \
  --samples 50 \
  --query aggregation \
  --output aggregation_simple.json
```

### Step 2: Test Nested Aggregations

```python
# Create nested aggregation test
python3 << 'EOF'
import sys
from pathlib import Path
import time
import requests

sys.path.insert(0, str(Path(__file__).parent.parent / 'backend'))
from elasticsearch import Elasticsearch
from config_cloud import es_config

es = Elasticsearch(**es_config.get_client_args())

# Simple aggregation
simple_query = {
    "size": 0,
    "aggs": {
        "by_region": {
            "terms": {"field": "region"}
        }
    }
}

# Nested aggregation
nested_query = {
    "size": 0,
    "aggs": {
        "by_region": {
            "terms": {"field": "region"},
            "aggs": {
                "avg_risk": {"avg": {"field": "risk_score"}},
                "risk_histogram": {
                    "histogram": {
                        "field": "risk_score",
                        "interval": 0.1
                    }
                }
            }
        }
    }
}

# Test simple
times = []
for i in range(50):
    start = time.time()
    es.search(index="phish-*", body=simple_query)
    times.append((time.time() - start) * 1000)

simple_avg = sum(times) / len(times)
simple_p95 = sorted(times)[int(len(times) * 0.95)]

print(f"Simple Aggregation:")
print(f"  Average: {simple_avg:.2f} ms")
print(f"  P95: {simple_p95:.2f} ms")
print(f"  Target: < 200 ms")
print(f"  Status: {'PASS' if simple_avg < 200 else 'FAIL'}")

# Test nested
times = []
for i in range(50):
    start = time.time()
    es.search(index="phish-*", body=nested_query)
    times.append((time.time() - start) * 1000)

nested_avg = sum(times) / len(times)
nested_p95 = sorted(times)[int(len(times) * 0.95)]

print(f"\nNested Aggregation:")
print(f"  Average: {nested_avg:.2f} ms")
print(f"  P95: {nested_p95:.2f} ms")
print(f"  Target: < 500 ms")
print(f"  Status: {'PASS' if nested_avg < 500 else 'FAIL'}")
EOF
```

### Step 3: Monitor Memory Usage

```bash
# Check memory usage during aggregations
python3 scripts/performance_monitor.py --snapshot | \
  jq '.cluster_stats.cluster_health'

# Check JVM heap usage
curl -X GET "$ENDPOINT/_cat/nodes?v&h=name,heap.percent,ram.percent" \
  -H "Authorization: ApiKey $API_KEY"
```

**Evidence to Collect:**
- Aggregation latency measurements
- Memory usage during aggregations
- Query execution times

---

## Metric 7: Fault Recovery Integrity

**Target:** 100% integrity, 0 duplicates

### Step 1: Baseline Document Count

```bash
# Get baseline counts per index
curl -X GET "$ENDPOINT/phish-*/_count" \
  -H "Authorization: ApiKey $API_KEY" | jq > baseline_counts.json

# Get specific document IDs
curl -X GET "$ENDPOINT/phish-*/_search?size=1000" \
  -H "Authorization: ApiKey $API_KEY" \
  -d '{
    "_source": ["url", "timestamp"],
    "sort": [{"timestamp": "desc"}]
  }' | jq '.hits.hits[]._id' > baseline_ids.txt
```

### Step 2: Simulate Failure and Recovery

```bash
# Run fault tolerance demo
python3 PhishNChips/scripts/fault_tolerance_demo_script.py \
  --api-url http://localhost:8000
```

### Step 3: Verify Integrity After Recovery

```bash
# Count documents after recovery
curl -X GET "$ENDPOINT/phish-*/_count" \
  -H "Authorization: ApiKey $API_KEY" | jq > recovery_counts.json

# Compare counts
python3 << 'EOF'
import json

with open('baseline_counts.json') as f:
    baseline = json.load(f)

with open('recovery_counts.json') as f:
    recovery = json.load(f)

baseline_total = baseline['count']
recovery_total = recovery['count']

print(f"Baseline count: {baseline_total:,}")
print(f"Recovery count: {recovery_total:,}")
print(f"Difference: {recovery_total - baseline_total:,}")

if baseline_total == recovery_total:
    print("✓ 100% integrity - No data loss")
else:
    print(f"✗ Data loss detected: {baseline_total - recovery_total:,} documents")
EOF
```

### Step 4: Check for Duplicates

```bash
# Find duplicate URLs
curl -X GET "$ENDPOINT/phish-*/_search" \
  -H "Authorization: ApiKey $API_KEY" \
  -d '{
    "size": 0,
    "aggs": {
      "duplicate_urls": {
        "terms": {
          "field": "url.keyword",
          "min_doc_count": 2,
          "size": 100
        }
      }
    }
  }' | jq '.aggregations.duplicate_urls.buckets'

# Expected: Empty (no duplicates)
```

**Evidence to Collect:**
- Baseline document counts
- Recovery document counts
- Duplicate check results
- Data integrity verification

---

## Metric 8: Error Rate

**Target:** < 0.1% overall, < 0.01% data loss

### Step 1: Run Load Test

```bash
# Run throughput benchmark
python3 PhishNChips/scripts/benchmark_throughput.py \
  --mode multi \
  --total 100000 \
  --clients 10 \
  --batch-size 1000 \
  --output error_rate_test.json
```

### Step 2: Analyze Error Rate

```python
# Calculate error rate
python3 << 'EOF'
import json

with open('error_rate_test.json', 'r') as f:
    results = json.load(f)

total_requests = results.get('total_requests', 0)
successful = results.get('successful', 0)
failed = results.get('failed', 0)

error_rate = (failed / total_requests * 100) if total_requests > 0 else 0

print(f"Total Requests: {total_requests:,}")
print(f"Successful: {successful:,}")
print(f"Failed: {failed:,}")
print(f"Error Rate: {error_rate:.3f}%")
print(f"Target: < 0.1%")
print(f"Status: {'PASS' if error_rate < 0.1 else 'FAIL'}")
EOF
```

### Step 3: Monitor Data Loss

```bash
# Compare document counts before and after load test
BEFORE=$(curl -s "$ENDPOINT/phish-*/_count" \
  -H "Authorization: ApiKey $API_KEY" | jq '.count')

# Run load test
python3 PhishNChips/scripts/benchmark_throughput.py --mode multi --total 10000

AFTER=$(curl -s "$ENDPOINT/phish-*/_count" \
  -H "Authorization: ApiKey $API_KEY" | jq '.count')

EXPECTED=$((BEFORE + 10000))
ACTUAL=$AFTER
LOST=$((EXPECTED - ACTUAL))

echo "Expected documents: $EXPECTED"
echo "Actual documents: $ACTUAL"
echo "Lost documents: $LOST"

DATA_LOSS_RATE=$(echo "scale=4; $LOST * 100 / $EXPECTED" | bc)
echo "Data Loss Rate: $DATA_LOSS_RATE%"
echo "Target: < 0.01%"
```

**Evidence to Collect:**
- Error logs
- Failed request counts
- Document count comparisons
- Error rate calculations

---

## Metric 9: Visualization Responsiveness

**Target:** < 500ms filter, < 1s date-range change

### Step 1: Test Filter Response Time

```python
# Test Kibana filter responsiveness
python3 << 'EOF'
import requests
import time

api_url = "http://localhost:8000"

# Test 1: Region filter
times = []
for i in range(20):
    start = time.time()
    response = requests.get(
        f"{api_url}/search",
        params={"region": "US", "size": 100}
    )
    times.append((time.time() - start) * 1000)

filter_avg = sum(times) / len(times)
filter_p95 = sorted(times)[int(len(times) * 0.95)]

print(f"Filter Response Time:")
print(f"  Average: {filter_avg:.2f} ms")
print(f"  P95: {filter_p95:.2f} ms")
print(f"  Target: < 500 ms")
print(f"  Status: {'PASS' if filter_avg < 500 else 'FAIL'}")
EOF
```

### Step 2: Test Date Range Change

```python
# Test date range query
python3 << 'EOF'
import requests
import time
from datetime import datetime, timedelta

api_url = "http://localhost:8000"

# Test date range queries
times = []
for i in range(20):
    # Last 24 hours
    start_time = (datetime.utcnow() - timedelta(days=1)).isoformat() + 'Z'
    end_time = datetime.utcnow().isoformat() + 'Z'
    
    start = time.time()
    response = requests.get(
        f"{api_url}/search",
        params={
            "min_risk": 0.0,
            "max_risk": 1.0,
            "size": 100
        }
    )
    times.append((time.time() - start) * 1000)

daterange_avg = sum(times) / len(times)
daterange_p95 = sorted(times)[int(len(times) * 0.95)]

print(f"Date Range Change Response Time:")
print(f"  Average: {daterange_avg:.2f} ms")
print(f"  P95: {daterange_p95:.2f} ms")
print(f"  Target: < 1000 ms")
print(f"  Status: {'PASS' if daterange_avg < 1000 else 'FAIL'}")
EOF
```

### Step 3: Test Drill-Down Performance

```bash
# Test complex queries (simulating drill-downs)
python3 PhishNChips/scripts/measure_query_latency.py \
  --samples 30 \
  --query complex \
  --output drilldown_latency.json
```

**Evidence to Collect:**
- Filter response times
- Date range query times
- Drill-down query performance
- Kibana dashboard interaction logs

---

## Summary: All Metrics Checklist

Use this checklist to ensure all metrics are measured:

- [ ] **Cluster Recovery Time (RTO)**
  - [ ] Baseline cluster state recorded
  - [ ] Node failure simulated
  - [ ] Recovery time measured (< 30s for 1 node, < 60s for 2 nodes)
  - [ ] Results documented

- [ ] **Data Availability During Failure**
  - [ ] Baseline document count recorded
  - [ ] Query success rate measured during failure
  - [ ] Availability percentage calculated (> 99.9% for 1 node, > 95% for 2 nodes)
  - [ ] Results documented

- [ ] **Efficiency of Shard Reallocation**
  - [ ] Shard reallocation monitored
  - [ ] Time per shard calculated (< 2 min)
  - [ ] CPU usage monitored (< 50%)
  - [ ] Results documented

- [ ] **Horizontal Scalability**
  - [ ] Current throughput measured
  - [ ] Throughput per node calculated
  - [ ] Theoretical scaling demonstrated (50% throughput ↑ with 50% node ↑)
  - [ ] Results documented

- [ ] **Dashboard Update Latency**
  - [ ] Report sent and timestamped
  - [ ] Dashboard appearance time recorded
  - [ ] Total latency calculated (< 3s)
  - [ ] Refresh interval verified (< 1s)
  - [ ] Results documented

- [ ] **Aggregation Efficiency**
  - [ ] Simple aggregation latency measured (< 200ms)
  - [ ] Nested aggregation latency measured (< 500ms)
  - [ ] Memory usage monitored
  - [ ] Results documented

- [ ] **Fault Recovery Integrity**
  - [ ] Baseline document count recorded
  - [ ] Post-recovery document count verified
  - [ ] Duplicate check performed (0 duplicates)
  - [ ] 100% integrity confirmed
  - [ ] Results documented

- [ ] **Error Rate**
  - [ ] Load test executed
  - [ ] Error rate calculated (< 0.1%)
  - [ ] Data loss rate calculated (< 0.01%)
  - [ ] Results documented

- [ ] **Visualization Responsiveness**
  - [ ] Filter response time measured (< 500ms)
  - [ ] Date range change time measured (< 1s)
  - [ ] Drill-down performance tested
  - [ ] Results documented

---

## Quick Reference: All Commands

```bash
# 1. Cluster Recovery Time
python3 PhishNChips/scripts/fault_tolerance_demo_script.py

# 2. Data Availability
python3 scripts/measure_data_availability.py --scenario all --duration 300

# 3. Shard Reallocation
python3 scripts/performance_monitor.py --duration 300 --interval 5

# 4. Horizontal Scalability
python3 PhishNChips/scripts/measure_horizontal_scalability.py

# 5. Dashboard Latency
python3 scripts/measure_dashboard_latency.py --num-tests 10

# 6. Aggregation Efficiency
python3 PhishNChips/scripts/measure_query_latency.py --query aggregation

# 7. Fault Recovery Integrity
python3 PhishNChips/scripts/fault_tolerance_demo_script.py

# 8. Error Rate
python3 PhishNChips/scripts/benchmark_throughput.py --mode multi --total 100000

# 9. Visualization Responsiveness
python3 PhishNChips/scripts/measure_query_latency.py --query complex
```

---

## Notes

1. **Environment Variables:** Ensure `.env` file is configured with ES Cloud credentials
2. **API Running:** Ensure API is running on `http://localhost:8000`
3. **Kibana Access:** Ensure Kibana is accessible for dashboard tests
4. **Timing:** Some tests require manual observation (e.g., Kibana dashboard updates)
5. **Documentation:** Save all results in JSON files for evidence collection

---

## Troubleshooting

**If metrics don't meet targets:**
1. Check cluster health: `curl "http://localhost:8000/cluster/health"`
2. Verify node count and distribution
3. Check shard allocation: `curl "$ENDPOINT/_cat/shards/phish-*?v"`
4. Monitor resource usage: `python3 scripts/performance_monitor.py --snapshot`
5. Review API logs for errors

**Common Issues:**
- **High latency:** Check network, increase refresh interval
- **High error rate:** Check API health, verify ES connectivity
- **Slow recovery:** Check shard allocation, verify node health
- **Data loss:** Check replication settings, verify shard allocation

