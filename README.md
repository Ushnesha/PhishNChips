# PhishNChips - Distributed Phishing Intelligence Platform

A comprehensive distributed system for detecting, analyzing, and reporting phishing threats in real-time. PhishNChips combines machine learning-based risk scoring, distributed database storage, and browser extension integration to provide a scalable, fault-tolerant phishing intelligence platform.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [Browser Extension](#browser-extension)
- [Testing & Benchmarking](#testing--benchmarking)
- [Project Structure](#project-structure)
- [Common Commands](#common-commands)
- [Troubleshooting](#troubleshooting)

## 🎯 Overview

PhishNChips is a distributed phishing intelligence platform that:

- **Analyzes URLs** using machine learning models and rule-based heuristics
- **Stores threat data** in Elasticsearch Cloud with regional distribution
- **Provides real-time protection** through a browser extension
- **Scales horizontally** to handle high throughput
- **Maintains fault tolerance** with data replication across nodes
- **Supports crowdsourced reporting** for collective threat intelligence

## 🏗️ Architecture

The platform consists of three main components:

### 1. **Backend API Service** (FastAPI)
- RESTful API for URL analysis and threat reporting
- Machine learning model for risk scoring (TensorFlow/Keras)
- Rule-based fallback scoring system
- Elasticsearch integration for distributed storage
- Supports both cloud and local Elasticsearch deployments

### 2. **Elasticsearch Cloud** (Distributed Database)
- Regional indices: `phish-us`, `phish-eu`, `phish-asia`
- Global index: `phish-global` for cross-region queries
- Automatic replication for fault tolerance
- Horizontal scaling capabilities

### 3. **Browser Extension** (Chrome)
- Real-time URL analysis as users browse
- Hybrid approach: backend ML model with local fallback
- Threat reporting interface
- Visual risk indicators and detailed analysis

## ✨ Features

- **Hybrid Risk Scoring**: ML model (TensorFlow) + rule-based heuristics
- **Distributed Storage**: Regional indices with global aggregation
- **Fault Tolerance**: Data replication ensures zero data loss
- **Real-time Analysis**: Browser extension provides instant protection
- **High Throughput**: Bulk operations and concurrent processing
- **Scalability**: Horizontal scaling with Elasticsearch Cloud
- **RESTful API**: Comprehensive API with Swagger documentation
- **Performance Monitoring**: Built-in metrics and benchmarking tools

## 📦 Prerequisites

Before you begin, ensure you have the following installed:

- **Python 3.8+** with pip
- **Docker** and **Docker Compose** (for local development)
- **Node.js** (optional, for browser extension development)
- **Chrome Browser** (for extension testing)
- **Elasticsearch Cloud Account** (for cloud deployment) OR **Local Elasticsearch** (for local development)

## 🚀 Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd PhishNChips
```

### 2. Install Python Dependencies

```bash
# Install backend dependencies
pip install -r backend/requirements.txt

# Install script dependencies (if running benchmarks)
pip install -r scripts/requirements.txt
```

### 3. Set Up Environment Variables

Create a `.env` file in the project root (or in the `backend/` directory):

```bash
# Deployment Type: 'cloud' or 'local'
DEPLOYMENT_TYPE=cloud

# Elasticsearch Cloud Configuration (for cloud deployment)
ELASTIC_CLOUD_ID=your-cloud-id-here
ELASTIC_API_KEY=your-api-key-here
# OR use username/password:
# ELASTIC_USER=elastic
# ELASTIC_PASSWORD=your-password

# Local Elasticsearch (for local deployment)
ELASTICSEARCH_HOSTS=http://elasticsearch-us:9200,http://elasticsearch-eu:9200,http://elasticsearch-asia:9200

# API Configuration
API_PORT=8000
API_HOST=0.0.0.0
API_RELOAD=false

# Elasticsearch Connection Settings
ES_REQUEST_TIMEOUT=30
ES_MAX_RETRIES=3
ES_RETRY_ON_TIMEOUT=true

# CORS (for browser extension)
CORS_ORIGINS=*
```

### 4. Load Browser Extension

1. Open Chrome and navigate to `chrome://extensions/`
2. Enable "Developer mode" (toggle in top-right)
3. Click "Load unpacked"
4. Select the `browser-extension/` directory
5. The extension icon should appear in your toolbar

## ⚙️ Configuration

### Cloud Deployment (Recommended)

For production use with Elasticsearch Cloud:

1. Set `DEPLOYMENT_TYPE=cloud` in `.env`
2. Provide `ELASTIC_CLOUD_ID` and `ELASTIC_API_KEY`
3. Start only the API service:
   ```bash
   docker-compose up api-service -d
   ```

### Local Deployment (Development)

For local development with Docker:

1. Set `DEPLOYMENT_TYPE=local` in `.env`
2. Start all services (Elasticsearch cluster + API):
   ```bash
   docker-compose --profile local up -d
   ```

### Direct Python Execution

Run the API directly without Docker:

```bash
cd backend
python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

## 🏃 Running the Application

### Using Docker Compose

**Start services:**
```bash
# Cloud deployment (API only)
docker-compose up api-service -d

# Local deployment (all services)
docker-compose --profile local up -d
```

**Check service status:**
```bash
docker-compose ps
```

**View logs:**
```bash
docker-compose logs -f api-service
```

**Stop services:**
```bash
docker-compose down
```

### Using Makefile

```bash
# Quick start (local deployment)
make quick-start

# Start services
make start

# Stop services
make stop

# View logs
make logs

# Setup Elasticsearch indices
make setup-es

# Generate test data
make generate-data
```

### Verify Installation

1. **Check API health:**
   ```bash
   curl http://localhost:8000/health | jq
   ```

2. **Access API documentation:**
   Open http://localhost:8000/docs in your browser

3. **Test URL analysis:**
   ```bash
   curl "http://localhost:8000/analyze?url=https://paypal-verify-account.tk/login&use_ml=true" | jq
   ```

## 📚 API Documentation

### Base URL
- Local: `http://localhost:8000`
- Interactive docs: `http://localhost:8000/docs`

### Key Endpoints

#### 1. Health Check
```bash
GET /health
```
Returns cluster health and service status.

#### 2. Analyze URL
```bash
GET /analyze?url=<URL>&use_ml=true
```
Analyzes a URL and returns risk score without storing it.

**Example:**
```bash
curl "http://localhost:8000/analyze?url=https://suspicious-site.tk/login&use_ml=true" | jq
```

**Response:**
```json
{
  "url": "https://suspicious-site.tk/login",
  "risk_score": 0.85,
  "features": {
    "hasHTTPS": true,
    "isIPAddress": false,
    "hasSuspiciousKeyword": true,
    "hasSuspiciousTLD": true,
    ...
  },
  "method": "ml",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

#### 3. Report Threat
```bash
POST /report
Content-Type: application/json

{
  "url": "https://suspicious-site.tk/login",
  "region": "US",
  "use_ml_model": true
}
```
Submits a phishing report to the database.

#### 4. Bulk Report
```bash
POST /report/bulk
Content-Type: application/json

{
  "reports": [
    {"url": "...", "region": "US", "use_ml_model": true},
    ...
  ]
}
```
Submits multiple reports in a single request (up to 5000).

#### 5. Search Reports
```bash
GET /search?q=<query>&region=US&min_risk=0.7&size=100
```
Searches stored phishing reports.

#### 6. Statistics
```bash
GET /stats
```
Returns aggregate statistics about stored reports.

#### 7. Cluster Health
```bash
GET /cluster/health
```
Returns Elasticsearch cluster health information.

## 🌐 Browser Extension

### Features

- **Automatic Analysis**: Analyzes URLs as you browse
- **Manual Analysis**: Enter any URL to check
- **Threat Reporting**: One-click reporting to the database
- **Visual Indicators**: Color-coded risk levels and meters
- **Feature Breakdown**: Detailed analysis of detected threats

### Usage

1. **Automatic Analysis:**
   - Navigate to any website
   - Click the extension icon
   - View risk score and analysis

2. **Manual Analysis:**
   - Click extension icon
   - Enter URL in the input field
   - Click "Analyze"

3. **Report Threat:**
   - After analysis, click "Report Threat"
   - Report is submitted to the backend

### Extension Configuration

The extension automatically connects to `http://localhost:8000` by default. To change the API endpoint, edit `browser-extension/background.js`:

```javascript
const API_BASE_URL = 'http://your-api-url:8000';
```

## 🧪 Testing & Benchmarking

### Performance Benchmarks

**Throughput Test:**
```bash
python3 scripts/benchmark_throughput.py \
  --mode multi \
  --total 50000 \
  --clients 5 \
  --batch-size 1000 \
  --api-url http://localhost:8000
```

**Query Latency:**
```bash
python3 scripts/measure_query_latency.py \
  --api-url http://localhost:8000 \
  --queries 100
```

**Replication Lag:**
```bash
python3 scripts/measure_replication_lag.py
```

**Fault Tolerance:**
```bash
python3 scripts/fault_tolerance_demo_script.py \
  --api-url http://localhost:8000
```

**Performance Monitor:**
```bash
python3 scripts/performance_monitor.py \
  --api-url http://localhost:8000 \
  --duration 60
```

### Data Generation

**Generate test data:**
```bash
python3 scripts/generate_data.py \
  --count 1000 \
  --send \
  --balanced
```

**Load from file:**
```bash
python3 scripts/load_from_file.py \
  --file scripts/data_1m.json \
  --api-url http://localhost:8000
```

### Setup Elasticsearch

**Initialize indices and templates:**
```bash
python3 scripts/setup_elasticsearch.py \
  --template config/elasticsearch_template.json
```

## 📁 Project Structure

```
PhishNChips/
├── backend/                 # FastAPI backend service
│   ├── main.py             # Main API application
│   ├── config.py           # Configuration management
│   ├── requirements.txt    # Python dependencies
│   ├── Dockerfile          # Docker image definition
│   └── models/             # ML model files
│       ├── phishing_nn_model.h5
│       └── scaler.pkl
│
├── browser-extension/       # Chrome extension
│   ├── manifest.json       # Extension manifest
│   ├── popup.html          # Extension popup UI
│   ├── popup.js            # Popup logic
│   ├── background.js       # Background service worker
│   ├── content.js          # Content script
│   └── icons/              # Extension icons
│
├── scripts/                # Utility and test scripts
│   ├── benchmark_throughput.py
│   ├── measure_query_latency.py
│   ├── measure_replication_lag.py
│   ├── fault_tolerance_demo_script.py
│   ├── performance_monitor.py
│   ├── generate_data.py
│   └── setup_elasticsearch.py
│
├── config/                 # Configuration files
│   ├── elasticsearch_template.json
│   ├── kibana_dashboards.ndjson
│   └── ml_inference_pipeline.json
│
├── docker-compose.yml      # Docker Compose configuration
├── Makefile               # Common commands
├── README.md              # This file
└── SCREEN_RECORDING_SCRIPT.md  # Demo script
```

## 🔧 Common Commands

### Docker Commands

```bash
# Start API service (cloud)
docker-compose up api-service -d

# Start all services (local)
docker-compose --profile local up -d

# View logs
docker-compose logs -f api-service

# Stop services
docker-compose down

# Rebuild and restart
docker-compose up --build -d
```

### API Testing

```bash
# Health check
curl http://localhost:8000/health | jq

# Analyze URL
curl "http://localhost:8000/analyze?url=https://example.com&use_ml=true" | jq

# Report threat
curl -X POST http://localhost:8000/report \
  -H "Content-Type: application/json" \
  -d '{"url": "https://suspicious.tk", "region": "US", "use_ml_model": true}' | jq

# Search reports
curl "http://localhost:8000/search?q=paypal&min_risk=0.7" | jq

# Get statistics
curl http://localhost:8000/stats | jq
```

### Elasticsearch Cloud Commands

```bash
# Set environment variables
export ENDPOINT="https://your-cluster-id.es.region.cloud.es.io:9243"
export API_KEY="your-api-key-here"

# List indices
curl -X GET "$ENDPOINT/_cat/indices/phish*?v" \
  -H "Authorization: ApiKey $API_KEY"

# Get index details
curl -X GET "$ENDPOINT/phish-global/_stats?pretty" \
  -H "Authorization: ApiKey $API_KEY"

# Search documents
curl -X POST "$ENDPOINT/phish-global/_search" \
  -H "Authorization: ApiKey $API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"query": {"match_all": {}}, "size": 10}' | jq

# Cluster health
curl -X GET "$ENDPOINT/_cluster/health?pretty" \
  -H "Authorization: ApiKey $API_KEY"
```

### Makefile Commands

```bash
make help          # Show all available commands
make setup         # Install dependencies
make start         # Start all services
make stop          # Stop all services
make logs          # View logs
make setup-es      # Setup Elasticsearch indices
make generate-data # Generate test data
make test-fault    # Run fault tolerance tests
make test-scale    # Run scalability tests
```

## 🐛 Troubleshooting

### API Not Starting

**Issue:** API service fails to start

**Solutions:**
1. Check Elasticsearch connection:
   ```bash
   curl http://localhost:8000/health
   ```

2. Verify environment variables:
   ```bash
   docker-compose exec api-service env | grep ELASTIC
   ```

3. Check logs:
   ```bash
   docker-compose logs api-service
   ```

### Extension Not Working

**Issue:** Browser extension shows errors

**Solutions:**
1. Check API is running: `curl http://localhost:8000/health`
2. Verify CORS settings in `backend/main.py`
3. Check browser console: `chrome://extensions/` → Extension → "Inspect views: service worker"
4. Ensure API URL is correct in `background.js`

### Elasticsearch Connection Issues

**Issue:** Cannot connect to Elasticsearch

**Solutions:**
1. **Cloud Deployment:**
   - Verify `ELASTIC_CLOUD_ID` and `ELASTIC_API_KEY` in `.env`
   - Check API key permissions in Elasticsearch Cloud console
   - Test connection:
     ```bash
     curl -X GET "$ENDPOINT/_cluster/health" \
       -H "Authorization: ApiKey $API_KEY"
     ```

2. **Local Deployment:**
   - Ensure Elasticsearch containers are running:
     ```bash
     docker-compose ps
     ```
   - Check Elasticsearch logs:
     ```bash
     docker-compose logs elasticsearch-us
     ```
   - Verify network connectivity:
     ```bash
     curl http://localhost:9200/_cluster/health
     ```

### ML Model Not Loading

**Issue:** ML model errors or fallback to rule-based

**Solutions:**
1. Check model file exists: `ls backend/models/phishing_nn_model.h5`
2. Verify TensorFlow is installed: `pip list | grep tensorflow`
3. Check logs for model loading errors
4. Train model if missing:
   ```bash
   python3 backend/train_ml_model.py
   ```

### Performance Issues

**Issue:** Slow API responses or timeouts

**Solutions:**
1. Check Elasticsearch cluster health
2. Monitor resource usage: `docker stats`
3. Increase timeout settings in `config.py`
4. Use bulk endpoints for multiple reports
5. Check network latency to Elasticsearch Cloud

### Data Not Appearing

**Issue:** Reports not showing in searches

**Solutions:**
1. Verify indexing succeeded (check API response)
2. Wait for index refresh (default: 1 second)
3. Check correct index name (region-specific vs global)
4. Verify search query syntax
5. Check Elasticsearch index status:
   ```bash
   curl "$ENDPOINT/_cat/indices/phish*?v" \
     -H "Authorization: ApiKey $API_KEY"
   ```

## 📝 Additional Resources

- **API Documentation**: http://localhost:8000/docs (Swagger UI)
- **Elasticsearch Cloud Console**: https://cloud.elastic.co
- **FastAPI Documentation**: https://fastapi.tiangolo.com
- **Chrome Extension Docs**: https://developer.chrome.com/docs/extensions

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## 📄 License

[Add your license information here]

## 👥 Authors

[Add author information here]

---

**Note:** This is a distributed systems project demonstrating concepts like replication, fault tolerance, horizontal scaling, and distributed database operations. For production use, ensure proper security measures, authentication, and monitoring are in place.

