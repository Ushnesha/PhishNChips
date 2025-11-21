# PhishNChips ML Architecture - Risk Scoring by Elasticsearch

## Data Flow with ML Risk Scoring

```
┌═══════════════════════════════════════════════════════════════════════════════════════════┐
║                          ML-POWERED ARCHITECTURE                                           ║
║            URL → Store → ML Calculate → Add Risk Score → Replicate                        ║
└═══════════════════════════════════════════════════════════════════════════════════════════┘

STEP 1: CLIENT SENDS URL (NO RISK SCORE)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    Browser Extension / Data Generator
         │
         │ Sends ONLY:
         │ {
         │   "url": "http://phishing-site.tk",
         │   "region": "US",
         │   "timestamp": "2025-11-01T12:00:00Z"
         │   // NO risk_score!
         │ }
         ↓
    POST http://localhost:8000/report


STEP 2: API RECEIVES REQUEST (STILL NO RISK SCORE)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌──────────────────────────────────────────────────┐
    │  FastAPI Backend (main_ml.py)                    │
    │                                                  │
    │  ① Validate request                              │
    │  ② Determine index: phish-us                     │
    │  ③ Prepare document (NO risk_score)              │
    │  ④ Send to Elasticsearch WITH ML pipeline       │
    └──────────────┬───────────────────────────────────┘
                   ↓


STEP 3: ELASTICSEARCH RECEIVES & ROUTES TO PRIMARY SHARD
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌──────────────────────────────────────────────────┐
    │  Elasticsearch Coordinator (Node 1)              │
    │                                                  │
    │  Document received:                              │
    │  {                                               │
    │    "url": "http://phishing-site.tk",             │
    │    "region": "US",                               │
    │    "timestamp": "2025-11-01T12:00:00Z"           │
    │    // Still NO risk_score                        │
    │  }                                               │
    │                                                  │
    │  ① Hash document ID                              │
    │  ② Route to Shard 0 (Primary on Node 1)         │
    │  ③ APPLY ML PIPELINE before storing              │
    └──────────────┬───────────────────────────────────┘
                   ↓


STEP 4: ML INGEST PIPELINE PROCESSES DOCUMENT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌──────────────────────────────────────────────────────────────────────────┐
    │  ML INGEST PIPELINE: "phishing-ml-pipeline"                              │
    │  (Runs on Node 1 - Primary Shard)                                        │
    ├──────────────────────────────────────────────────────────────────────────┤
    │                                                                          │
    │  PROCESSOR 1: Feature Extraction                                         │
    │  ┌────────────────────────────────────────────────────────────┐         │
    │  │ Input URL: "http://phishing-site.tk"                        │         │
    │  │                                                             │         │
    │  │ Extract features:                                           │         │
    │  │ • has_https: false                                          │         │
    │  │ • url_length: 28                                            │         │
    │  │ • has_suspicious_keyword: false                             │         │
    │  │ • is_ip_address: false                                      │         │
    │  │ • has_suspicious_tld: true (.tk)                            │         │
    │  │ • has_at_symbol: false                                      │         │
    │  └────────────────────────────────────────────────────────────┘         │
    │                                                                          │
    │  PROCESSOR 2: ML Model Inference                                         │
    │  ┌────────────────────────────────────────────────────────────┐         │
    │  │ ML Model: phishing-detection-model                          │         │
    │  │                                                             │         │
    │  │ Input features → Model → Output                             │         │
    │  │                                                             │         │
    │  │ Calculation (simplified):                                   │         │
    │  │   score = 0.0                                               │         │
    │  │   if !has_https:           score += 0.2                     │         │
    │  │   if has_suspicious_tld:   score += 0.2                     │         │
    │  │   ...                                                       │         │
    │  │                                                             │         │
    │  │ CALCULATED: risk_score = 0.85                               │         │
    │  └────────────────────────────────────────────────────────────┘         │
    │                                                                          │
    │  PROCESSOR 3: Add Risk Score to Document                                 │
    │  ┌────────────────────────────────────────────────────────────┐         │
    │  │ Document now has:                                           │         │
    │  │ {                                                           │         │
    │  │   "url": "http://phishing-site.tk",                         │         │
    │  │   "region": "US",                                           │         │
    │  │   "timestamp": "2025-11-01T12:00:00Z",                      │         │
    │  │   "risk_score": 0.85,  ← ADDED BY ML!                      │         │
    │  │   "ml_processed": true                                      │         │
    │  │ }                                                           │         │
    │  └────────────────────────────────────────────────────────────┘         │
    └──────────────────────────────────────────────────────────────────────────┘
                                    ↓


STEP 5: STORE IN PRIMARY SHARD (WITH RISK SCORE)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌─────────────────────────────────────────────────┐
    │  NODE 1 (US-East)                               │
    │  Primary Shard 0                                │
    ├─────────────────────────────────────────────────┤
    │                                                 │
    │  ① Write to Translog                            │
    │     Document WITH risk_score                    │
    │                                                 │
    │  ② Index in memory                              │
    │     {                                           │
    │       "url": "http://phishing-site.tk",         │
    │       "region": "US",                           │
    │       "timestamp": "2025-11-01T12:00:00Z",      │
    │       "risk_score": 0.85  ← ML calculated      │
    │     }                                           │
    │                                                 │
    │  ③ Replicate to Node 2 and Node 3              │
    └─────────────────────────────────────────────────┘


STEP 6: REPLICATION (WITH RISK SCORE)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    Node 1 (Primary) replicates complete document to replicas:
    
    ┌──────────────────┐         ┌──────────────────┐         ┌──────────────────┐
    │   NODE 1         │         │   NODE 2         │         │   NODE 3         │
    │   [PRIMARY]      │────────►│   [REPLICA]      │         │   [REPLICA]      │◄───┐
    │                  │         │                  │         │                  │    │
    │  Document with   │         │  Document with   │         │  Document with   │    │
    │  risk_score:0.85 │─────────┼─────────────────►│  risk_score:0.85 │    │
    └──────────────────┘         └──────────────────┘         └──────────────────┘    │
                                                                                       │
                                                                                       │
    All nodes now have COMPLETE document with ML-calculated risk_score ─────────────┘


STEP 7: RESPONSE TO CLIENT (WITH RISK SCORE)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ┌──────────────────────────────────────────────────┐
    │  FastAPI retrieves indexed document              │
    │  (now includes ML-calculated risk_score)         │
    └──────────────┬───────────────────────────────────┘
                   ↓
    
    HTTP 201 Created
    {
      "status": "success",
      "report_id": "abc123",
      "risk_score": 0.85,      ← ML-calculated score returned
      "ml_processed": true,
      "index": "phish-us"
    }
                   ↓
    Browser Extension receives ML result
    Updates UI with ML-calculated risk score
```

## Key Benefits of ML Architecture

### 1. Centralized ML Logic
```
✅ ML model lives in Elasticsearch
✅ All nodes use same model
✅ Easy to update model (update pipeline)
✅ No client-side calculation needed
```

### 2. Consistent Risk Scores
```
✅ Same URL always gets same score
✅ Model versioning in Elasticsearch
✅ Reproducible results
✅ Audit trail (ml_processed flag)
```

### 3. Scalable Architecture
```
✅ ML processing distributed across shards
✅ Each shard processes its documents
✅ Parallel ML inference
✅ No bottleneck
```

### 4. Separation of Concerns
```
✅ Client: Collects URL data
✅ API: Routes and validates
✅ Elasticsearch: Calculates risk (ML)
✅ Storage: Distributed with replication
```

## ML Pipeline Configuration

The ML pipeline has three stages:

1. **Feature Extraction**: Extract features from URL
2. **ML Inference**: Run prediction model
3. **Score Integration**: Add risk_score to document

## How to Use

### Start ML-enabled API:

```bash
# Use the ML version
docker-compose exec api-service python3 main_ml.py
```

### Generate data WITHOUT risk scores:

```bash
# Client doesn't calculate risk
python3 scripts/generate_data_ml.py --count 100 --send

# Output shows ML-calculated scores
```

### Query with ML scores:

```bash
# All documents have ML-calculated risk_score
curl "http://localhost:8000/threats?min_risk_score=0.8"
```

## Comparison

### Old Architecture (Heuristic)
```
Client calculates → Send with score → Store as-is
```
**Problems:**
- Inconsistent scoring across clients
- Hard to update logic
- Different versions in browser extensions

### New Architecture (ML)
```
Client sends URL → Elasticsearch ML → Store with score
```
**Benefits:**
- Consistent scoring everywhere
- Easy model updates
- Centralized intelligence
- Better accuracy potential
```

