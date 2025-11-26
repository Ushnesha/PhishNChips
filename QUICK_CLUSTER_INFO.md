# Quick Commands: Get Cluster Nodes and Indices Details

## Get Total Nodes and Cluster Info

### Using API Endpoint (Easiest)
```bash
curl "http://localhost:8000/cluster/health" | jq
```

**Output includes:**
- Total nodes
- Data nodes
- Total indices
- Document count
- Shard information

### Using Direct ES API
```bash
# Get cluster health
curl -X GET "$ENDPOINT/_cluster/health?pretty" \
  -H "Authorization: ApiKey $API_KEY"

# Get node details
curl -X GET "$ENDPOINT/_cat/nodes?v&h=name,ip,node.role,heap.percent,ram.percent,cpu" \
  -H "Authorization: ApiKey $API_KEY"

# Get indices details
curl -X GET "$ENDPOINT/_cat/indices?v&h=index,health,status,pri,rep,docs.count,store.size" \
  -H "Authorization: ApiKey $API_KEY"
```

## Get Detailed Node Information

### Using Python Script
```python
from PhishNChips.backend.config_cloud import es_config
from elasticsearch import Elasticsearch

es = Elasticsearch(**es_config.get_client_args())

# Get nodes
nodes = es.cat.nodes(format='json', v=True)
print(f"Total Nodes: {len(nodes)}")
for node in nodes:
    print(f"  - {node.get('ip', 'N/A')}: {node.get('node.role', 'N/A')}")
```

### Using curl with API
```bash
# Via your API (if you add a /cluster/nodes endpoint)
curl "http://localhost:8000/cluster/health" | jq '.nodes'
```

## Get Indices Details

### All Indices
```bash
curl "http://localhost:8000/cluster/health" | jq '.indices'
```

### Phish-* Indices Only
```bash
# Using Python
python3 -c "
from PhishNChips.backend.config_cloud import es_config
from elasticsearch import Elasticsearch
es = Elasticsearch(**es_config.get_client_args())
indices = es.cat.indices('phish-*', format='json', v=True)
for idx in indices:
    print(f\"{idx['index']}: {idx.get('docs.count', '0')} docs, {idx.get('store.size', 'N/A')}\")
"
```

## Measure Horizontal Scalability

### Quick Test
```bash
python3 scripts/measure_horizontal_scalability.py
```

### With Custom Parameters
```bash
python3 scripts/measure_horizontal_scalability.py \
  --test-reports 20000 \
  --output scalability_results.json
```

## Expected Output Format

### Cluster Health Response
```json
{
  "deployment": "cloud",
  "cluster_name": "...",
  "status": "green",
  "nodes": {
    "total": 3,
    "data": 2
  },
  "shards": {
    "active": 124,
    "primary": 62,
    "relocating": 0,
    "initializing": 0,
    "unassigned": 0
  },
  "indices": 55,
  "documents": 2279784,
  "store_size_bytes": 374494064
}
```

## Quick Reference Table

| What You Need | Command |
|--------------|---------|
| Total nodes | `curl "http://localhost:8000/cluster/health" \| jq '.nodes.total'` |
| Data nodes | `curl "http://localhost:8000/cluster/health" \| jq '.nodes.data'` |
| Total indices | `curl "http://localhost:8000/cluster/health" \| jq '.indices'` |
| Document count | `curl "http://localhost:8000/cluster/health" \| jq '.documents'` |
| Cluster status | `curl "http://localhost:8000/cluster/health" \| jq '.status'` |
| Node details | Use Python script or direct ES API |
| Indices details | Use Python script or direct ES API |
| Scalability test | `python3 scripts/measure_horizontal_scalability.py` |

