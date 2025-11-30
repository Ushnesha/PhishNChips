# PhishNChips 5-Minute Screen Recording Script

## Pre-Recording Setup
- **Screen Recording Tool**: Use QuickTime (Mac), OBS Studio, or similar
- **Resolution**: 1920x1080 recommended
- **Audio**: Enable microphone for narration
- **Browser**: Chrome with extension loaded
- **Terminal**: Use iTerm2 or Terminal with large font (14-16pt)

---

## TIMELINE: 5 Minutes Total

### **SECTION 1: Setup & Installation (0:00 - 1:00)**

#### 0:00 - 0:15 | Show Project Structure
**Screen**: File explorer showing project directory
**Narration**: "This is the PhishNChips distributed phishing intelligence platform. It uses Elasticsearch Cloud, FastAPI backend, and a browser extension for real-time threat detection."

**Commands to show**:
```bash
cd PhishNChips
ls -la
```

#### 0:15 - 0:30 | Docker Setup
**Screen**: Terminal
**Narration**: "First, let's check Docker is running and start the services using Docker Compose."

**Commands**:
```bash
docker --version
docker-compose --version
docker-compose ps
```

#### 0:30 - 0:45 | Start Docker Services
**Screen**: Terminal showing docker-compose up
**Narration**: "Starting the Elasticsearch cluster and API service. For cloud deployment, we only need the API service since Elasticsearch is hosted in the cloud."

**Commands**:
```bash
# If using cloud ES:
docker-compose up api-service -d

# If using local ES:
docker-compose up -d

# Show logs
docker-compose logs -f api-service
```

**Wait 10-15 seconds for services to start**

#### 0:45 - 1:00 | Verify Services
**Screen**: Terminal + Browser
**Narration**: "Let's verify the API is running and check the health endpoint."

**Commands**:
```bash
curl http://localhost:8000/health | jq
```

**Browser**: Open http://localhost:8000/docs to show FastAPI Swagger UI

---

### **SECTION 2: API Server & Risk Scoring (1:00 - 2:00)**

#### 1:00 - 1:20 | Start API with Uvicorn (Alternative)
**Screen**: Terminal
**Narration**: "Alternatively, we can run the API directly with uvicorn for development. This shows the FastAPI application starting."

**Commands**:
```bash
cd backend
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Show**: Terminal output showing "Application startup complete" and "Uvicorn running on http://0.0.0.0:8000"

#### 1:20 - 1:40 | Demonstrate Risk Score API
**Screen**: Browser (Swagger UI) or Terminal
**Narration**: "The API has an /analyze endpoint that calculates risk scores using our ML model. Let's test it with a suspicious URL."

**Browser Action**: 
- Go to http://localhost:8000/docs
- Click on GET /analyze
- Click "Try it out"
- Enter URL: `https://paypal-verify-account.tk/login`
- Click "Execute"

**OR Terminal**:
```bash
curl "http://localhost:8000/analyze?url=https://paypal-verify-account.tk/login&use_ml=true" | jq
```

**Show**: Response with risk_score, features, and method (ml or rule-based)

#### 1:40 - 2:00 | Show API Response Details
**Screen**: Browser/Terminal showing JSON response
**Narration**: "The API returns a risk score between 0 and 1, along with extracted features. Notice it used the ML model for scoring. The score of 0.85 indicates this is highly suspicious."

**Highlight**: 
- `risk_score: 0.85`
- `method: "ml"`
- `features` object showing detected threats

---

### **SECTION 3: Browser Extension Demo (2:00 - 3:00)**

#### 2:00 - 2:15 | Load Extension
**Screen**: Chrome browser
**Narration**: "Now let's see the browser extension in action. The extension automatically analyzes URLs and can use the backend ML model when available."

**Browser Actions**:
1. Open Chrome
2. Go to `chrome://extensions/`
3. Enable "Developer mode"
4. Click "Load unpacked"
5. Select `browser-extension` folder
6. Show extension icon in toolbar

#### 2:15 - 2:35 | Navigate to Suspicious Site
**Screen**: Browser with extension active
**Narration**: "When we navigate to a suspicious website, the extension automatically analyzes it using the hybrid approach - trying the backend API first, then falling back to local calculation."

**Browser Actions**:
1. Navigate to: `https://paypal-verify-account.tk/login` (or use a test URL)
2. Click extension icon
3. Show popup with:
   - Risk score displayed
   - Status badge (Safe/Warning/Dangerous)
   - Risk meter visualization
   - Detected features list

**Terminal**: Show API logs if running uvicorn directly
```bash
# In uvicorn terminal, you should see:
# INFO: GET /analyze?url=...
```

#### 2:35 - 2:50 | Show Extension Features
**Screen**: Extension popup
**Narration**: "The extension shows detailed analysis including HTTPS status, suspicious keywords, TLD analysis, and more. The risk score is calculated in real-time."

**Highlight**:
- Risk percentage
- Feature checklist (HTTPS, suspicious keywords, etc.)
- Source indicator (backend-ml, backend-rule-based, or local)

#### 2:50 - 3:00 | Manual Analysis
**Screen**: Extension popup
**Narration**: "Users can also manually analyze any URL by entering it in the extension popup."

**Action**: 
- Enter a different URL in the extension
- Click "Analyze"
- Show results

---

### **SECTION 4: ES Cloud Storage (3:00 - 4:00)**

#### 3:00 - 3:15 | Report Threat Button
**Screen**: Extension popup
**Narration**: "When a user identifies a threat, they can click 'Report Threat' to submit it to our distributed backend."

**Browser Action**:
1. Click "Report Threat" button
2. Show button state change to "Reporting..."
3. Show success message "Reported ✓"

#### 3:15 - 3:30 | API Processing
**Screen**: Terminal (uvicorn logs) or Browser (Network tab)
**Narration**: "The extension sends a POST request to the /report endpoint. The API checks if the URL already exists in Elasticsearch, calculates risk score if needed, and stores it in the cloud."

**Terminal**: Show uvicorn logs
```bash
# You should see:
# INFO: POST /report
# INFO: ML model calculated risk_score: 0.850 for new URL
# INFO: Indexed new report to phish-us
```

**Browser DevTools**:
- Open Network tab
- Show POST request to `/report`
- Show request payload
- Show response with status and document ID

#### 3:30 - 3:45 | Elasticsearch Cloud Storage
**Screen**: Terminal or Kibana
**Narration**: "The report is stored in Elasticsearch Cloud across regional indices. Let's verify it was saved."

**Commands**:
```bash
# Check if document exists in the global index
curl -s -X POST "$ENDPOINT/phish-global/_search" \
  -H "Authorization: ApiKey $API_KEY" \
  -H "Content-Type: application/json" \
  -d "{
    \"query\": {
      \"term\": {
        \"url\": \"$NEW_URL\"
      }
    },
    \"size\": 1
  }" | jq 'if .hits.total.value > 0 then .hits.hits[0]._source else "NOT FOUND" end'

# Get cluster health
curl -X GET "$ENDPOINT/_cluster/health?pretty" \
  -H "Authorization: ApiKey $API_KEY"

# Get node details
curl -X GET "$ENDPOINT/_cat/nodes?v&h=name,ip,node.role,heap.percent,ram.percent,cpu" \
  -H "Authorization: ApiKey $API_KEY"

# Get indices details
curl -X GET "$ENDPOINT/_cat/indices?v&h=index,health,status,pri,rep,docs.count,store.size" \
  -H "Authorization: ApiKey $API_KEY"

# Search US region
curl -X GET "$ENDPOINT/phish-us/_search?size=10" \
  -H "Authorization: ApiKey $API_KEY" | jq

# Search EU region with high risk
curl -X POST "$ENDPOINT/phish-global/_search" \
  -H "Authorization: ApiKey $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "query": {
      "bool": {
        "must": [
          {"term": {"region": "EU"}},
          {"range": {"risk_score": {"gte": 0.7}}}
        ]
      }
    },
    "size": 10,
    "sort": [{"risk_score": "desc"}, {"timestamp": "desc"}]
  }' | jq


```

**Kibana** (if available):
- Navigate to Dev Tools
- Run query: `GET phish-global/_search?q=url:*paypal*`
- Show document with all fields

#### 3:45 - 4:00 | Show Document Structure
**Screen**: Terminal/Kibana showing JSON document
**Narration**: "Each report includes the URL, risk score, region, timestamp, user agent, and metadata. The data is replicated across nodes for fault tolerance."

**Highlight**:
- `_id`: Document ID
- `url`: Reported URL
- `risk_score`: Calculated score
- `region`: Geographic region (US/EU/ASIA)
- `timestamp`: When it was reported
- `metadata`: Additional context

---

### **SECTION 5: Metrics & Performance (4:00 - 5:00)**

#### 4:00 - 4:15 | Throughput Benchmark
**Screen**: Terminal
**Narration**: "Let's demonstrate system performance using our benchmark scripts. First, we'll test throughput with multiple concurrent requests."

**Commands**:
```bash
# using single client
python3 scripts/benchmark_throughput.py \
  --mode single \
  --total 10000 \
  --batch-size 1000 \
  --api-url http://localhost:8000

# For Multiple Clients (5)
python3 scripts/benchmark_throughput.py \
  --mode multi \
  --total 50000 \
  --clients 5 \
  --batch-size 1000 \
  --api-url http://localhost:8000
```

**Show**: 
- Real-time progress
- Final metrics: requests/sec, avg latency, success rate
- Output JSON file

#### 4:15 - 4:30 | Performance Monitor
**Screen**: Terminal
**Narration**: "The performance monitor tracks system metrics in real-time, showing cluster health, query latency, and throughput."

**Commands**:
```bash
python3 scripts/performance_monitor.py
```

**Show**:
- Live metrics dashboard
- Cluster status
- Request rates
- Latency percentiles

#### 4:30 - 4:45 | Fault Tolerance Demo
**Screen**: Terminal
**Narration**: "Our fault tolerance demonstration shows how the system handles node failures while maintaining data availability and zero data loss."

**Commands**:
```bash
python3 fault_tolerance_demo_script.py --api-url http://localhost:8000
```

**Show**:
- Phase 1: Baseline metrics
- Phase 2: Replication analysis
- Phase 3: Simulated failure
- Phase 4: Recovery verification
- Results JSON file

#### 4:45 - 5:00 | Measurement Scripts Summary
**Screen**: Terminal showing results
**Narration**: "We also have measurement scripts for query latency, replication lag, and horizontal scalability. These demonstrate the distributed database concepts."

**Commands** (quick demo):
```bash
# Show available measurement scripts
ls -1 scripts/measure_*.py

# Query latency test
python3 scripts/measure_query_latency.py --api-url http://localhost:8000 --queries 100

# Replication Lag test
python scripts/measure_replication_lag.py

# Data Availability test
python3 scripts/measure_data_availability.py --scenario all --duration 120

# Dashboard Latency test
python3 scripts/measure_dashboard_latency.py
```

**Show**: 
- Summary statistics
- Percentile breakdowns
- Performance graphs (if generated)

---

## POST-RECORDING CHECKLIST

### Files to Show in Results:
1. `throughput_benchmark_results.json` - Throughput metrics
2. `fault_tolerance_cloud_demo_*.json` - Fault tolerance results
3. `query_latency_results.json` - Query performance
4. `replication_lag_results.json` - Replication metrics
5. `scalability_results_*.json` - Scalability test results

### Key Points to Emphasize:
- ✅ Hybrid risk scoring (backend ML + local fallback)
- ✅ Real-time threat detection in browser
- ✅ Distributed storage in ES Cloud
- ✅ Fault tolerance with replication
- ✅ High throughput and low latency
- ✅ Zero data loss during failures

### Editing Tips:
- Add text overlays for key metrics
- Zoom in on important code sections
- Add arrows/annotations for UI elements
- Include transition effects between sections
- Add background music (optional, low volume)

---

## QUICK REFERENCE COMMANDS

```bash
# Start services
docker-compose up api-service -d

# Start API with uvicorn
cd backend && python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Test analyze endpoint
curl "http://localhost:8000/analyze?url=https://suspicious-site.tk/login&use_ml=true" | jq

# Run benchmarks
python3 scripts/benchmark_throughput.py --api-url http://localhost:8000 --total-reports 1000
python3 scripts/fault_tolerance_demo_script.py --api-url http://localhost:8000
python3 scripts/performance_monitor.py --api-url http://localhost:8000 --duration 30
python3 scripts/measure_query_latency.py --api-url http://localhost:8000 --queries 100
```

---

## TEST URLS FOR DEMO

Use these URLs for testing:
- `https://paypal-verify-account.tk/login` (High risk)
- `https://amazon-update-payment.cf/secure` (High risk)
- `https://192.168.1.100/login` (IP address - suspicious)
- `https://bit.ly/suspicious-link` (URL shortener)
- `https://google.com` (Low risk - legitimate)

---

**Total Runtime**: ~5 minutes
**Recommended**: Practice run once before recording
**Backup Plan**: Have screenshots ready in case of errors

