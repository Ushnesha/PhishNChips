# PhishNChips Deployment Guide

This guide covers deploying PhishNChips for different environments and use cases.

## Table of Contents

- [Development Deployment](#development-deployment)
- [Production Deployment](#production-deployment)
- [Cloud Deployment](#cloud-deployment)
- [Performance Optimization](#performance-optimization)
- [Monitoring Setup](#monitoring-setup)
- [Backup and Recovery](#backup-and-recovery)

## Development Deployment

### Local Docker Compose

The quickest way to get started for development:

```bash
# Clone the repository
git clone <repository-url>
cd Proj_app

# Start the cluster
docker-compose up -d

# Setup indices
python3 scripts/setup_elasticsearch.py

# Load test data
python3 scripts/generate_data.py --count 1000 --send --balanced
```

### Resource Requirements

**Minimum**:
- 8GB RAM
- 4 CPU cores
- 10GB disk space

**Recommended**:
- 16GB RAM
- 8 CPU cores
- 50GB SSD storage

### Environment Configuration

Create a `.env` file:

```bash
cp .env.example .env
# Edit .env with your settings
```

## Production Deployment

### Prerequisites

1. **Infrastructure**:
   - 3+ servers (one per region)
   - 16GB+ RAM per server
   - 8+ CPU cores per server
   - 100GB+ SSD storage per server
   - High-speed network connection

2. **Software**:
   - Docker 20.10+
   - Docker Compose 2.0+
   - Python 3.11+

### Security Hardening

#### 1. Enable Elasticsearch Security

Update `docker-compose.yml`:

```yaml
elasticsearch-us:
  environment:
    - xpack.security.enabled=true
    - xpack.security.transport.ssl.enabled=true
    - xpack.security.http.ssl.enabled=true
    - ELASTIC_PASSWORD=${ELASTIC_PASSWORD}
```

Generate certificates:

```bash
docker run --rm \
  -v $(pwd)/certs:/certs \
  docker.elastic.co/elasticsearch/elasticsearch:8.11.0 \
  bin/elasticsearch-certutil cert \
  --ca-cert /certs/ca/ca.crt \
  --ca-key /certs/ca/ca.key \
  --name elasticsearch-us \
  --ip 0.0.0.0 \
  --dns elasticsearch-us \
  --out /certs/elasticsearch-us.p12
```

#### 2. Enable API Authentication

Update `backend/main.py`:

```python
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

@app.post("/report")
async def report_phishing(
    report: PhishingReport,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    # Validate API key
    if not validate_api_key(credentials.credentials):
        raise HTTPException(status_code=401, detail="Invalid API key")
    # ... rest of the code
```

#### 3. Configure Firewall

```bash
# Allow only necessary ports
ufw allow 22/tcp    # SSH
ufw allow 9200/tcp  # Elasticsearch (internal only)
ufw allow 9300/tcp  # ES transport (internal only)
ufw allow 8000/tcp  # API (with rate limiting)
ufw allow 5601/tcp  # Kibana (VPN access only)
ufw enable
```

#### 4. TLS/HTTPS

Use a reverse proxy (nginx or Caddy):

```nginx
# /etc/nginx/sites-available/phishnchips

server {
    listen 443 ssl http2;
    server_name api.phishnchips.example.com;

    ssl_certificate /etc/letsencrypt/live/phishnchips.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/phishnchips.example.com/privkey.pem;

    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Multi-Node Production Setup

#### Master Configuration (docker-compose.production.yml)

```yaml
version: '3.8'

services:
  elasticsearch:
    image: docker.elastic.co/elasticsearch/elasticsearch:8.11.0
    environment:
      - node.name=${NODE_NAME}
      - cluster.name=phishnchips-prod
      - discovery.seed_hosts=${SEED_HOSTS}
      - cluster.initial_master_nodes=${MASTER_NODES}
      - bootstrap.memory_lock=true
      - "ES_JAVA_OPTS=-Xms4g -Xmx4g"
      - xpack.security.enabled=true
      - xpack.security.transport.ssl.enabled=true
      - ELASTIC_PASSWORD=${ELASTIC_PASSWORD}
    ulimits:
      memlock:
        soft: -1
        hard: -1
      nofile:
        soft: 65536
        hard: 65536
    volumes:
      - /data/elasticsearch:/usr/share/elasticsearch/data
      - ./certs:/usr/share/elasticsearch/config/certs
    networks:
      - phish-network
    restart: unless-stopped

  api-service:
    build: ./backend
    environment:
      - ELASTICSEARCH_HOSTS=${ES_HOSTS}
      - ELASTICSEARCH_USERNAME=elastic
      - ELASTICSEARCH_PASSWORD=${ELASTIC_PASSWORD}
    deploy:
      replicas: 3
      resources:
        limits:
          cpus: '2'
          memory: 2G
    restart: unless-stopped

networks:
  phish-network:
    driver: overlay
```

#### Deployment Steps

```bash
# On each server
export NODE_NAME="es-region-name"
export SEED_HOSTS="server1:9300,server2:9300,server3:9300"
export MASTER_NODES="es-us,es-eu,es-asia"
export ELASTIC_PASSWORD="$(openssl rand -base64 32)"

# Deploy
docker-compose -f docker-compose.production.yml up -d

# Verify cluster formation
curl -u elastic:$ELASTIC_PASSWORD \
  https://localhost:9200/_cluster/health?pretty
```

## Cloud Deployment

### AWS Deployment

#### Option 1: EC2 + Docker

```bash
# Launch 3 EC2 instances (t3.xlarge or larger)
# Install Docker on each
curl -fsSL https://get.docker.com | sh

# Clone and deploy
git clone <repo-url>
cd Proj_app
docker-compose -f docker-compose.production.yml up -d
```

#### Option 2: Elastic Cloud

Use managed Elasticsearch service:

```bash
# Update backend/.env
ELASTICSEARCH_HOSTS=https://your-cluster.es.us-east-1.aws.found.io:9243
ELASTICSEARCH_API_KEY=your_api_key_here

# Deploy API to ECS or Lambda
# Deploy browser extension to Chrome Web Store
```

### Google Cloud Platform

```bash
# Create GKE cluster
gcloud container clusters create phishnchips \
  --num-nodes=3 \
  --machine-type=n1-standard-4 \
  --region=us-central1

# Deploy using Kubernetes
kubectl apply -f k8s/
```

### Azure Deployment

```bash
# Create AKS cluster
az aks create \
  --resource-group phishnchips \
  --name phishnchips-cluster \
  --node-count 3 \
  --node-vm-size Standard_D4s_v3

# Deploy
kubectl apply -f k8s/
```

## Performance Optimization

### Elasticsearch Tuning

#### 1. Memory Settings

```yaml
# Production: 50% of system RAM, max 31GB
ES_JAVA_OPTS=-Xms16g -Xmx16g
```

#### 2. Index Settings

```json
{
  "settings": {
    "number_of_shards": 6,
    "number_of_replicas": 2,
    "refresh_interval": "5s",
    "index.codec": "best_compression",
    "index.merge.scheduler.max_thread_count": 1
  }
}
```

#### 3. Query Optimization

```python
# Use filters instead of queries when possible
query = {
    "bool": {
        "filter": [  # Faster, cacheable
            {"term": {"region": "US"}},
            {"range": {"timestamp": {"gte": "now-1h"}}}
        ]
    }
}
```

### API Performance

#### 1. Enable Caching

```python
from functools import lru_cache
from fastapi_cache import FastAPICache
from fastapi_cache.backends.redis import RedisBackend

@app.on_event("startup")
async def startup():
    redis = aioredis.from_url("redis://localhost")
    FastAPICache.init(RedisBackend(redis), prefix="phishnchips")

@app.get("/threats")
@cache(expire=60)  # Cache for 60 seconds
async def get_threats(...):
    ...
```

#### 2. Connection Pooling

```python
es_client = Elasticsearch(
    ES_HOSTS,
    max_retries=3,
    retry_on_timeout=True,
    maxsize=25  # Connection pool size
)
```

### Load Balancing

```nginx
upstream api_backend {
    least_conn;
    server api1:8000 max_fails=3 fail_timeout=30s;
    server api2:8000 max_fails=3 fail_timeout=30s;
    server api3:8000 max_fails=3 fail_timeout=30s;
}

server {
    location / {
        proxy_pass http://api_backend;
    }
}
```

## Monitoring Setup

### Elasticsearch Monitoring

Enable monitoring in Elasticsearch:

```yaml
xpack.monitoring.enabled: true
xpack.monitoring.collection.enabled: true
```

### Application Monitoring

#### Prometheus + Grafana

1. Install Prometheus exporter:

```bash
pip install prometheus-fastapi-instrumentator
```

2. Add to FastAPI:

```python
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI()
Instrumentator().instrument(app).expose(app)
```

3. Configure Prometheus:

```yaml
# prometheus.yml
scrape_configs:
  - job_name: 'phishnchips-api'
    static_configs:
      - targets: ['api:8000']
```

### Log Aggregation

Use ELK stack or similar:

```yaml
# filebeat.yml
filebeat.inputs:
  - type: docker
    containers.ids: '*'
    
output.elasticsearch:
  hosts: ["localhost:9200"]
  index: "filebeat-%{+yyyy.MM.dd}"
```

## Backup and Recovery

### Elasticsearch Snapshots

#### 1. Configure Snapshot Repository

```bash
# Create snapshot repository
curl -X PUT "localhost:9200/_snapshot/backup" -H 'Content-Type: application/json' -d'
{
  "type": "fs",
  "settings": {
    "location": "/mnt/backups/elasticsearch"
  }
}
'
```

#### 2. Create Snapshot

```bash
# Manual snapshot
curl -X PUT "localhost:9200/_snapshot/backup/snapshot_$(date +%Y%m%d)"

# Scheduled snapshots (use cron)
0 2 * * * curl -X PUT "localhost:9200/_snapshot/backup/snapshot_$(date +\%Y\%m\%d)"
```

#### 3. Restore Snapshot

```bash
# List snapshots
curl -X GET "localhost:9200/_snapshot/backup/_all"

# Restore
curl -X POST "localhost:9200/_snapshot/backup/snapshot_20250101/_restore"
```

### Disaster Recovery

#### Multi-Region Setup

1. Deploy clusters in multiple regions
2. Configure cross-cluster replication
3. Use DNS failover for API endpoints

```yaml
# Cross-cluster replication
PUT /phish-us/_ccr/follow
{
  "remote_cluster": "region_eu",
  "leader_index": "phish-eu"
}
```

## Scaling Strategies

### Horizontal Scaling

```bash
# Add new node to existing cluster
docker-compose up -d --scale elasticsearch=4

# Elasticsearch will automatically rebalance shards
```

### Vertical Scaling

```yaml
# Increase resources per node
deploy:
  resources:
    limits:
      cpus: '8'
      memory: 32G
```

### Auto-Scaling (Kubernetes)

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: api-deployment
  minReplicas: 3
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

## Troubleshooting Production Issues

### High Memory Usage

```bash
# Check heap usage
curl localhost:9200/_nodes/stats/jvm?pretty

# Adjust heap if needed
ES_JAVA_OPTS=-Xms8g -Xmx8g
```

### Slow Queries

```bash
# Enable slow log
PUT /phish-*/_settings
{
  "index.search.slowlog.threshold.query.warn": "10s",
  "index.search.slowlog.threshold.query.info": "5s"
}

# Check slow logs
tail -f /var/log/elasticsearch/phishnchips-cluster_index_search_slowlog.log
```

### Shard Allocation Issues

```bash
# Check allocation explain
curl localhost:9200/_cluster/allocation/explain?pretty

# Force shard allocation
curl -X POST "localhost:9200/_cluster/reroute?retry_failed=true"
```

## Maintenance Tasks

### Regular Maintenance

- **Daily**: Check cluster health, review logs
- **Weekly**: Review performance metrics, optimize queries
- **Monthly**: Update dependencies, security patches
- **Quarterly**: Capacity planning, disaster recovery drills

### Index Lifecycle Management

```json
PUT _ilm/policy/phish_policy
{
  "policy": {
    "phases": {
      "hot": {
        "actions": {
          "rollover": {
            "max_size": "50GB",
            "max_age": "7d"
          }
        }
      },
      "warm": {
        "min_age": "30d",
        "actions": {
          "shrink": {
            "number_of_shards": 1
          },
          "forcemerge": {
            "max_num_segments": 1
          }
        }
      },
      "delete": {
        "min_age": "90d",
        "actions": {
          "delete": {}
        }
      }
    }
  }
}
```

## Cost Optimization

### AWS Cost Reduction

1. Use Reserved Instances for stable workload
2. Enable S3 snapshots instead of EBS
3. Use spot instances for non-critical nodes
4. Implement data lifecycle policies

### Resource Optimization

```yaml
# Reduce replicas for less critical data
PUT /phish-old-*/_settings
{
  "number_of_replicas": 1
}

# Use compression
PUT /phish-*/_settings
{
  "index.codec": "best_compression"
}
```

## Compliance and Security

### GDPR Compliance

- Implement data retention policies
- Enable audit logging
- Provide data export functionality
- Implement right-to-be-forgotten

### Security Checklist

- [ ] Enable TLS/HTTPS everywhere
- [ ] Configure firewall rules
- [ ] Enable authentication and authorization
- [ ] Implement rate limiting
- [ ] Enable audit logging
- [ ] Regular security updates
- [ ] Vulnerability scanning
- [ ] Penetration testing

## Support and Troubleshooting

For issues:
1. Check logs: `docker-compose logs`
2. Review cluster health: `curl localhost:9200/_cluster/health`
3. Check metrics in Kibana
4. Review documentation: ARCHITECTURE.md, SETUP.md

