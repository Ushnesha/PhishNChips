# End-to-End Demonstration with 1 Million Records

## 📋 **Overview**

This guide demonstrates the complete PhishNChips system with **1 million phishing reports**:
- Data generation
- Elasticsearch ingestion
- Querying and search
- Performance metrics
- Visualization

---

## 🎯 **Prerequisites**

### **1. Environment Setup**

```bash
# Navigate to project directory
cd PhishNChips

# Ensure .env file is configured
cat .env
# Should contain:
# DEPLOYMENT_TYPE=cloud (or local)
# ELASTIC_CLOUD_ID=... (if cloud)
# ELASTIC_API_KEY=... (if cloud)
```

### **2. Install Dependencies**

```bash
# Install Python dependencies
pip3 install -r backend/requirements.txt
pip3 install -r scripts/requirements.txt
```

### **3. Verify Elasticsearch Connection**

```bash
# Test connection
python3 scripts/test_cloud_connection.py
```

---

## 📊 **Step-by-Step Process**

### **STEP 1: Setup Elasticsearch Indices**

```bash
# Create indices and templates
cd scripts
python3 setup_elasticsearch.py

# Expected output:
# ✓ Elasticsearch is ready!
# ✓ Index template created
# ✓ Indices created: phish-us, phish-eu, phish-asia, phish-global
```

**Verify indices:**
```bash
# Check indices (if using local ES)
curl "http://localhost:9200/_cat/indices/phish-*?v"

# Or use Elasticsearch API
curl -X GET "http://localhost:9200/_cat/indices?v" | grep phish
```

---

### **STEP 2: Start the API Server**

**Terminal 1 - Start API:**
```bash
cd backend
python3 -m uvicorn main_cloud_ready:app --host 0.0.0.0 --port 8000 --reload
```

**Verify API is running:**
```bash
# In another terminal
curl http://localhost:8000/health

# Expected response:
# {
#   "status": "healthy",
#   "elasticsearch": {
#     "cluster_status": "green",
#     "nodes": 3
#   }
# }
```

---

### **STEP 3: Generate 1 Million Records**

**Option A: Generate and Save to File First (Recommended)**

```bash
cd scripts

# Generate 1M records and save to file
python3 generate_100k_data.py \
  --total 1000000 \
  --phishing-ratio 0.6 \
  --save-file data_1m.json \
  --batch-size 10000

# This will:
# - Generate 1,000,000 URLs (600k phishing, 400k legitimate)
# - Calculate risk_score for each
# - Distribute: US (500k), EU (300k), Asia (200k)
# - Save to data_1m.json
```

**Expected output:**
```
======================================================================
PhishNChips 100k Data Generator
======================================================================
Total URLs: 1,000,000
  - Phishing URLs: 600,000 (60.0%)
  - Legitimate URLs: 400,000 (40.0%)

Regional Distribution:
  - US: 500,000 (50%)
  - EU: 300,000 (30%)
  - Asia: 200,000 (20%)

⚠️  NOTE: All reports include pre-calculated risk_score
    API will NOT recalculate risk_score (uses provided value)
======================================================================

Generating URLs with pre-calculated risk_score...
  Generated 10,000 phishing URLs (risk_score: 0.850)...
  Generated 20,000 phishing URLs (risk_score: 0.750)...
  ...
✅ Generated 1,000,000 reports (all with pre-calculated risk_score)

Statistics:
  - Average risk score: 0.523
  - High risk (≥0.7): 600,234 (60.0%)
  - Low risk (<0.7): 399,766 (40.0%)
  - Min risk score: 0.000
  - Max risk score: 1.000

Regional Breakdown:
  - US: 500,000 reports, avg risk: 0.521
  - EU: 300,000 reports, avg risk: 0.525
  - Asia: 200,000 reports, avg risk: 0.527

Saving to data_1m.json...
✅ Saved 1,000,000 reports to data_1m.json
```

**Option B: Generate and Send Directly to ES**

```bash
# Generate and send directly to Elasticsearch
python3 generate_100k_data.py \
  --total 1000000 \
  --phishing-ratio 0.6 \
  --use-es \
  --batch-size 10000

# This will generate and send in batches of 10,000
```

**Option C: Generate and Send via API**

```bash
# Generate and send via API
python3 generate_100k_data.py \
  --total 1000000 \
  --phishing-ratio 0.6 \
  --api-url http://localhost:8000 \
  --batch-size 500 \
  --delay 0.05
```

---

### **STEP 4: Ingest Data into Elasticsearch**

**If you saved to file (Option A), load it:**

```bash
# Create a script to load from file
cat > load_1m_data.py << 'EOF'
#!/usr/bin/env python3
import json
import requests
from pathlib import Path

# Load data
data_file = Path('data_1m.json')
print(f"Loading data from {data_file}...")

with open(data_file, 'r') as f:
    reports = json.load(f)

print(f"Loaded {len(reports):,} reports")

# Send in batches
batch_size = 500
api_url = "http://localhost:8000"
total = len(reports)
success = 0
failed = 0

for i in range(0, total, batch_size):
    batch = reports[i:i + batch_size]
    
    try:
        response = requests.post(
            f"{api_url}/report/bulk",
            json={"reports": batch},
            timeout=60
        )
        
        if response.status_code in [200, 201]:
            result = response.json()
            success += result.get('new_urls', 0) + result.get('existing_urls', 0)
            failed += result.get('failed', 0)
            
            if (i + batch_size) % 10000 == 0:
                print(f"  Progress: {i + batch_size:,}/{total:,} ({success:,} success, {failed:,} failed)")
        else:
            failed += len(batch)
            print(f"  Batch {i//batch_size + 1} failed: {response.status_code}")
            
    except Exception as e:
        failed += len(batch)
        print(f"  Batch {i//batch_size + 1} error: {str(e)[:50]}")

print(f"\n✅ Completed: {success:,} successful, {failed:,} failed")
EOF

python3 load_1m_data.py
```

**Or use direct ES ingestion:**

```bash
# If using --use-es flag, data is already ingested
# Just verify:
curl "http://localhost:9200/_cat/indices/phish-*?v&h=index,docs.count,store.size"
```

---

### **STEP 5: Verify Data Ingestion**

**Check document counts:**

```bash
# Check total documents
curl "http://localhost:9200/_cat/indices/phish-*?v&h=index,docs.count,store.size"

# Expected output:
# index          docs.count  store.size
# phish-asia     200000      45.2mb
# phish-eu       300000      67.8mb
# phish-global   1000000    226.1mb
# phish-us       500000      113.0mb
```

**Check via API:**

```bash
# Get statistics
curl http://localhost:8000/stats

# Expected response:
# {
#   "regions": {
#     "US": 500000,
#     "EU": 300000,
#     "ASIA": 200000
#   },
#   "total": 1000000
# }
```

**Verify sample documents:**

```bash
# Get a sample document
curl "http://localhost:9200/phish-global/_search?size=1&pretty"

# Or via API
curl "http://localhost:8000/search?size=5&min_risk=0.7"
```

---

### **STEP 6: Query and Search**

**Search high-risk URLs:**

```bash
# Search for high-risk URLs (risk_score >= 0.8)
curl "http://localhost:8000/search?min_risk=0.8&max_risk=1.0&size=10" | jq

# Expected: Returns URLs with risk_score between 0.8 and 1.0
```

**Search by region:**

```bash
# Search US region
curl "http://localhost:8000/search?region=US&size=10" | jq

# Search EU region with high risk
curl "http://localhost:8000/search?region=EU&min_risk=0.7&size=10" | jq
```

**Complex queries via Elasticsearch:**

```bash
# Count high-risk URLs by region
curl -X POST "http://localhost:9200/phish-global/_search?pretty" \
  -H 'Content-Type: application/json' \
  -d '{
    "size": 0,
    "aggs": {
      "by_region": {
        "terms": {
          "field": "region.keyword",
          "size": 10
        },
        "aggs": {
          "high_risk": {
            "filter": {
              "range": {
                "risk_score": {
                  "gte": 0.7
                }
              }
            }
          }
        }
      }
    }
  }'
```

---

### **STEP 7: Performance Metrics**

**Measure ingestion rate:**

```bash
# Time the ingestion process
time python3 generate_100k_data.py \
  --total 1000000 \
  --use-es \
  --batch-size 10000

# Expected: ~5-10 minutes for 1M records
# Throughput: ~2,000-3,000 records/second
```

**Check cluster health:**

```bash
# Cluster health
curl "http://localhost:9200/_cluster/health?pretty"

# Cluster stats
curl "http://localhost:9200/_cluster/stats?pretty" | jq '.indices.docs.count'
```

**API performance:**

```bash
# Test API response time
for i in {1..10}; do
  time curl -s http://localhost:8000/search?size=100 > /dev/null
done

# Expected: < 100ms per query
```

---

### **STEP 8: Visualization (Kibana)**

**If using Kibana:**

1. **Open Kibana**: http://localhost:5601 (local) or your cloud Kibana URL

2. **Create Index Pattern:**
   - Go to Stack Management → Index Patterns
   - Create pattern: `phish-*`
   - Time field: `timestamp`

3. **Create Visualizations:**
   - **Risk Score Distribution**: Histogram of risk_score
   - **Regional Distribution**: Pie chart by region
   - **High-Risk URLs Over Time**: Line chart (timestamp vs count where risk_score >= 0.7)
   - **Top Phishing URLs**: Table of URLs with highest risk_score

4. **Create Dashboard:**
   - Combine all visualizations
   - Set auto-refresh: 30 seconds

---

### **STEP 9: Verify Data Integrity**

**Check for duplicates:**

```bash
# Count unique URLs
curl -X POST "http://localhost:9200/phish-global/_search?pretty" \
  -H 'Content-Type: application/json' \
  -d '{
    "size": 0,
    "aggs": {
      "unique_urls": {
        "cardinality": {
          "field": "url.keyword"
        }
      }
    }
  }'

# Should return ~1,000,000 (or less if duplicates were skipped)
```

**Verify risk_score distribution:**

```bash
# Risk score statistics
curl -X POST "http://localhost:9200/phish-global/_search?pretty" \
  -H 'Content-Type: application/json' \
  -d '{
    "size": 0,
    "aggs": {
      "risk_stats": {
        "stats": {
          "field": "risk_score"
        }
      }
    }
  }'
```

---

### **STEP 10: Test End-to-End Flow**

**Complete workflow test:**

```bash
# 1. Generate a new URL
NEW_URL="http://test-phishing-$(date +%s).tk/login"

# 2. Submit via API
curl -X POST "http://localhost:8000/report" \
  -H "Content-Type: application/json" \
  -d "{
    \"url\": \"$NEW_URL\",
    \"region\": \"US\",
    \"use_ml_model\": false
  }"

# 3. Verify it was indexed
curl "http://localhost:8000/search?size=1" | jq '.results[] | select(.url == "'$NEW_URL'")'

# 4. Submit same URL again (should return existing)
curl -X POST "http://localhost:8000/report" \
  -H "Content-Type: application/json" \
  -d "{
    \"url\": \"$NEW_URL\",
    \"region\": \"US\"
  }" | jq '.existing'

# Should return: true
```

---

## 📈 **Expected Results**

### **Data Distribution:**
- **Total Records**: 1,000,000
- **US Region**: 500,000 (50%)
- **EU Region**: 300,000 (30%)
- **Asia Region**: 200,000 (20%)
- **Phishing URLs**: ~600,000 (risk_score ≥ 0.7)
- **Legitimate URLs**: ~400,000 (risk_score < 0.7)

### **Performance Metrics:**
- **Generation Time**: ~2-5 minutes
- **Ingestion Time**: ~5-10 minutes (via API) or ~3-5 minutes (direct ES)
- **Throughput**: 2,000-5,000 records/second
- **Storage**: ~200-300 MB (compressed)
- **Query Latency**: < 100ms (p50), < 500ms (p95)

### **Elasticsearch Stats:**
- **Indices**: 4 (phish-us, phish-eu, phish-asia, phish-global)
- **Shards**: 12-16 primary shards (3-4 per index)
- **Replicas**: 1 replica per shard
- **Cluster Status**: Green

---

## 🔍 **Troubleshooting**

### **Issue: Slow Ingestion**

**Solution:**
```bash
# Increase batch size
python3 generate_100k_data.py --total 1000000 --batch-size 10000

# Or use direct ES ingestion
python3 generate_100k_data.py --total 1000000 --use-es --batch-size 10000
```

### **Issue: Memory Errors**

**Solution:**
```bash
# Process in smaller chunks
python3 generate_100k_data.py --total 1000000 --batch-size 1000

# Or generate and save first, then load in batches
```

### **Issue: API Timeout**

**Solution:**
```bash
# Increase timeout in load script
# Or use direct ES ingestion (--use-es)
```

---

## ✅ **Verification Checklist**

- [ ] Elasticsearch indices created
- [ ] API server running
- [ ] 1M records generated
- [ ] Data ingested to ES
- [ ] Document counts verified
- [ ] Search queries working
- [ ] Performance metrics collected
- [ ] Data integrity verified
- [ ] End-to-end flow tested

---

## 🎯 **Quick Command Summary**

```bash
# 1. Setup
cd scripts && python3 setup_elasticsearch.py

# 2. Start API (Terminal 1)
cd backend && python3 -m uvicorn main_cloud_ready:app --port 8000

# 3. Generate & Ingest (Terminal 2)
cd scripts && python3 generate_100k_data.py --total 1000000 --use-es --batch-size 10000

# 4. Verify
curl http://localhost:8000/stats
curl "http://localhost:9200/_cat/indices/phish-*?v"

# 5. Query
curl "http://localhost:8000/search?min_risk=0.8&size=10"
```

---

## 📊 **Sample Output**

```
✅ Generated 1,000,000 reports
✅ Ingested to Elasticsearch
✅ Total documents: 1,000,000
✅ US: 500,000, EU: 300,000, Asia: 200,000
✅ High-risk URLs: 600,234 (60.0%)
✅ Average risk score: 0.523
✅ Ingestion time: 8m 32s
✅ Throughput: 1,923 records/second
```

---

**🎉 You've successfully demonstrated the PhishNChips system with 1 million records!**

