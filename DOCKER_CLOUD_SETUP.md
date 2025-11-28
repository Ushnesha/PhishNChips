# Docker Setup with Elasticsearch Cloud

This guide explains how to run the PhishNChips API in Docker using Elasticsearch Cloud.

## Prerequisites

1. **Elasticsearch Cloud Account**: You need an active Elasticsearch Cloud deployment
2. **`.env` File**: Create a `.env` file in the project root with your cloud credentials

## `.env` File Configuration

Create a `.env` file in the `PhishNChips/` directory with the following variables:

```bash
# Deployment Type
DEPLOYMENT_TYPE=cloud

# Elasticsearch Cloud Credentials
# Option 1: Using Cloud ID + API Key (Recommended)
ELASTIC_CLOUD_ID=your-cloud-id-here
ELASTIC_API_KEY=your-api-key-here

# Option 2: Using Cloud ID + Username/Password
# ELASTIC_CLOUD_ID=your-cloud-id-here
# ELASTIC_USER=elastic
# ELASTIC_PASSWORD=your-password-here

# Optional: Connection Settings
ES_REQUEST_TIMEOUT=30
ES_MAX_RETRIES=3
ES_RETRY_ON_TIMEOUT=true

# API Settings
API_PORT=8000
API_HOST=0.0.0.0
```

### Getting Your Cloud Credentials

1. **Cloud ID**: 
   - Log into Elastic Cloud Console
   - Go to your deployment
   - Click "Copy Cloud ID" button
   - Format: `deployment-name:region:base64-encoded-info`

2. **API Key** (Recommended):
   - In Kibana: Stack Management → Security → API Keys
   - Click "Create API key"
   - Copy the generated key

3. **Username/Password** (Alternative):
   - Use your Elastic Cloud login credentials
   - Username is usually `elastic`
   - Password is set when you create the deployment

## Running with Elasticsearch Cloud

### Start API Service Only

When using Elasticsearch Cloud, you only need to start the API service:

```bash
# Start API service (connects to ES Cloud)
docker-compose up -d api-service

# View logs
docker-compose logs -f api-service

# Check health
curl http://localhost:8000/health
```

### Verify Connection

```bash
# Check API logs for ES connection
docker-compose logs api-service | grep -i elasticsearch

# Should see:
# Connected to Elasticsearch 8.x.x
# Cluster: your-cluster-name
```

## Running with Local Elasticsearch

If you want to use local Elasticsearch instead:

1. **Update `.env`**:
   ```bash
   DEPLOYMENT_TYPE=local
   ```

2. **Start all services**:
   ```bash
   # Start local ES + API + Kibana
   docker-compose --profile local up -d

   # Or start only API (will use local ES)
   docker-compose up -d api-service
   ```

## Service Profiles

Docker Compose uses **profiles** to control which services start:

- **No profile**: Only `api-service` starts (uses ES from `.env` config)
- **`--profile local`**: Starts all services including local ES and Kibana

### Examples

```bash
# Cloud mode: Only API service
docker-compose up api-service

# Local mode: All services
docker-compose --profile local up

# Local mode: Only ES services (no API)
docker-compose --profile local up elasticsearch-us elasticsearch-eu elasticsearch-asia

# Local mode: Only Kibana
docker-compose --profile local up kibana
```

## Troubleshooting

### API Can't Connect to ES Cloud

1. **Check `.env` file exists and has correct values**:
   ```bash
   cat .env | grep ELASTIC
   ```

2. **Verify credentials are correct**:
   ```bash
   # Test connection from host
   python3 scripts/test_cloud_connection.py
   ```

3. **Check API logs**:
   ```bash
   docker-compose logs api-service
   ```

4. **Common issues**:
   - Missing `ELASTIC_CLOUD_ID` → API will try to use local ES
   - Wrong `ELASTIC_API_KEY` → Authentication error
   - Network issues → Check firewall/proxy settings

### API Service Won't Start

1. **Check if port 8000 is available**:
   ```bash
   lsof -i :8000
   ```

2. **Rebuild the container**:
   ```bash
   docker-compose build api-service
   docker-compose up -d api-service
   ```

3. **Check Docker logs**:
   ```bash
   docker-compose logs api-service
   ```

## Switching Between Cloud and Local

### From Cloud to Local

1. Update `.env`:
   ```bash
   DEPLOYMENT_TYPE=local
   ```

2. Restart API service:
   ```bash
   docker-compose restart api-service
   ```

3. Start local ES services:
   ```bash
   docker-compose --profile local up -d elasticsearch-us elasticsearch-eu elasticsearch-asia
   ```

### From Local to Cloud

1. Update `.env`:
   ```bash
   DEPLOYMENT_TYPE=cloud
   ELASTIC_CLOUD_ID=your-cloud-id
   ELASTIC_API_KEY=your-api-key
   ```

2. Stop local ES services:
   ```bash
   docker-compose --profile local stop elasticsearch-us elasticsearch-eu elasticsearch-asia
   ```

3. Restart API service:
   ```bash
   docker-compose restart api-service
   ```

## Environment Variables Reference

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DEPLOYMENT_TYPE` | Yes | `local` | `cloud` or `local` |
| `ELASTIC_CLOUD_ID` | Cloud only | - | Your ES Cloud deployment ID |
| `ELASTIC_API_KEY` | Cloud only* | - | API key for authentication |
| `ELASTIC_USER` | Cloud only* | `elastic` | Username (if not using API key) |
| `ELASTIC_PASSWORD` | Cloud only* | - | Password (if not using API key) |
| `ELASTICSEARCH_HOSTS` | Local only | `http://elasticsearch-us:9200,...` | Local ES host URLs |
| `ES_REQUEST_TIMEOUT` | No | `30` | ES request timeout (seconds) |
| `ES_MAX_RETRIES` | No | `3` | Max retry attempts |
| `ES_RETRY_ON_TIMEOUT` | No | `true` | Retry on timeout |

*Either API key OR username/password is required for cloud mode

## Quick Commands

```bash
# Start API with ES Cloud
docker-compose up -d api-service

# Stop API
docker-compose stop api-service

# View API logs
docker-compose logs -f api-service

# Restart API
docker-compose restart api-service

# Rebuild and restart
docker-compose build api-service
docker-compose up -d api-service

# Check API health
curl http://localhost:8000/health

# Test ES connection
docker-compose exec api-service python3 -c "from config import es_config; print(es_config)"
```

## Security Notes

⚠️ **Important**: Never commit your `.env` file to version control!

- Add `.env` to `.gitignore`
- Use environment variables or secrets management in production
- Rotate API keys regularly
- Use API keys instead of passwords when possible

---

**Last Updated**: 2025-01-26

