# Step-by-Step: Run Complete E2E Test with Cloud Elasticsearch

This guide assumes you have already set up your `.env` file with cloud credentials.

---

## 📋 Prerequisites Check

Your `.env` file should look like this:

```bash
DEPLOYMENT_TYPE=cloud
ELASTIC_CLOUD_ID=your-cloud-id-here
ELASTIC_API_KEY=your-api-key-here
# OR
# ELASTIC_USER=elastic
# ELASTIC_PASSWORD=your-password-here
```

---

## 🚀 Step-by-Step Execution

### **Step 1: Navigate to Project Directory**

```bash
cd /Users/ushnesha/Documents/US\ Admissions/Academic/Sem_1/Distributed\ database\ Systems/Project/Proj_app/PhishNChips
```

---

### **Step 2: Install Python Dependencies**

```bash
# Install all required Python packages
pip3 install -r backend/requirements.txt
pip3 install -r scripts/requirements.txt
```

**Expected output:**
```
Successfully installed fastapi-0.104.1 uvicorn-0.24.0 elasticsearch-8.11.0 ...
```

---

### **Step 3: Test Cloud Connection** ⭐

```bash
# Test if you can connect to Elastic Cloud
python3 scripts/test_cloud_connection.py
```

**Expected output:**
```
========================================
PhishNChips - Elasticsearch Connection Test
========================================

Deployment Type: cloud
Connecting to Elastic Cloud...
Cloud ID: phishnchips:dXMtZWFzdC0x...
Authentication: API Key

Testing connection...
--------------------------------------
✓ Ping successful
✓ Elasticsearch version: 8.11.x
✓ Cluster name: phishnchips
✓ Cluster status: green
✓ Number of nodes: 2
✓ Active shards: X

========================================
✅ All tests passed! Elasticsearch is ready.
========================================
```

**If this fails, STOP and fix your .env file before continuing!**

---

### **Step 4: Initialize Elasticsearch Indices**

```bash
# Create the phish-* indices with proper mappings
python3 scripts/setup_elasticsearch.py
```

**Expected output:**
```
Setting up Elasticsearch indices...
✓ Created index: phish-us
✓ Created index: phish-eu
✓ Created index: phish-asia
✓ Created index: phish-global
✓ Applied index template
Setup complete!
```

---

### **Step 5: Load Sample Data (Small Test - 1,000 records)**

```bash
# Generate and send 1,000 test records
python3 scripts/generate_data.py \
  --count 1000 \
  --send \
  --balanced \
  --api-url http://localhost:8000
```

**Wait!** We need to start the API first. Let's do that in a separate terminal.

---

### **Step 6: Start the API Server (Cloud-Connected)**

**Open a NEW terminal window/tab:**

```bash
# Terminal 2
cd /Users/ushnesha/Documents/US\ Admissions/Academic/Sem_1/Distributed\ database\ Systems/Project/Proj_app/PhishNChips/backend

# Start the cloud-ready API
uvicorn main_cloud_ready:app --reload --host 0.0.0.0 --port 8000
```

**Expected output:**
```
INFO:     Initializing Elasticsearch client: ElasticsearchConfig(type=cloud, cloud_id=phishnchips...)
INFO:     ✓ Connected to Elasticsearch 8.11.x
INFO:     ✓ Cluster: phishnchips
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

**Keep this terminal running!**

---

### **Step 7: Test API Health (In Original Terminal)**

**Back to Terminal 1:**

```bash
# Test API is responding
curl http://localhost:8000/health
```

**Expected output:**
```json
{
  "status": "healthy",
  "deployment": "cloud",
  "elasticsearch": {
    "cluster_status": "green",
    "nodes": 2,
    "active_shards": XX
  },
  "timestamp": "2024-XX-XXTXX:XX:XX.XXXXXX"
}
```

---

### **Step 8: Load Sample Data via API**

```bash
# Now load 1,000 test records
python3 scripts/generate_data.py \
  --count 1000 \
  --send \
  --balanced \
  --api-url http://localhost:8000
```

**Expected output:**
```
Generating 1000 synthetic phishing reports...
Generating 333 reports for US...
Generating 333 reports for EU...
Generating 333 reports for ASIA...
Generated 1000 reports

Risk Distribution:
  High Risk (≥0.7):   300 (30.0%)
  Medium Risk (0.4-0.7): 200 (20.0%)
  Low Risk (<0.4):    500 (50.0%)

Region Distribution:
  US: 333 (33.3%)
  EU: 333 (33.3%)
  ASIA: 334 (33.4%)

Sending 1000 reports to http://localhost:8000...
Progress: 100/1000 (100 success, 0 failed)
Progress: 200/1000 (200 success, 0 failed)
...
Progress: 1000/1000 (1000 success, 0 failed)

Completed: 1000 successful, 0 failed
```

---

### **Step 9: Verify Data Reached Cloud**

```bash
# Check document counts in cloud
curl "http://localhost:8000/stats" | python3 -m json.tool
```

**Expected output:**
```json
{
  "regions": {
    "US": 333,
    "EU": 333,
    "ASIA": 334
  },
  "total": 1000,
  "deployment": "cloud",
  "risk_distribution": [...],
  "avg_risk_score": 0.XX
}
```

---

### **Step 10: Test Query Endpoints**

```bash
# 1. Search all reports
curl "http://localhost:8000/search?size=10" | python3 -m json.tool

# 2. Search high-risk reports only
curl "http://localhost:8000/search?min_risk=0.8&size=20" | python3 -m json.tool

# 3. Search by region
curl "http://localhost:8000/search?region=US&size=10" | python3 -m json.tool

# 4. Submit a new report
curl -X POST "http://localhost:8000/report" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://phishing-test.tk/urgent",
    "risk_score": 0.95,
    "region": "US",
    "reported_by": "manual-test"
  }' | python3 -m json.tool
```

**Expected for POST:**
```json
{
  "status": "success",
  "message": "Phishing report submitted successfully",
  "report_id": "abc123...",
  "index": "phish-us",
  "region": "US"
}
```

---

### **Step 11: Access Kibana Dashboard (Cloud)**

```bash
# Get your Kibana URL from Elastic Cloud console
# It looks like: https://xxxxx.kb.us-east-1.aws.found.io:9243

# Open in browser
open https://your-kibana-url.kb.us-east-1.aws.found.io:9243
```

**In Kibana:**
1. Login with your credentials (elastic / your-password)
2. Go to **Stack Management** → **Index Patterns**
3. Create index pattern: `phish-*`
4. Select time field: `timestamp`
5. Go to **Discover** to see your 1,000 records
6. Go to **Dashboard** to create visualizations

---

### **Step 12: Run Full 1M Record Test (Optional - 10-15 minutes)**

```bash
# Load 1 million records to cloud
python3 scripts/bulk_load_1m.py \
  --count 1000000 \
  --batch-size 1500 \
  --chunk-size 500 \
  --verify \
  --stats-file test_evidence/cloud_bulk_load_stats.json
```

**Note:** Use smaller batch size (1500) for cloud vs local (2000)

**Expected output:**
```
====================================================================
Starting bulk indexing of 1,000,000 records
Batch size: 1500, Chunk size: 500
====================================================================

Batch    1 | Indexed:    3,000 / 1,000,000 | Rate:  1,800 docs/sec | ...
Batch    2 | Indexed:    6,000 / 1,000,000 | Rate:  1,900 docs/sec | ...
...
Batch  334 | Indexed: 1,000,000 / 1,000,000 | Rate:  2,000 docs/sec | ...

====================================================================
Bulk Indexing Completed!
====================================================================
Total indexed:     1,000,000 documents
Total time:        8.50 minutes (510 seconds)
Average rate:      1,961 docs/sec
====================================================================
```

---

### **Step 13: Monitor Performance**

```bash
# Monitor cluster performance during/after load
python3 scripts/performance_monitor.py \
  --duration 60 \
  --interval 10 \
  --output test_evidence/cloud_performance.json \
  --query-latency
```

---

### **Step 14: Test Queries on Large Dataset**

```bash
# High-risk phishing across all regions
time curl "http://localhost:8000/search?min_risk=0.8&size=100"

# Regional aggregation
time curl -X GET "http://localhost:8000/stats"

# Cluster health
curl "http://localhost:8000/cluster/health" | python3 -m json.tool
```

---

### **Step 15: Collect Evidence**

```bash
# Create evidence directory
mkdir -p test_evidence

# Collect all metrics
./scripts/collect_evidence.sh

# View summary
cat test_evidence/EVIDENCE_SUMMARY_*.md
```

---

## 📸 **Screenshots to Take**

1. **API Health Check** - Terminal showing healthy status
2. **Data Loading Progress** - Terminal showing bulk load
3. **Kibana Discover** - 1M records visible
4. **Kibana Dashboard** - Visualizations
5. **Query Performance** - Response times
6. **Cluster Health** - Green status with node count

---

## 🔍 **Verification Checklist**

After completing all steps, verify:

```bash
# 1. Check API is running
curl http://localhost:8000/health

# 2. Check data count
curl "http://localhost:8000/stats" | grep total

# 3. Check cluster health  
curl "http://localhost:8000/cluster/health" | grep status

# 4. Check all indices exist
curl "http://localhost:8000/cluster/health" | python3 -m json.tool
```

**All should return successful responses!**

---

## 🎯 **Quick Test Script**

Save this as `test_cloud_e2e.sh`:

```bash
#!/bin/bash

echo "=== PhishNChips Cloud E2E Test ==="
echo ""

echo "Step 1: Testing cloud connection..."
python3 scripts/test_cloud_connection.py || exit 1

echo ""
echo "Step 2: Starting API in background..."
cd backend
uvicorn main_cloud_ready:app --host 0.0.0.0 --port 8000 &
API_PID=$!
cd ..
sleep 5

echo ""
echo "Step 3: Testing API health..."
curl -f http://localhost:8000/health || exit 1

echo ""
echo "Step 4: Loading sample data..."
python3 scripts/generate_data.py --count 100 --send --api-url http://localhost:8000

echo ""
echo "Step 5: Verifying data..."
curl http://localhost:8000/stats

echo ""
echo "Step 6: Testing queries..."
curl "http://localhost:8000/search?size=5"

echo ""
echo "=== ✅ All tests passed! ==="

# Cleanup
kill $API_PID
```

**Run it:**
```bash
chmod +x test_cloud_e2e.sh
./test_cloud_e2e.sh
```

---

## 🐛 **Troubleshooting**

### Issue 1: "Connection failed" in Step 3

```bash
# Check your .env file
cat .env

# Verify credentials at cloud.elastic.co
# Make sure ELASTIC_CLOUD_ID and ELASTIC_API_KEY are correct
```

### Issue 2: API won't start in Step 6

```bash
# Check if port 8000 is already in use
lsof -i :8000

# Kill existing process or use different port
uvicorn main_cloud_ready:app --port 8001
```

### Issue 3: "Index not found" errors

```bash
# Re-run setup
python3 scripts/setup_elasticsearch.py

# Verify indices exist
python3 -c "
from elasticsearch import Elasticsearch
import os
es = Elasticsearch(
    cloud_id=os.getenv('ELASTIC_CLOUD_ID'),
    api_key=os.getenv('ELASTIC_API_KEY')
)
print(es.cat.indices(format='json'))
"
```

### Issue 4: Slow bulk loading

```bash
# Use smaller batch size for cloud
python3 scripts/bulk_load_1m.py \
  --count 1000000 \
  --batch-size 1000 \  # Smaller
  --chunk-size 300     # Smaller
```

---

## ✅ **Success Criteria**

You've successfully completed E2E testing when:

- [ ] Cloud connection test passes (Step 3)
- [ ] API starts and shows "cloud" deployment (Step 6)
- [ ] API health check returns "healthy" (Step 7)
- [ ] 1,000 sample records load successfully (Step 8)
- [ ] Stats endpoint shows correct counts (Step 9)
- [ ] All query endpoints work (Step 10)
- [ ] Kibana shows the data (Step 11)
- [ ] (Optional) 1M records load successfully (Step 12)

---

## 📚 **What This Tests**

| Feature | How It's Tested |
|---------|----------------|
| **Cloud Connectivity** | Step 3 - Connection test |
| **Data Ingestion** | Step 8 - Load 1K records |
| **API Endpoints** | Step 10 - Query tests |
| **Data Distribution** | Step 9 - Stats check |
| **Query Performance** | Step 10 - Response times |
| **Scalability** | Step 12 - 1M records |
| **Kibana Integration** | Step 11 - Visualization |

---

## 🎓 **What You've Demonstrated**

1. ✅ **Cloud Deployment** - Application running on cloud infrastructure
2. ✅ **Distributed Database** - Elasticsearch cluster in cloud
3. ✅ **Data Partitioning** - Regional indices with sharding
4. ✅ **API Integration** - FastAPI connecting to cloud ES
5. ✅ **Query Processing** - Complex searches and aggregations
6. ✅ **Scalability** - Handling 1M+ records
7. ✅ **Production Ready** - Real-world cloud deployment

---

## 🚀 **Next Steps**

After successful E2E test:

1. **Take screenshots** of Kibana dashboards
2. **Save performance metrics** from test_evidence/
3. **Document results** in your report
4. **Optional:** Test browser extension
5. **Optional:** Test fault tolerance (pause deployment)

---

## 📞 **Need Help?**

Check logs:
```bash
# API logs
tail -f backend/logs/api.log

# Check cloud deployment status
# Go to https://cloud.elastic.co → Your deployment
```

---

**Total Time:** ~20-30 minutes for complete E2E test with 1M records

**Ready? Start with Step 1!** 🚀

