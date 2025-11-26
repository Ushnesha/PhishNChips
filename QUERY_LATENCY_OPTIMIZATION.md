# Query Latency Optimization Guide

## Target Metrics

- **P50 (Median)**: < 50 ms
- **P95 (95th Percentile)**: < 200 ms
- **P99 (99th Percentile)**: < 500 ms

**Definition**: Query latency is the time between query submission and results return.

## How to Measure

### Run the Measurement Script

```bash
# Basic measurement (50 samples per query)
python3 scripts/measure_query_latency.py

# More samples for better accuracy
python3 scripts/measure_query_latency.py --samples 100

# Test specific query types
python3 scripts/measure_query_latency.py --query "term" --query "aggregation"

# Save results to file
python3 scripts/measure_query_latency.py --output query_latency_results.json
```

## Query Types Tested

The script tests various query types:

1. **Simple term query** - Filter by region (most common)
2. **Range query** - Filter by risk score range
3. **Bool query** - Multiple conditions with AND/OR
4. **Match query** - Full-text search
5. **Term query** - Exact match on keyword field
6. **Aggregation (terms)** - Group by region
7. **Aggregation (avg)** - Average risk score per region
8. **Date range query** - Filter by timestamp
9. **Complex bool with aggregation** - Multi-condition + aggregation
10. **Sort query** - Query with sorting

## Elasticsearch Configuration for Low Query Latency

### 1. **Index Settings**

```json
{
  "settings": {
    "index": {
      "number_of_shards": 2,
      "number_of_replicas": 1,
      "refresh_interval": "1s",
      "max_result_window": 10000
    }
  }
}
```

**Optimizations:**
- **Number of shards**: Balance between parallelism and overhead (2-5 shards per index)
- **Refresh interval**: 1s is good balance (faster = more CPU, slower = stale data)
- **Max result window**: Limit large result sets

### 2. **Field Mappings**

Use appropriate field types for fast queries:

```json
{
  "mappings": {
    "properties": {
      "url": {
        "type": "keyword",  // Fast exact matches
        "fields": {
          "text": {"type": "text"}  // For full-text search
        }
      },
      "region": {
        "type": "keyword"  // Fast term queries
      },
      "risk_score": {
        "type": "float"  // Fast range queries
      },
      "timestamp": {
        "type": "date"  // Fast date range queries
      }
    }
  }
}
```

**Key Points:**
- Use `keyword` for exact matches (faster than `text`)
- Use `text` only when full-text search is needed
- Proper field types enable efficient indexing and querying

### 3. **Query Optimization**

**Best Practices:**

1. **Use keyword fields for exact matches**
   ```json
   // Fast
   {"term": {"region.keyword": "US"}}
   
   // Slower (if region is text)
   {"match": {"region": "US"}}
   ```

2. **Limit result size**
   ```json
   {
     "query": {...},
     "size": 10  // Only return what you need
   }
   ```

3. **Use filters instead of queries when possible**
   ```json
   {
     "bool": {
       "filter": [  // Filters are cached and faster
         {"term": {"region": "US"}},
         {"range": {"risk_score": {"gte": 0.7}}}
       ]
     }
   }
   ```

4. **Avoid expensive operations**
   - Minimize aggregations on large datasets
   - Use `size: 0` when only aggregations are needed
   - Avoid `script` queries when possible

### 4. **Cluster Configuration**

```json
{
  "persistent": {
    "indices.queries.cache.size": "10%",  // Query cache size
    "indices.fielddata.cache.size": "20%"  // Field data cache
  }
}
```

## Design Choices Supporting Low Query Latency

### 1. **Hash-Based Sharding**
- **How it works**: Documents distributed evenly across shards
- **Benefit**: Parallel query execution across shards
- **Impact**: Queries run on multiple shards simultaneously, reducing latency

### 2. **Regional Indices**
- **How it works**: Separate indices per region (phish-us, phish-eu, phish-asia)
- **Benefit**: Smaller indices = faster queries
- **Impact**: Regional queries only search relevant index, not all data

### 3. **Keyword Field Types**
- **How it works**: Exact match fields use `keyword` type
- **Benefit**: Fast term queries without text analysis overhead
- **Impact**: Term queries are O(1) lookups vs O(n) text analysis

### 4. **Index Templates**
- **How it works**: Consistent field mappings across indices
- **Benefit**: Optimal field types for fast queries
- **Impact**: All queries benefit from proper field types

### 5. **Query Caching**
- **How it works**: Elasticsearch caches filter queries
- **Benefit**: Repeated queries return instantly
- **Impact**: P50 latency improves significantly for cached queries

### 6. **Replica Shards**
- **How it works**: Replicas can serve read queries
- **Benefit**: Load distribution for read operations
- **Impact**: Read queries don't compete with write operations

## Expected Performance

### Simple Queries (Term, Range)
- **P50**: ~10-30 ms ✅
- **P95**: ~30-80 ms ✅
- **P99**: ~80-150 ms ✅

### Complex Queries (Bool, Aggregations)
- **P50**: ~20-50 ms ✅
- **P95**: ~50-150 ms ✅
- **P99**: ~150-300 ms ✅

### Aggregation Queries
- **P50**: ~30-80 ms ✅
- **P95**: ~80-200 ms ✅
- **P99**: ~200-500 ms ✅

## Optimization Steps

### Step 1: Verify Index Settings

```bash
# Check index settings
curl "http://localhost:9200/phish-us/_settings?pretty"

# Check field mappings
curl "http://localhost:9200/phish-us/_mapping?pretty"
```

### Step 2: Run Latency Measurements

```bash
python3 scripts/measure_query_latency.py --samples 100
```

### Step 3: Identify Slow Queries

Review the results to identify queries that don't meet targets:
- P50 > 50ms
- P95 > 200ms
- P99 > 500ms

### Step 4: Optimize Slow Queries

**For slow term queries:**
- Ensure field is `keyword` type, not `text`
- Use `term` query instead of `match`

**For slow range queries:**
- Ensure field is numeric/date type
- Add index if needed

**For slow aggregations:**
- Reduce aggregation complexity
- Use `size: 0` to skip document retrieval
- Limit aggregation bucket size

### Step 5: Tune Index Settings

```bash
# Optimize refresh interval (if needed)
curl -X PUT "http://localhost:9200/phish-*/_settings" \
  -H "Content-Type: application/json" \
  -d '{
    "index": {
      "refresh_interval": "1s"
    }
  }'
```

## Monitoring

### Real-time Query Performance

```bash
# Get index stats including query time
curl "http://localhost:9200/phish-*/_stats/search?pretty"

# Get slow query log (if enabled)
curl "http://localhost:9200/_logging?level=TRACE"
```

### Continuous Monitoring

```bash
# Run periodic measurements
while true; do
  python3 scripts/measure_query_latency.py --samples 50 --output latency_$(date +%s).json
  sleep 300  # Every 5 minutes
done
```

## Troubleshooting

### High Query Latency (> 200ms P95)

**Possible Causes:**

1. **Large result sets**
   - Solution: Limit `size` parameter
   - Use pagination for large datasets

2. **Full-text search on large fields**
   - Solution: Use `keyword` fields for exact matches
   - Only use `text` when full-text search is needed

3. **Complex aggregations**
   - Solution: Simplify aggregations
   - Use `size: 0` to skip document retrieval

4. **Too many shards**
   - Solution: Reduce number of shards (2-5 per index optimal)
   - More shards = more overhead

5. **Slow disk I/O**
   - Solution: Use SSD storage
   - Check disk health and performance

6. **High cluster load**
   - Solution: Increase cluster resources
   - Add more nodes for read operations

### Verification Commands

```bash
# Check query cache stats
curl "http://localhost:9200/phish-*/_stats/query_cache?pretty"

# Check field data cache
curl "http://localhost:9200/phish-*/_stats/fielddata?pretty"

# Check search stats
curl "http://localhost:9200/phish-*/_stats/search?pretty"
```

## Design Support Summary

| Design Choice | How It Supports Low Query Latency |
|--------------|-----------------------------------|
| **Hash-Based Sharding** | Parallel query execution across shards |
| **Regional Indices** | Smaller indices = faster queries |
| **Keyword Field Types** | Fast exact matches (O(1) lookups) |
| **Index Templates** | Consistent optimal field types |
| **Query Caching** | Repeated queries return instantly |
| **Replica Shards** | Load distribution for reads |
| **Proper Field Mappings** | Efficient indexing and querying |

## Expected Results

With proper configuration:
- **Simple queries**: P50 < 30ms, P95 < 80ms, P99 < 150ms ✅
- **Complex queries**: P50 < 50ms, P95 < 150ms, P99 < 300ms ✅
- **Aggregations**: P50 < 80ms, P95 < 200ms, P99 < 500ms ✅

All targets are achievable with default Elasticsearch settings and proper query design.

