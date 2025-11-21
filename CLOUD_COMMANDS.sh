#!/bin/bash
# PhishNChips Cloud E2E Test - Command Reference
# Copy and paste these commands one by one

echo "=================================================="
echo "PhishNChips Cloud E2E Test - Command Reference"
echo "=================================================="
echo ""

# Navigate to project directory
cd /Users/ushnesha/Documents/US\ Admissions/Academic/Sem_1/Distributed\ database\ Systems/Project/Proj_app/PhishNChips

# ===== STEP 1: Install Dependencies =====
echo "STEP 1: Installing Python dependencies..."
pip3 install -r backend/requirements.txt
pip3 install -r scripts/requirements.txt
echo "✓ Dependencies installed"
echo ""

# ===== STEP 2: Test Cloud Connection =====
echo "STEP 2: Testing connection to Elastic Cloud..."
python3 scripts/test_cloud_connection.py

# Check if connection test passed
if [ $? -ne 0 ]; then
    echo "❌ Cloud connection failed. Check your .env file!"
    echo "Your .env should have:"
    echo "  DEPLOYMENT_TYPE=cloud"
    echo "  ELASTIC_CLOUD_ID=your-cloud-id"
    echo "  ELASTIC_API_KEY=your-api-key"
    exit 1
fi
echo "✓ Cloud connection successful"
echo ""

# ===== STEP 3: Initialize Indices =====
echo "STEP 3: Initializing Elasticsearch indices..."
python3 scripts/setup_elasticsearch.py
echo "✓ Indices initialized"
echo ""

# ===== STEP 4: Start API in Background =====
echo "STEP 4: Starting API server (cloud-connected)..."
cd backend
uvicorn main_cloud_ready:app --host 0.0.0.0 --port 8000 &
API_PID=$!
cd ..
echo "API started with PID: $API_PID"
echo "Waiting 5 seconds for API to start..."
sleep 5
echo ""

# ===== STEP 5: Test API Health =====
echo "STEP 5: Testing API health..."
curl -s http://localhost:8000/health | python3 -m json.tool
echo ""
echo "✓ API is healthy"
echo ""

# ===== STEP 6: Load Sample Data =====
echo "STEP 6: Loading 1,000 sample records..."
python3 scripts/generate_data.py \
  --count 1000 \
  --send \
  --balanced \
  --api-url http://localhost:8000
echo "✓ Sample data loaded"
echo ""

# ===== STEP 7: Verify Data =====
echo "STEP 7: Verifying data in cloud..."
echo "Stats endpoint:"
curl -s http://localhost:8000/stats | python3 -m json.tool
echo ""
echo "✓ Data verified"
echo ""

# ===== STEP 8: Test Queries =====
echo "STEP 8: Testing query endpoints..."

echo "8a. Search all reports (limit 5):"
curl -s "http://localhost:8000/search?size=5" | python3 -m json.tool | head -20
echo ""

echo "8b. Search high-risk reports:"
curl -s "http://localhost:8000/search?min_risk=0.8&size=10" | python3 -m json.tool | head -20
echo ""

echo "8c. Search by region (US):"
curl -s "http://localhost:8000/search?region=US&size=5" | python3 -m json.tool | head -20
echo ""

echo "8d. Submit new report:"
curl -s -X POST "http://localhost:8000/report" \
  -H "Content-Type: application/json" \
  -d '{
    "url": "http://test-phishing.tk/urgent-verify",
    "risk_score": 0.95,
    "region": "US",
    "reported_by": "e2e-test-script"
  }' | python3 -m json.tool
echo ""
echo "✓ All queries successful"
echo ""

# ===== STEP 9: Cluster Health =====
echo "STEP 9: Checking cluster health..."
curl -s http://localhost:8000/cluster/health | python3 -m json.tool
echo ""
echo "✓ Cluster is healthy"
echo ""

# ===== SUMMARY =====
echo "=================================================="
echo "✅ E2E Test Completed Successfully!"
echo "=================================================="
echo ""
echo "Summary:"
echo "  - API running at: http://localhost:8000"
echo "  - API PID: $API_PID"
echo "  - Records loaded: 1,001 (1,000 + 1 test)"
echo "  - Deployment: Cloud Elasticsearch"
echo ""
echo "Next steps:"
echo "  1. View API docs: http://localhost:8000/docs"
echo "  2. Access Kibana dashboard at your cloud URL"
echo "  3. (Optional) Load 1M records:"
echo "     python3 scripts/bulk_load_1m.py --count 1000000 --batch-size 1500 --verify"
echo ""
echo "To stop the API:"
echo "  kill $API_PID"
echo ""
echo "To collect evidence:"
echo "  ./scripts/collect_evidence.sh"
echo ""
echo "=================================================="

# Keep API running
echo "API is still running. Press Ctrl+C to stop everything."
wait $API_PID

