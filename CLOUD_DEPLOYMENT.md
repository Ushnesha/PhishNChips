# Migrating to Cloud Elasticsearch

This guide explains how to migrate from local Docker-based Elasticsearch to cloud-hosted Elasticsearch.

---

## ☁️ Cloud Options

### Option 1: Elastic Cloud (Recommended - Easiest)
- **Provider:** Official Elasticsearch cloud service
- **Pros:** Fully managed, automatic updates, built-in security
- **Cons:** Cost (~$50-200/month for dev cluster)
- **URL:** https://cloud.elastic.co

### Option 2: AWS OpenSearch Service
- **Provider:** Amazon Web Services
- **Pros:** AWS ecosystem integration, managed service
- **Cons:** Slightly different from vanilla Elasticsearch
- **URL:** https://aws.amazon.com/opensearch-service/

### Option 3: Self-Hosted on Cloud VMs
- **Provider:** AWS EC2, GCP Compute Engine, Azure VMs
- **Pros:** Full control, can optimize costs
- **Cons:** Need to manage everything yourself
- **Complexity:** High

---

## 🚀 Quick Migration Guide (Elastic Cloud)

### Step 1: Create Elastic Cloud Deployment

1. Sign up at https://cloud.elastic.co (14-day free trial)
2. Create a new deployment:
   - **Cloud Provider:** AWS/GCP/Azure
   - **Region:** Choose based on your users (e.g., us-east-1)
   - **Version:** 8.11.x (match your local version)
   - **Size:** Start with 4GB RAM per node
   - **Availability Zones:** Multi-zone for high availability

3. **Save these credentials:**
   - Cloud ID: `phishnchips:dXMtZWFzdC0xLmF3cy5mb3VuZC5pbyQ...`
   - Username: `elastic`
   - Password: (generated password)
   - Elasticsearch endpoint: `https://xxxxx.es.us-east-1.aws.found.io:9243`
   - Kibana endpoint: `https://xxxxx.kb.us-east-1.aws.found.io:9243`

---

## 📝 Code Changes Required

### Change 1: Backend Configuration

**File:** `backend/config.py`

```python
# BEFORE (Local)
import os

ELASTICSEARCH_HOSTS = os.getenv(
    'ELASTICSEARCH_HOSTS',
    'http://elasticsearch-us:9200,http://elasticsearch-eu:9200,http://elasticsearch-asia:9200'
).split(',')

API_PORT = int(os.getenv('API_PORT', 8000))
```

```python
# AFTER (Cloud)
import os
from elasticsearch import Elasticsearch

# Option A: Using Cloud ID (Elastic Cloud)
CLOUD_ID = os.getenv('ELASTIC_CLOUD_ID', 'your-cloud-id-here')
ELASTIC_USER = os.getenv('ELASTIC_USER', 'elastic')
ELASTIC_PASSWORD = os.getenv('ELASTIC_PASSWORD', 'your-password-here')

# Option B: Using direct HTTPS endpoint
ELASTICSEARCH_HOSTS = os.getenv(
    'ELASTICSEARCH_HOSTS',
    'https://your-deployment.es.us-east-1.aws.found.io:9243'
).split(',')

API_PORT = int(os.getenv('API_PORT', 8000))
```

---

### Change 2: Elasticsearch Client Initialization

**File:** `backend/main.py`

```python
# BEFORE (Local)
from elasticsearch import Elasticsearch
from config import ELASTICSEARCH_HOSTS

es_client = Elasticsearch(
    ELASTICSEARCH_HOSTS,
    verify_certs=False,
    request_timeout=30
)
```

```python
# AFTER (Cloud with Cloud ID)
from elasticsearch import Elasticsearch
from config import CLOUD_ID, ELASTIC_USER, ELASTIC_PASSWORD

es_client = Elasticsearch(
    cloud_id=CLOUD_ID,
    basic_auth=(ELASTIC_USER, ELASTIC_PASSWORD),
    request_timeout=30
)
```

**OR**

```python
# AFTER (Cloud with HTTPS endpoint)
from elasticsearch import Elasticsearch
from config import ELASTICSEARCH_HOSTS, ELASTIC_USER, ELASTIC_PASSWORD

es_client = Elasticsearch(
    ELASTICSEARCH_HOSTS,
    basic_auth=(ELASTIC_USER, ELASTIC_PASSWORD),
    verify_certs=True,  # Important for production!
    request_timeout=30
)
```

---

### Change 3: Environment Variables

**File:** `.env` (create this file)

```bash
# Elastic Cloud Configuration
ELASTIC_CLOUD_ID=phishnchips:dXMtZWFzdC0xLmF3cy5mb3VuZC5pbyQ...
ELASTIC_USER=elastic
ELASTIC_PASSWORD=your-generated-password-here

# OR for direct endpoint
ELASTICSEARCH_HOSTS=https://xxxxx.es.us-east-1.aws.found.io:9243
ELASTIC_USER=elastic
ELASTIC_PASSWORD=your-password

# API Configuration
API_PORT=8000
```

**File:** `docker-compose.yml` (for API service only)

```yaml
# BEFORE: Remove local Elasticsearch services, keep only:
version: '3.8'

services:
  api-service:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: phish-api
    environment:
      - ELASTIC_CLOUD_ID=${ELASTIC_CLOUD_ID}
      - ELASTIC_USER=${ELASTIC_USER}
      - ELASTIC_PASSWORD=${ELASTIC_PASSWORD}
      - API_PORT=8000
    ports:
      - 8000:8000
    volumes:
      - ./backend:/app
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# Remove all elasticsearch-* and kibana services
```

---

### Change 4: Scripts Configuration

**File:** `scripts/bulk_load_1m.py`

```python
# BEFORE (Local)
parser.add_argument('--es-host', type=str, default='localhost:9200', help='Elasticsearch host')

es_client = Elasticsearch([f"http://{args.es_host}"], timeout=60, max_retries=3)
```

```python
# AFTER (Cloud)
import os

parser.add_argument('--cloud-id', type=str, help='Elastic Cloud ID')
parser.add_argument('--es-host', type=str, help='Elasticsearch HTTPS endpoint')
parser.add_argument('--user', type=str, default='elastic', help='Elasticsearch username')
parser.add_argument('--password', type=str, help='Elasticsearch password')

# Connect based on what's provided
if args.cloud_id:
    es_client = Elasticsearch(
        cloud_id=args.cloud_id,
        basic_auth=(args.user, args.password),
        timeout=60,
        max_retries=3
    )
elif args.es_host:
    es_client = Elasticsearch(
        [args.es_host],
        basic_auth=(args.user, args.password),
        verify_certs=True,
        timeout=60,
        max_retries=3
    )
else:
    # Fall back to environment variables
    cloud_id = os.getenv('ELASTIC_CLOUD_ID')
    if cloud_id:
        es_client = Elasticsearch(
            cloud_id=cloud_id,
            basic_auth=(os.getenv('ELASTIC_USER'), os.getenv('ELASTIC_PASSWORD')),
            timeout=60,
            max_retries=3
        )
    else:
        raise ValueError("Must provide --cloud-id, --es-host, or set ELASTIC_CLOUD_ID")
```

---

### Change 5: Browser Extension Configuration

**File:** `browser-extension/background.js`

```javascript
// BEFORE (Local)
const API_ENDPOINT = 'http://localhost:8000';
```

```javascript
// AFTER (Cloud - deploy API somewhere accessible)
const API_ENDPOINT = 'https://your-api-domain.com';  // e.g., on Heroku, Railway, etc.
// OR
const API_ENDPOINT = 'https://your-ec2-instance.compute.amazonaws.com:8000';
```

---

## 🔐 Security Considerations

### 1. Never Hardcode Credentials

```python
# ❌ BAD - Don't do this!
es_client = Elasticsearch(
    cloud_id="phishnchips:dXMt...",
    basic_auth=("elastic", "hardcoded-password")
)

# ✅ GOOD - Use environment variables
es_client = Elasticsearch(
    cloud_id=os.getenv('ELASTIC_CLOUD_ID'),
    basic_auth=(os.getenv('ELASTIC_USER'), os.getenv('ELASTIC_PASSWORD'))
)
```

### 2. Use API Keys Instead of Password (Recommended)

**Create API Key in Kibana:**
1. Login to Kibana → Stack Management → API Keys
2. Create new API key with appropriate permissions
3. Copy the encoded key

```python
# Using API Key (more secure)
es_client = Elasticsearch(
    cloud_id=os.getenv('ELASTIC_CLOUD_ID'),
    api_key=os.getenv('ELASTIC_API_KEY')  # Encoded API key
)
```

### 3. Enable TLS/SSL Verification

```python
# Always verify certificates in production
es_client = Elasticsearch(
    hosts=['https://your-cluster.com:9243'],
    basic_auth=('user', 'pass'),
    verify_certs=True,  # Don't set to False in production!
    ca_certs='/path/to/ca-bundle.crt'  # Optional: specify CA bundle
)
```

---

## 📦 Updated Requirements

**File:** `backend/requirements.txt`

```txt
# No changes needed! Same dependencies work for cloud
fastapi==0.104.1
uvicorn[standard]==0.24.0
elasticsearch==8.11.0
pydantic==2.5.0
python-dotenv==1.0.0  # Add this for .env file support
```

---

## 🚀 Deployment Steps

### Step 1: Setup Elastic Cloud

```bash
# 1. Create deployment at https://cloud.elastic.co
# 2. Save credentials
# 3. Note down Cloud ID and password
```

### Step 2: Update Code

```bash
# Create .env file
cat > .env << EOF
ELASTIC_CLOUD_ID=your-cloud-id
ELASTIC_USER=elastic
ELASTIC_PASSWORD=your-password
EOF

# Update backend/main.py with cloud connection
# (See "Change 2" above)
```

### Step 3: Initialize Indices

```bash
# Run setup script with cloud credentials
python3 scripts/setup_elasticsearch.py \
  --cloud-id "your-cloud-id" \
  --user elastic \
  --password "your-password"
```

### Step 4: Load Data

```bash
# Load data to cloud
python3 scripts/bulk_load_1m.py \
  --count 1000000 \
  --cloud-id "your-cloud-id" \
  --user elastic \
  --password "your-password" \
  --verify
```

### Step 5: Deploy API

```bash
# Option A: Run locally (connects to cloud Elasticsearch)
docker-compose up api-service

# Option B: Deploy to cloud platform
# - Heroku: heroku create && git push heroku main
# - Railway: railway up
# - AWS ECS: (see AWS deployment guide)
```

### Step 6: Update Browser Extension

```bash
# Update API_ENDPOINT in background.js
# Reload extension in Chrome
```

---

## 🔄 Complete Migration Script

Create this helper script: `scripts/migrate_to_cloud.py`

```python
#!/usr/bin/env python3
"""
Migration script to move data from local to cloud Elasticsearch
"""
import os
from elasticsearch import Elasticsearch
from elasticsearch.helpers import reindex

# Local connection
local_es = Elasticsearch(
    ['http://localhost:9200'],
    verify_certs=False
)

# Cloud connection
cloud_es = Elasticsearch(
    cloud_id=os.getenv('ELASTIC_CLOUD_ID'),
    basic_auth=(os.getenv('ELASTIC_USER'), os.getenv('ELASTIC_PASSWORD'))
)

print("Migrating data from local to cloud...")

# Migrate each index
for index in ['phish-us', 'phish-eu', 'phish-asia', 'phish-global']:
    print(f"\nMigrating {index}...")
    
    # Create index in cloud with same settings
    if local_es.indices.exists(index=index):
        settings = local_es.indices.get_settings(index=index)
        mappings = local_es.indices.get_mapping(index=index)
        
        # Create in cloud
        if not cloud_es.indices.exists(index=index):
            cloud_es.indices.create(
                index=index,
                body={
                    'settings': settings[index]['settings'],
                    'mappings': mappings[index]['mappings']
                }
            )
        
        # Reindex data
        reindex(
            client=local_es,
            source_index=index,
            target_client=cloud_es,
            target_index=index,
            chunk_size=500
        )
        
        local_count = local_es.count(index=index)['count']
        cloud_count = cloud_es.count(index=index)['count']
        print(f"  {index}: {local_count} → {cloud_count} documents")

print("\n✅ Migration complete!")
```

**Usage:**

```bash
# Set cloud credentials
export ELASTIC_CLOUD_ID="your-cloud-id"
export ELASTIC_USER="elastic"
export ELASTIC_PASSWORD="your-password"

# Run migration
python3 scripts/migrate_to_cloud.py
```

---

## 💰 Cost Estimation

### Elastic Cloud Pricing (Approximate)

| Tier | RAM per Node | Storage | Nodes | Monthly Cost |
|------|--------------|---------|-------|--------------|
| **Dev/Test** | 4GB | 128GB | 2 | ~$100 |
| **Production** | 8GB | 256GB | 3 | ~$300 |
| **High Availability** | 16GB | 512GB | 3 | ~$800 |

**Cost Optimization Tips:**
1. Use hot-warm architecture (cheaper storage for old data)
2. Enable index lifecycle management (ILM)
3. Use snapshots instead of keeping all data online
4. Shut down dev clusters when not in use

---

## 📊 Performance Differences

| Aspect | Local | Cloud |
|--------|-------|-------|
| **Network Latency** | < 1ms | 20-50ms (same region) |
| **Throughput** | ~3000 docs/sec | ~2000 docs/sec |
| **Query Latency** | ~10ms | ~30-50ms |
| **Availability** | Single machine | 99.9% SLA |
| **Scalability** | Limited | Virtually unlimited |

---

## ✅ Testing Cloud Connection

Create this test script: `scripts/test_cloud_connection.py`

```python
#!/usr/bin/env python3
import os
from elasticsearch import Elasticsearch

# Test connection
es = Elasticsearch(
    cloud_id=os.getenv('ELASTIC_CLOUD_ID'),
    basic_auth=(os.getenv('ELASTIC_USER'), os.getenv('ELASTIC_PASSWORD'))
)

print("Testing connection to Elastic Cloud...")
print(f"✓ Connected: {es.ping()}")

health = es.cluster.health()
print(f"✓ Cluster: {health['cluster_name']}")
print(f"✓ Status: {health['status']}")
print(f"✓ Nodes: {health['number_of_nodes']}")

info = es.info()
print(f"✓ Version: {info['version']['number']}")
print(f"✓ Region: {info.get('tagline', 'N/A')}")

print("\n✅ Cloud connection successful!")
```

**Usage:**

```bash
export ELASTIC_CLOUD_ID="your-cloud-id"
export ELASTIC_USER="elastic"
export ELASTIC_PASSWORD="your-password"

python3 scripts/test_cloud_connection.py
```

---

## 🐛 Common Issues

### Issue 1: SSL Certificate Verification Failed

```python
# Temporary fix (NOT for production)
es = Elasticsearch(
    hosts=['https://your-cluster.com'],
    verify_certs=False  # Only for testing!
)

# Proper fix: Install certificates
import certifi
es = Elasticsearch(
    hosts=['https://your-cluster.com'],
    ca_certs=certifi.where()
)
```

### Issue 2: Authentication Failed

```bash
# Verify credentials
curl -u elastic:your-password https://your-cluster.com:9243

# Regenerate password in Elastic Cloud console if needed
```

### Issue 3: Connection Timeout

```python
# Increase timeout
es = Elasticsearch(
    cloud_id=CLOUD_ID,
    basic_auth=(USER, PASSWORD),
    request_timeout=60,  # Increase from default 10s
    max_retries=5,
    retry_on_timeout=True
)
```

---

## 📋 Migration Checklist

- [ ] Create Elastic Cloud deployment
- [ ] Save Cloud ID, username, and password
- [ ] Create `.env` file with credentials
- [ ] Update `backend/config.py` with cloud connection
- [ ] Update `backend/main.py` Elasticsearch client
- [ ] Update all scripts with cloud support
- [ ] Test connection with `test_cloud_connection.py`
- [ ] Initialize indices with `setup_elasticsearch.py`
- [ ] Migrate existing data (if any) with `migrate_to_cloud.py`
- [ ] Update browser extension API endpoint
- [ ] Deploy API to cloud platform (Heroku/Railway/AWS)
- [ ] Test end-to-end functionality
- [ ] Update documentation with cloud setup

---

## 🔗 Resources

- **Elastic Cloud:** https://cloud.elastic.co
- **Python Client Docs:** https://www.elastic.co/guide/en/elasticsearch/client/python-api/current/index.html
- **Cloud Deployment Guide:** https://www.elastic.co/guide/en/cloud/current/ec-getting-started.html
- **Security Best Practices:** https://www.elastic.co/guide/en/elasticsearch/reference/current/security-minimal-setup.html

---

## 📞 Support

For migration issues:
1. Check Elastic Cloud console logs
2. Verify network connectivity
3. Test credentials with curl
4. Review Elasticsearch client logs
5. Contact Elastic support (with paid plan)

