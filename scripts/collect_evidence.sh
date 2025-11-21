#!/bin/bash
# Evidence Collection Script for PhishNChips Testing
# Automatically collects metrics, logs, and system state for documentation

EVIDENCE_DIR="test_evidence"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}PhishNChips Evidence Collection${NC}"
echo -e "${BLUE}Timestamp: ${TIMESTAMP}${NC}"
echo -e "${BLUE}========================================${NC}\n"

# Create directory structure
mkdir -p $EVIDENCE_DIR/{metrics,logs,configs,screenshots}

echo -e "${GREEN}[1/10]${NC} Collecting cluster health..."
curl -s "http://localhost:9200/_cluster/health?pretty" > $EVIDENCE_DIR/metrics/cluster_health_${TIMESTAMP}.json

echo -e "${GREEN}[2/10]${NC} Collecting node statistics..."
curl -s "http://localhost:9200/_nodes/stats?pretty" > $EVIDENCE_DIR/metrics/node_stats_${TIMESTAMP}.json

echo -e "${GREEN}[3/10]${NC} Collecting index statistics..."
curl -s "http://localhost:9200/phish-*/_stats?pretty" > $EVIDENCE_DIR/metrics/index_stats_${TIMESTAMP}.json

echo -e "${GREEN}[4/10]${NC} Collecting shard allocation..."
curl -s "http://localhost:9200/_cat/shards/phish-*?v" > $EVIDENCE_DIR/metrics/shards_${TIMESTAMP}.txt

echo -e "${GREEN}[5/10]${NC} Collecting document counts..."
curl -s "http://localhost:9200/_cat/count/phish-*?v" > $EVIDENCE_DIR/metrics/counts_${TIMESTAMP}.txt

echo -e "${GREEN}[6/10]${NC} Collecting index information..."
curl -s "http://localhost:9200/_cat/indices/phish-*?v&h=index,docs.count,store.size,pri,rep" > $EVIDENCE_DIR/metrics/indices_${TIMESTAMP}.txt

echo -e "${GREEN}[7/10]${NC} Collecting node information..."
curl -s "http://localhost:9200/_cat/nodes?v" > $EVIDENCE_DIR/metrics/nodes_${TIMESTAMP}.txt

echo -e "${GREEN}[8/10]${NC} Collecting thread pool stats..."
curl -s "http://localhost:9200/_cat/thread_pool?v&h=node_name,name,active,queue,rejected,completed" > $EVIDENCE_DIR/metrics/thread_pool_${TIMESTAMP}.txt

echo -e "${GREEN}[9/10]${NC} Collecting Docker container logs..."
if command -v docker-compose &> /dev/null; then
    docker-compose logs --tail=200 elasticsearch-us > $EVIDENCE_DIR/logs/es-us_${TIMESTAMP}.log 2>&1
    docker-compose logs --tail=200 elasticsearch-eu > $EVIDENCE_DIR/logs/es-eu_${TIMESTAMP}.log 2>&1
    docker-compose logs --tail=200 elasticsearch-asia > $EVIDENCE_DIR/logs/es-asia_${TIMESTAMP}.log 2>&1
    docker-compose logs --tail=200 api-service > $EVIDENCE_DIR/logs/api_${TIMESTAMP}.log 2>&1
else
    echo "  Warning: docker-compose not found, skipping log collection"
fi

echo -e "${GREEN}[10/10]${NC} Creating summary report..."

# Create summary report
cat > $EVIDENCE_DIR/EVIDENCE_SUMMARY_${TIMESTAMP}.md << 'EOF'
# PhishNChips Testing Evidence Summary

## Collection Information
- **Timestamp**: TIMESTAMP_PLACEHOLDER
- **Evidence Directory**: `test_evidence/`
- **Collection Method**: Automated script

---

## 📊 Key Metrics

### Cluster Health
```bash
cat test_evidence/metrics/cluster_health_TIMESTAMP_PLACEHOLDER.json
```

### Document Counts
```bash
cat test_evidence/metrics/counts_TIMESTAMP_PLACEHOLDER.txt
```

### Index Information
```bash
cat test_evidence/metrics/indices_TIMESTAMP_PLACEHOLDER.txt
```

### Node Information
```bash
cat test_evidence/metrics/nodes_TIMESTAMP_PLACEHOLDER.txt
```

### Shard Distribution
```bash
cat test_evidence/metrics/shards_TIMESTAMP_PLACEHOLDER.txt
```

---

## 📁 Evidence Files Collected

### Metrics
- `cluster_health_*.json` - Cluster health status
- `node_stats_*.json` - Detailed node statistics
- `index_stats_*.json` - Index-level statistics
- `shards_*.txt` - Shard allocation across nodes
- `counts_*.txt` - Document counts per index
- `indices_*.txt` - Index overview
- `nodes_*.txt` - Node overview
- `thread_pool_*.txt` - Thread pool statistics

### Logs
- `es-us_*.log` - US region node logs
- `es-eu_*.log` - EU region node logs
- `es-asia_*.log` - Asia region node logs
- `api_*.log` - API service logs

---

## 🎯 Quick Verification Commands

### Verify Cluster is Green
```bash
curl "http://localhost:9200/_cluster/health?pretty" | grep status
```

### Verify Data Count
```bash
curl "http://localhost:9200/_cat/count/phish-*?v"
```

### Verify All Nodes are Up
```bash
curl "http://localhost:9200/_cat/nodes?v"
```

### Check Shard Balance
```bash
curl "http://localhost:9200/_cat/shards/phish-*?v" | awk '{print $8}' | sort | uniq -c
```

---

## 📸 Screenshots Needed

- [ ] Kibana Dashboard - Main overview
- [ ] Cluster Health - Green status
- [ ] Index Management - All phish-* indices
- [ ] Shard Allocation Visualization
- [ ] Query Performance - Dev Tools
- [ ] Regional Distribution - Pie chart
- [ ] Time Series Analysis - Line chart
- [ ] Aggregation Results - Sample queries

---

## 📝 Notes

Add any observations or notes here:
- 
- 
- 

EOF

# Replace timestamp placeholder
sed -i.bak "s/TIMESTAMP_PLACEHOLDER/${TIMESTAMP}/g" $EVIDENCE_DIR/EVIDENCE_SUMMARY_${TIMESTAMP}.md
rm -f $EVIDENCE_DIR/EVIDENCE_SUMMARY_${TIMESTAMP}.md.bak

echo ""
echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}Evidence collection completed!${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""
echo "Evidence saved in: $EVIDENCE_DIR/"
echo "Summary report: $EVIDENCE_DIR/EVIDENCE_SUMMARY_${TIMESTAMP}.md"
echo ""
echo "Quick stats:"
echo "-----------"
grep -A 3 "number_of_nodes" $EVIDENCE_DIR/metrics/cluster_health_${TIMESTAMP}.json 2>/dev/null || echo "  (cluster health not available)"
echo ""
cat $EVIDENCE_DIR/metrics/counts_${TIMESTAMP}.txt 2>/dev/null || echo "  (document counts not available)"
echo ""
echo -e "${BLUE}========================================${NC}"

