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
**Narration**: "Welcome to PhishNChips, a comprehensive distributed phishing intelligence platform designed to detect and analyze suspicious URLs in real-time. This system leverages a multi-layered architecture consisting of three key components: Elasticsearch Cloud for distributed data storage and querying across multiple regions, a FastAPI-based backend service that provides RESTful APIs for risk analysis and threat reporting, and a browser extension that integrates seamlessly with users' web browsing experience to provide instant threat detection. The platform uses machine learning models trained on phishing patterns to calculate risk scores, while also maintaining fault tolerance and high availability through distributed database principles."

**Commands to show**:
```bash
cd PhishNChips
ls -la
```

#### 0:15 - 0:30 | Docker Setup
**Screen**: Terminal
**Narration**: "Before we begin, we need to ensure our development environment is properly configured. First, let's verify that Docker is installed and running on our system. Docker provides containerization capabilities that allow us to package our application and its dependencies into isolated containers, ensuring consistent behavior across different environments. We'll also check Docker Compose, which enables us to define and run multi-container Docker applications using a simple YAML configuration file. This makes it easy to orchestrate our services, including the API backend and any local services we might need."

**Commands**:
```bash
docker --version
docker-compose --version
docker-compose ps
```

#### 0:30 - 0:45 | Start Docker Services
**Screen**: Terminal showing docker-compose up
**Narration**: "Now we'll start our services using Docker Compose. In a production cloud deployment scenario, we're using Elasticsearch Cloud, which is a managed service hosted in the cloud, so we only need to start our API service container locally. The API service will connect to the cloud-hosted Elasticsearch cluster using secure API keys and endpoints. This demonstrates the distributed nature of our system, where the compute layer runs locally while the data layer is distributed across cloud regions. If you're running a local development setup with a local Elasticsearch instance, you would start all services together. Let's watch as the containers initialize and the API service establishes its connection to the cloud infrastructure."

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
**Narration**: "Once the services have started, it's important to verify that everything is functioning correctly. We'll check the health endpoint, which is a standard REST endpoint that returns the current status of our API service. This endpoint confirms that the service is running, can connect to Elasticsearch, and is ready to handle requests. Additionally, FastAPI automatically generates an interactive API documentation interface using Swagger UI, which we can access through the browser. This documentation allows us to explore all available endpoints, understand their parameters, and even test them directly from the web interface, making development and testing much more convenient."

**Commands**:
```bash
curl http://localhost:8000/health | jq
```

**Browser**: Open http://localhost:8000/docs to show FastAPI Swagger UI

---

### **SECTION 2: API Server & Risk Scoring (1:00 - 2:00)**

#### 1:20 - 1:40 | Demonstrate Risk Score API
**Screen**: Browser (Swagger UI) or Terminal
**Narration**: "The core functionality of our platform is the risk analysis endpoint, which evaluates URLs and calculates a risk score. This endpoint accepts a URL as input and uses our trained machine learning model to analyze various features of the URL, such as its domain structure, presence of suspicious keywords, use of URL shorteners, HTTPS status, and many other indicators. The ML model has been trained on a dataset of known phishing URLs and legitimate websites, allowing it to identify patterns that are characteristic of phishing attempts. When we pass the use_ml parameter as true, the system will use the neural network model to generate a more accurate risk assessment. Let's test this with a known suspicious URL that mimics a legitimate payment service, which should trigger a high risk score."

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
**Narration**: "The API response contains comprehensive information about the analyzed URL. The risk score is a normalized value between 0 and 1, where 0 represents completely safe and 1 represents extremely dangerous. A score of 0.85 indicates that this URL is highly suspicious and likely a phishing attempt. The response also includes the method used for scoring - in this case, 'ml' indicates that our machine learning model was successfully used. Additionally, the response provides a detailed breakdown of all the features that were extracted and analyzed, such as whether the URL uses HTTPS, contains suspicious keywords like 'verify' or 'update', uses a suspicious top-level domain, or has other red flags. This transparency allows users and security analysts to understand why a particular URL was flagged, making the system not just accurate but also explainable."

**Highlight**: 
- `risk_score: 0.85`
- `method: "ml"`
- `features` object showing detected threats

---

### **SECTION 3: Browser Extension Demo (2:00 - 3:00)**

#### 2:00 - 2:15 | Load Extension
**Screen**: Chrome browser
**Narration**: "Now let's explore the browser extension component, which brings real-time threat detection directly into the user's browsing experience. The extension is built using standard Chrome extension APIs and integrates seamlessly with the browser's navigation system. When loaded, it monitors all page navigations and automatically analyzes URLs as users browse the web. The extension implements a hybrid approach to risk analysis: it first attempts to use the backend API with the machine learning model for the most accurate assessment, but if the backend is unavailable or the request fails, it gracefully falls back to a local rule-based analysis. This ensures that users always receive protection, even when offline or when the backend service is temporarily unavailable. This design demonstrates fault tolerance at the client level."

**Browser Actions**:
1. Open Chrome
2. Go to `chrome://extensions/`
3. Enable "Developer mode"
4. Click "Load unpacked"
5. Select `browser-extension` folder
6. Show extension icon in toolbar

#### 2:15 - 2:35 | Navigate to Suspicious Site
**Screen**: Browser with extension active
**Narration**: "As we navigate to a suspicious website, the extension's content script automatically detects the page load and triggers the analysis process. The extension makes an asynchronous request to our backend API, passing the current page URL for analysis. If the backend responds successfully, we receive a comprehensive risk assessment with the ML-calculated score. The extension then displays this information in a user-friendly popup interface. The popup shows a visual risk meter that provides immediate feedback about the threat level, color-coded status badges that quickly communicate whether the site is safe, requires caution, or is dangerous, and a detailed checklist of detected features that contributed to the risk score. This real-time analysis happens in the background without disrupting the user's browsing experience, providing protection without friction."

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
**Narration**: "The extension popup provides a comprehensive view of the security analysis. It displays the risk score as both a numerical percentage and a visual meter, making it easy for users to quickly assess the threat level. The detailed feature breakdown shows specific security indicators that were evaluated, such as whether the connection is secured with HTTPS, whether the domain contains suspicious keywords commonly used in phishing attacks, analysis of the top-level domain to identify potentially risky TLDs, detection of URL shorteners that can hide malicious destinations, and many other factors. Importantly, the extension also indicates the source of the analysis - whether it came from the backend ML model, the backend rule-based system, or the local fallback calculation. This transparency helps users understand the reliability of the assessment they're seeing."

**Highlight**:
- Risk percentage
- Feature checklist (HTTPS, suspicious keywords, etc.)
- Source indicator (backend-ml, backend-rule-based, or local)

#### 2:50 - 3:00 | Manual Analysis
**Screen**: Extension popup
**Narration**: "Beyond automatic analysis during browsing, the extension also provides a manual analysis feature. Users can enter any URL they want to check, whether it's from an email, a message, or any other source. This is particularly useful for analyzing links before clicking them, which is a best practice for security. When a user enters a URL and clicks analyze, the extension performs the same comprehensive risk assessment, checking the URL against our ML model and feature extraction algorithms. This proactive approach empowers users to verify suspicious links before they potentially expose themselves to phishing attacks, turning the extension into both a reactive protection tool and a proactive security verification service."

**Action**: 
- Enter a different URL in the extension
- Click "Analyze"
- Show results

---

### **SECTION 4: ES Cloud Storage (3:00 - 4:00)**

#### 3:00 - 3:15 | Report Threat Button
**Screen**: Extension popup
**Narration**: "One of the key features of our platform is the ability for users to contribute to the collective security intelligence by reporting threats they encounter. When a user identifies a suspicious or confirmed phishing URL, they can click the 'Report Threat' button in the extension popup. This action initiates a process that submits the URL, along with relevant metadata such as the current timestamp, user's geographic region, and browser information, to our distributed backend system. This crowdsourced approach to threat intelligence allows the platform to build a comprehensive database of known phishing URLs, which can then be used to protect other users. The reporting mechanism is designed to be quick and seamless, requiring just a single click from the user, while the backend handles all the complex processing and storage operations."

**Browser Action**:
1. Click "Report Threat" button
2. Show button state change to "Reporting..."
3. Show success message "Reported ✓"

#### 3:15 - 3:30 | API Processing
**Screen**: Terminal (uvicorn logs) or Browser (Network tab)
**Narration**: "When the report is submitted, the extension sends a POST request to our /report API endpoint. The backend API performs several important operations to process this report efficiently. First, it checks whether this URL already exists in our Elasticsearch database to avoid duplicate entries and unnecessary processing. If the URL is new, the API calculates or retrieves the risk score using our ML model, ensuring that every reported threat has an associated risk assessment. The API then determines the appropriate regional index based on the user's geographic location - we maintain separate indices for different regions like US, EU, and ASIA to optimize query performance and comply with data residency requirements. Finally, the report is indexed into both the regional index and a global index, with all the metadata properly structured. The system also handles replication across multiple nodes to ensure data durability and availability, which is a critical aspect of distributed database systems."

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
**Narration**: "The reported threat is now stored in our Elasticsearch Cloud infrastructure, which provides a distributed, scalable, and highly available storage solution. Elasticsearch Cloud manages the underlying infrastructure, including node provisioning, cluster management, and automatic scaling, allowing us to focus on our application logic. The data is organized into regional indices that are distributed across multiple nodes and regions, providing both geographic distribution for performance and redundancy for fault tolerance. Each document is automatically replicated to multiple nodes based on our replication factor configuration, ensuring that data remains available even if individual nodes fail. Let's verify that our report was successfully saved by querying the Elasticsearch cluster. We can check the cluster health to see the status of all nodes, examine the indices to see document counts and storage sizes, and perform searches to retrieve our specific report. This demonstrates the distributed nature of our database system and how queries can be executed across multiple nodes in parallel for optimal performance."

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
**Narration**: "Each document stored in Elasticsearch contains a rich set of information that enables comprehensive threat intelligence analysis. The document includes the reported URL itself, the calculated risk score which indicates the severity of the threat, the geographic region where the report originated, a precise timestamp of when the threat was reported, the user agent string which provides information about the browser and device used, and additional metadata that can include IP addresses, referrer information, and other contextual data. This structured data format allows for powerful querying capabilities - we can search by URL, filter by risk score thresholds, aggregate reports by region, analyze trends over time, and perform complex boolean queries that combine multiple criteria. The data is automatically replicated across multiple nodes in the cluster according to our replication configuration, typically with a replication factor that ensures each document exists on at least two nodes. This replication strategy provides fault tolerance, meaning that if one node fails, the data remains accessible from replica nodes, and the system can continue operating without data loss or service interruption."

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
**Narration**: "Now let's evaluate the performance characteristics of our distributed system using our comprehensive benchmark suite. Performance testing is crucial for understanding how the system behaves under load and ensuring it can handle real-world usage patterns. We'll start by testing system throughput, which measures how many requests the system can process per second. This is a critical metric for distributed systems because it indicates the system's capacity to scale and handle concurrent users. Our benchmark script can run in two modes: single-client mode for baseline measurements, and multi-client mode that simulates multiple users making concurrent requests, which better represents real-world scenarios. The script measures not just the raw request rate, but also tracks success rates, error rates, and response latencies, giving us a complete picture of system performance. We'll run tests with different batch sizes and total request counts to see how the system performs under various load conditions."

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
**Narration**: "Our performance monitoring tool provides real-time visibility into the health and performance of our distributed system. This is essential for operational monitoring and troubleshooting in production environments. The monitor continuously polls the Elasticsearch cluster to gather metrics about cluster health status, which indicates whether all nodes are operational and the cluster is functioning normally. It tracks query latency metrics, including average response times and percentile breakdowns like p50, p95, and p99, which help us understand the distribution of response times and identify potential performance bottlenecks. The monitor also tracks request rates, showing how many queries are being processed per second, and monitors resource utilization such as CPU, memory, and disk usage across cluster nodes. This comprehensive monitoring enables proactive detection of issues before they impact users, and provides the data needed to make informed decisions about scaling and optimization. The metrics are displayed in a live dashboard format that updates in real-time, making it easy to observe system behavior during load tests or normal operation."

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
**Narration**: "Fault tolerance is one of the most critical aspects of distributed database systems, and our platform is designed to handle failures gracefully without losing data or interrupting service. Our fault tolerance demonstration script simulates various failure scenarios to prove that the system maintains data availability and integrity even when components fail. The demonstration runs through multiple phases: first, it establishes baseline metrics to understand normal system behavior, then it analyzes the replication configuration to verify that data is properly distributed across nodes. Next, it simulates a node failure scenario, which could represent hardware failures, network partitions, or other infrastructure issues. During the failure, the system should continue operating using replica nodes, and all data should remain accessible. Finally, the script verifies recovery by checking that when the failed node is restored, it automatically synchronizes with the cluster and resumes normal operation. Throughout this process, the system maintains zero data loss - every document that was indexed before the failure remains available, and all operations continue to succeed. This demonstrates the resilience and reliability that are essential for production-grade distributed systems."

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
**Narration**: "In addition to throughput and fault tolerance testing, we have specialized measurement scripts that evaluate specific aspects of distributed database performance. The query latency measurement script analyzes how quickly the system responds to various types of queries, including simple lookups, complex boolean queries, and aggregations. This is important because query performance directly impacts user experience. The replication lag measurement script evaluates the time it takes for data written to one node to be replicated to other nodes in the cluster. Low replication lag is crucial for maintaining data consistency and ensuring that all users see the same data regardless of which node handles their request. The horizontal scalability measurement script tests how the system performs as we add more nodes to the cluster, measuring whether throughput increases linearly with additional resources, which is a key characteristic of well-designed distributed systems. The data availability measurement script verifies that data remains accessible under various failure scenarios, and the dashboard latency script measures the end-to-end performance from user request to response display. Together, these scripts provide comprehensive validation of the distributed database concepts we've implemented, including replication, sharding, consistency, and availability. The results from these tests demonstrate that our platform meets the performance and reliability requirements expected from enterprise-grade distributed systems."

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

