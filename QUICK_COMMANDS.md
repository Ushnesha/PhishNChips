# Quick Command Reference - Cloud E2E Test

## 🚀 One-Command Automated Test

```bash
# Run the complete automated test
./CLOUD_COMMANDS.sh
```

That's it! Everything runs automatically. ⬆️

---

## 📋 Manual Step-by-Step Commands

If you prefer to run each step manually:

### 1. Navigate to Project
```bash
cd /Users/ushnesha/Documents/US\ Admissions/Academic/Sem_1/Distributed\ database\ Systems/Project/Proj_app/PhishNChips
```

### 2. Install Dependencies
```bash
pip3 install -r backend/requirements.txt
pip3 install -r scripts/requirements.txt
```

### 3. Test Cloud Connection ⭐
```bash
python3 scripts/test_cloud_connection.py
```
**Must see:** ✅ All tests passed!

### 4. Initialize Indices
```bash
python3 scripts/setup_elasticsearch.py
```

### 5. Start API (Terminal 1)
```bash
cd backend
uvicorn main_cloud_ready:app --reload --port 8000
```
**Keep this running!**

### 6. Test API Health (Terminal 2)
```bash
curl http://localhost:8000/health
```

### 7. Load Sample Data
```bash
python3 scripts/generate_data.py --count 1000 --send --balanced --api-url http://localhost:8000
```

### 8. Verify Data
```bash
curl http://localhost:8000/stats | python3 -m json.tool
```

### 9. Test Queries
```bash
# All reports
curl "http://localhost:8000/search?size=10"

# High risk only
curl "http://localhost:8000/search?min_risk=0.8&size=20"

# By region
curl "http://localhost:8000/search?region=US&size=10"
```

### 10. Submit Test Report
```bash
curl -X POST "http://localhost:8000/report" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://phishing-test.tk/urgent",
    "risk_score": 0.95,
    "region": "US",
    "reported_by": "manual-test"
  }'
```

### 11. Check Cluster Health
```bash
curl http://localhost:8000/cluster/health | python3 -m json.tool
```

---

## 🎯 Load 1 Million Records (Optional)

```bash
python3 scripts/bulk_load_1m.py \
  --count 1000000 \
  --batch-size 1500 \
  --chunk-size 500 \
  --verify \
  --stats-file test_evidence/cloud_1m_stats.json
```

**Time:** ~10-15 minutes  
**Throughput:** ~1,800-2,000 docs/sec

---

## 📊 Monitor Performance

```bash
python3 scripts/performance_monitor.py \
  --duration 60 \
  --interval 10 \
  --output test_evidence/cloud_performance.json \
  --query-latency
```

---

## 🌐 Access Kibana

Get your Kibana URL from Elastic Cloud console, then:

```bash
# Open Kibana (replace with your URL)
open https://your-deployment-id.kb.us-east-1.aws.found.io:9243
```

**In Kibana:**
1. Stack Management → Index Patterns → Create `phish-*`
2. Discover → View your data
3. Dashboard → Create visualizations

---

## 📸 Collect Evidence

```bash
# Create evidence directory
mkdir -p test_evidence

# Collect all metrics
./scripts/collect_evidence.sh

# View summary
cat test_evidence/EVIDENCE_SUMMARY_*.md
```

---

## 🐛 Troubleshooting

### Connection Test Fails
```bash
# Check .env file
cat .env

# Should have:
DEPLOYMENT_TYPE=cloud
ELASTIC_CLOUD_ID=your-cloud-id
ELASTIC_API_KEY=your-api-key
```

### API Won't Start
```bash
# Check port 8000
lsof -i :8000

# Use different port
uvicorn main_cloud_ready:app --port 8001
```

### Import Errors
```bash
# Reinstall dependencies
pip3 install --upgrade -r backend/requirements.txt
```

### "Index not found" Error
```bash
# Re-initialize indices
python3 scripts/setup_elasticsearch.py
```

---

## ✅ Success Checklist

- [ ] Cloud connection test passes
- [ ] API starts and shows "cloud" deployment
- [ ] 1,000 records load successfully
- [ ] All query endpoints work
- [ ] Stats show correct counts
- [ ] Cluster health is "green"
- [ ] Kibana displays data

---

## ⏱️ Time Estimates

| Task | Time |
|------|------|
| Setup + Dependencies | 2 min |
| Test Connection | 30 sec |
| Initialize Indices | 30 sec |
| Load 1K records | 1-2 min |
| Test Queries | 1 min |
| Load 1M records | 10-15 min |
| **Total (with 1M)** | **15-20 min** |

---

## 🎓 What You're Testing

✅ Cloud deployment  
✅ Distributed database  
✅ Data partitioning  
✅ API integration  
✅ Query processing  
✅ Scalability (1M records)  
✅ Kibana visualization  

---

## 📚 Detailed Guides

- **Full Guide:** [`RUN_CLOUD_E2E.md`](RUN_CLOUD_E2E.md)
- **Cloud Setup:** [`CLOUD_QUICK_START.md`](CLOUD_QUICK_START.md)
- **Migration Guide:** [`CLOUD_DEPLOYMENT.md`](CLOUD_DEPLOYMENT.md)

---

**Ready? Start with:**
```bash
./CLOUD_COMMANDS.sh
```

🚀 **Or follow manual steps above!**

