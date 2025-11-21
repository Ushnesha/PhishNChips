# Quick Start: Testing with 1 Million Records

This guide provides the fastest way to demonstrate the complete PhishNChips system with 1 million phishing reports.

---

## ⚡ 5-Minute Quick Start

### Step 1: Start the System (2 minutes)

```bash
# Make sure you're in the project directory
cd /Users/ushnesha/Documents/US\ Admissions/Academic/Sem_1/Distributed\ database\ Systems/Project/Proj_app

# Start all containers
docker-compose up -d

# Wait for cluster to be ready (check status)
sleep 30
curl "http://localhost:9200/_cluster/health?pretty"
```

**Expected output:** `"status" : "green"` and `"number_of_nodes" : 3`

---

### Step 2: Install Python Dependencies (30 seconds)

```bash
pip3 install -r scripts/requirements.txt
```

---

### Step 3: Run Automated Test Suite (10-15 minutes)

```bash
# Run complete end-to-end test with 1M records
python3 scripts/e2e_test_1m.py --count 1000000
```

This will automatically:
- ✅ Check cluster health
- ✅ Load 1,000,000 records (distributed across 3 regions)
- ✅ Test query performance
- ✅ Test data distribution
- ✅ Test fault tolerance (node failure & recovery)
- ✅ Generate comprehensive report

**Output location:** `test_evidence/e2e_test_report.json`

---

### Step 4: Collect Evidence (30 seconds)

```bash
# Collect all metrics, logs, and system state
./scripts/collect_evidence.sh
```

**Output location:** `test_evidence/` directory with all evidence files

---

### Step 5: View Results in Kibana (2 minutes)

1. Open browser: `http://localhost:5601`
2. Go to **Stack Management** → **Index Patterns**
3. Create index pattern: `phish-*`
4. Go to **Discover** to explore the 1M records
5. Go to **Dashboard** to create visualizations

---

## 📊 Expected Results

After running the automated test suite, you should see:

### Data Loading
- **Total Records:** 1,000,000
- **Regional Distribution:**
  - `phish-us`: ~333,333 records
  - `phish-eu`: ~333,333 records
  - `phish-asia`: ~333,334 records
  - `phish-global`: 1,000,000 records
- **Indexing Throughput:** > 2,000 docs/sec
- **Load Time:** 6-10 minutes

### Query Performance
- **Simple queries (P50):** < 50ms
- **Simple queries (P95):** < 100ms
- **Aggregations (P50):** < 200ms
- **Aggregations (P95):** < 500ms

### Fault Tolerance
- **Node failure:** Data remains accessible
- **Recovery time:** < 60 seconds
- **Data integrity:** 0 documents lost
- **Availability during failure:** > 99.5%

### Cluster Health
- **Status:** Green
- **Nodes:** 3 active
- **Shards:** 24 primary + 48 replicas (for phish-* indices)
- **Shard distribution:** Balanced across nodes

---

## 🎯 Manual Testing Alternative

If you prefer manual control over each step:

### Load 1M Records Only

```bash
python3 scripts/bulk_load_1m.py \
  --count 1000000 \
  --batch-size 2000 \
  --chunk-size 500 \
  --es-host localhost:9200 \
  --verify \
  --stats-file test_evidence/load_stats.json
```

### Monitor Performance

```bash
# Continuous monitoring (60 seconds, samples every 10 seconds)
python3 scripts/performance_monitor.py \
  --es-host localhost:9200 \
  --duration 60 \
  --interval 10 \
  --output test_evidence/performance.json \
  --query-latency
```

### Test Specific Queries

```bash
# High-risk phishing URLs
curl -X GET "http://localhost:9200/phish-*/_search?pretty" -H 'Content-Type: application/json' -d'
{
  "size": 100,
  "query": {
    "range": {
      "risk_score": {"gte": 0.8}
    }
  },
  "sort": [{"risk_score": "desc"}]
}'

# Regional aggregation
curl -X GET "http://localhost:9200/phish-*/_search?pretty" -H 'Content-Type: application/json' -d'
{
  "size": 0,
  "aggs": {
    "by_region": {
      "terms": {"field": "region"},
      "aggs": {
        "avg_risk": {"avg": {"field": "risk_score"}},
        "max_risk": {"max": {"field": "risk_score"}}
      }
    }
  }
}'
```

### Test Fault Tolerance Manually

```bash
# 1. Record baseline
curl "http://localhost:9200/_cluster/health?pretty"

# 2. Stop a node
docker-compose stop elasticsearch-asia

# 3. Verify data still accessible
curl "http://localhost:9200/_cat/count/phish-*?v"

# 4. Check cluster status (should be yellow)
curl "http://localhost:9200/_cluster/health?pretty"

# 5. Restart node
docker-compose start elasticsearch-asia

# 6. Wait for recovery and verify green status
sleep 30
curl "http://localhost:9200/_cluster/health?pretty"
```

---

## 📁 Output Files

After running the automated test suite and evidence collection:

```
test_evidence/
├── e2e_test_report.json           # Complete test results
├── bulk_load_stats.json           # Data loading performance
├── EVIDENCE_SUMMARY_*.md          # Evidence summary
├── metrics/
│   ├── cluster_health_*.json      # Cluster health snapshots
│   ├── node_stats_*.json          # Node statistics
│   ├── index_stats_*.json         # Index statistics
│   ├── shards_*.txt               # Shard allocation
│   ├── counts_*.txt               # Document counts
│   ├── indices_*.txt              # Index overview
│   └── nodes_*.txt                # Node overview
└── logs/
    ├── es-us_*.log                # US node logs
    ├── es-eu_*.log                # EU node logs
    ├── es-asia_*.log              # Asia node logs
    └── api_*.log                  # API service logs
```

---

## 🔍 Quick Verification Commands

### Check System Status
```bash
# Cluster health
curl "http://localhost:9200/_cluster/health?pretty"

# Node count
curl "http://localhost:9200/_cat/nodes?v"

# Document counts
curl "http://localhost:9200/_cat/count/phish-*?v"

# Index information
curl "http://localhost:9200/_cat/indices/phish-*?v"

# Shard distribution
curl "http://localhost:9200/_cat/shards/phish-*?v"
```

### Check Container Status
```bash
# View all containers
docker-compose ps

# Check API is responding
curl "http://localhost:8000/health"

# Check Kibana is ready
curl "http://localhost:5601/api/status"
```

---

## 🐛 Common Issues & Quick Fixes

### Issue 1: Cluster Not Ready
```bash
# Wait longer and check logs
docker-compose logs elasticsearch-us | tail -50

# Restart containers
docker-compose restart
```

### Issue 2: Not Enough Memory
```bash
# Check Docker memory allocation (needs at least 4GB)
docker stats

# Increase memory in Docker Desktop:
# Docker Desktop → Settings → Resources → Memory → 8GB
```

### Issue 3: Port Already in Use
```bash
# Check what's using the port
lsof -i :9200
lsof -i :8000
lsof -i :5601

# Stop conflicting services or change ports in docker-compose.yml
```

### Issue 4: Python Dependencies Missing
```bash
# Install all dependencies
pip3 install -r scripts/requirements.txt

# Or install individually
pip3 install elasticsearch==8.11.0 requests==2.31.0
```

---

## 📈 Performance Benchmarks

| Test | Expected Result | Verification |
|------|----------------|--------------|
| **Data Loading** | 2,000+ docs/sec | Check `bulk_load_stats.json` |
| **Query Latency (Simple)** | < 50ms (P50) | Run performance monitor |
| **Query Latency (Aggregation)** | < 200ms (P50) | Run performance monitor |
| **Cluster Recovery** | < 60 seconds | Fault tolerance test |
| **Data Availability** | > 99.5% | Fault tolerance test |
| **Shard Balance** | Even distribution | Check `_cat/shards` |

---

## 🎓 What This Demonstrates

### Distributed Database Features

1. **Data Partitioning (Sharding)**
   - Hash-based sharding across 2 primary shards per index
   - Geographic partitioning (separate indices per region)
   - Demonstrated by: Regional indices, shard distribution

2. **Replication**
   - 2 replica copies per primary shard
   - Synchronous replication for consistency
   - Demonstrated by: Fault tolerance test, `_cat/shards` output

3. **Consistency Model**
   - Quorum-based writes (majority acknowledgment)
   - Near-real-time (NRT) refresh for reads
   - Demonstrated by: Data verification after bulk load

4. **Fault Tolerance**
   - Automatic failure detection
   - Replica promotion to primary
   - Shard reallocation
   - Demonstrated by: Node failure test, recovery metrics

5. **Query Processing**
   - Scatter-gather distributed search
   - Map-reduce style aggregations
   - Query routing optimization
   - Demonstrated by: Cross-index queries, aggregations

6. **Scalability**
   - Horizontal scaling (multiple nodes)
   - Data distribution across cluster
   - Load balancing
   - Demonstrated by: 3-node cluster, performance metrics

---

## 📚 Next Steps

1. **Review Results**: Check `test_evidence/e2e_test_report.json`
2. **Explore Kibana**: Create custom visualizations at `http://localhost:5601`
3. **Run Custom Queries**: Use the API or Dev Tools
4. **Test Scalability**: Add a 4th node and observe rebalancing
5. **Performance Tuning**: Adjust shard counts, replica counts
6. **Read Full Guide**: See `E2E_TEST_GUIDE.md` for detailed explanations

---

## 📞 Need Help?

Check the logs:
```bash
# View all logs
docker-compose logs -f

# View specific service logs
docker-compose logs elasticsearch-us -f
docker-compose logs api-service -f
```

Restart everything:
```bash
# Stop all containers
docker-compose down

# Start fresh
docker-compose up -d

# Wait and verify
sleep 30
curl "http://localhost:9200/_cluster/health?pretty"
```

---

## ✅ Success Criteria

You've successfully completed the 1M record test when:

- [ ] All 3 Elasticsearch nodes are running (green status)
- [ ] 1,000,000 documents loaded successfully
- [ ] Data distributed evenly across regions (~333k each)
- [ ] Query latency meets targets (< 100ms P95)
- [ ] Fault tolerance test passes (node recovers successfully)
- [ ] All evidence collected in `test_evidence/` directory
- [ ] Kibana dashboard displays data correctly
- [ ] Test report shows all phases passed

**Total time:** ~15-20 minutes for complete automated testing

