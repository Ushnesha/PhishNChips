# Elasticsearch Data Format: Input and Output

## 📥 **INPUT DATA** (What is sent to the API)

### **Single Report Input** (`POST /report`)

```json
{
  "url": "http://secure-login.tk/verify-account",
  "risk_score": null,                    // Optional: If null, API calculates it
  "region": "US",                        // Required: US, EU, or ASIA
  "timestamp": "2024-01-15T10:30:45Z",  // Optional: ISO format
  "user_agent": "Mozilla/5.0...",        // Optional: Browser user agent
  "reported_by": "user123",              // Optional: Reporter identifier
  "metadata": {                          // Optional: Additional metadata
    "source": "browser_extension",
    "page_title": "Login Page"
  },
  "use_ml_model": false                  // Optional: Use ML model (true) or rule-based (false)
}
```

### **Bulk Reports Input** (`POST /report/bulk`)

```json
{
  "reports": [
    {
      "url": "http://phishing-site.tk/login",
      "region": "US",
      "use_ml_model": true
    },
    {
      "url": "https://google.com",
      "region": "EU",
      "risk_score": 0.1
    }
  ]
}
```

### **Required Fields:**
- ✅ `url` (string): The suspicious URL
- ✅ `region` (string): Geographic region (US, EU, or ASIA)

### **Optional Fields:**
- `risk_score` (float, 0.0-1.0): Pre-calculated risk score
- `timestamp` (string): ISO format timestamp
- `user_agent` (string): Browser user agent
- `reported_by` (string): Reporter identifier
- `metadata` (object): Additional metadata
- `use_ml_model` (boolean): Use ML model for risk scoring

---

## 📤 **OUTPUT DATA** (What is stored in Elasticsearch)

### **Stored Document Structure**

Each document stored in Elasticsearch contains:

```json
{
  "_id": "abc123def456",                    // Auto-generated document ID
  "_index": "phish-us",                     // Index name (phish-us, phish-eu, phish-asia, phish-global)
  "_source": {
    "url": "http://secure-login.tk/verify-account",
    "risk_score": 0.850,                    // Calculated risk score (0.0-1.0)
    "region": "US",                         // Geographic region
    "timestamp": "2024-01-15T10:30:45Z",   // ISO format timestamp
    "user_agent": "Mozilla/5.0...",         // Browser user agent (if provided)
    "reported_by": "user123",               // Reporter identifier (if provided)
    "metadata": {                           // Additional metadata (if provided)
      "source": "browser_extension",
      "page_title": "Login Page"
    },
    "use_ml_model": false                   // Whether ML model was used
  }
}
```

### **Complete Field List:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `url` | string | ✅ Yes | The suspicious URL |
| `risk_score` | float | ✅ Yes | Risk score (0.0-1.0), calculated if not provided |
| `region` | string | ✅ Yes | Geographic region (US, EU, ASIA) |
| `timestamp` | string | ✅ Yes | ISO format timestamp (auto-generated if not provided) |
| `user_agent` | string | ❌ Optional | Browser user agent |
| `reported_by` | string | ❌ Optional | Reporter identifier |
| `metadata` | object | ❌ Optional | Additional metadata (key-value pairs) |
| `use_ml_model` | boolean | ❌ Optional | Whether ML model was used for scoring |

---

## 🔄 **TRANSFORMATION PROCESS**

### **Step 1: API Receives Input**
```json
{
  "url": "http://phishing.tk",
  "region": "US"
}
```

### **Step 2: API Calculates Risk Score** (if not provided)
- If `risk_score` is `null`:
  - If `use_ml_model: true` → Uses `calculate_risk_score_ml()` (Neural Network)
  - If `use_ml_model: false` or not provided → Uses `calculate_risk_score()` (Rule-based)
- If `risk_score` is provided → Uses provided value

### **Step 3: API Adds Timestamp** (if not provided)
- Auto-generates: `datetime.utcnow().isoformat() + 'Z'`

### **Step 4: API Indexes to Elasticsearch**
- **Regional Index**: `phish-us`, `phish-eu`, or `phish-asia`
- **Global Index**: `phish-global` (all reports)

### **Step 5: Document Stored in ES**
```json
{
  "_id": "auto-generated-id",
  "_index": "phish-us",
  "_source": {
    "url": "http://phishing.tk",
    "risk_score": 0.850,              // Calculated by API
    "region": "US",
    "timestamp": "2024-01-15T10:30:45Z"  // Auto-generated
  }
}
```

---

## 📊 **INDICES STRUCTURE**

### **Regional Indices:**
- `phish-us`: US region reports
- `phish-eu`: EU region reports
- `phish-asia`: Asia region reports

### **Global Index:**
- `phish-global`: All reports from all regions (for cross-region queries)

### **Index Mapping:**
```json
{
  "mappings": {
    "properties": {
      "url": {"type": "text", "fields": {"keyword": {"type": "keyword"}}},
      "risk_score": {"type": "float"},
      "region": {"type": "keyword"},
      "timestamp": {"type": "date"},
      "user_agent": {"type": "text"},
      "reported_by": {"type": "keyword"},
      "metadata": {"type": "object"},
      "use_ml_model": {"type": "boolean"}
    }
  }
}
```

---

## 🔍 **QUERY OUTPUT** (What is returned from ES)

### **Search Query** (`GET /search`)

**Input:**
```
GET /search?region=US&min_risk=0.7&max_risk=1.0&size=100
```

**Output:**
```json
{
  "total": 15234,
  "results": [
    {
      "id": "abc123def456",
      "index": "phish-us",
      "url": "http://secure-login.tk/verify-account",
      "risk_score": 0.850,
      "region": "US",
      "timestamp": "2024-01-15T10:30:45Z",
      "user_agent": "Mozilla/5.0...",
      "reported_by": "user123",
      "metadata": {
        "source": "browser_extension"
      },
      "use_ml_model": false
    }
  ],
  "query": {
    "region": "US",
    "min_risk": 0.7,
    "max_risk": 1.0
  }
}
```

---

## 📝 **EXAMPLES**

### **Example 1: Minimal Input (API calculates risk_score)**

**Input:**
```json
{
  "url": "http://phishing-site.tk/login",
  "region": "US"
}
```

**Stored in ES:**
```json
{
  "_id": "doc123",
  "_index": "phish-us",
  "_source": {
    "url": "http://phishing-site.tk/login",
    "risk_score": 0.750,                    // Calculated by rule-based method
    "region": "US",
    "timestamp": "2024-01-15T10:30:45Z",    // Auto-generated
    "use_ml_model": false
  }
}
```

### **Example 2: ML Model Input**

**Input:**
```json
{
  "url": "http://secure-login.tk/verify",
  "region": "EU",
  "use_ml_model": true
}
```

**Stored in ES:**
```json
{
  "_id": "doc456",
  "_index": "phish-eu",
  "_source": {
    "url": "http://secure-login.tk/verify",
    "risk_score": 0.892,                    // Calculated by ML model
    "region": "EU",
    "timestamp": "2024-01-15T10:30:45Z",
    "use_ml_model": true
  }
}
```

### **Example 3: Pre-calculated Risk Score**

**Input:**
```json
{
  "url": "https://google.com",
  "region": "ASIA",
  "risk_score": 0.1,
  "reported_by": "admin",
  "metadata": {
    "source": "manual_review",
    "verified": true
  }
}
```

**Stored in ES:**
```json
{
  "_id": "doc789",
  "_index": "phish-asia",
  "_source": {
    "url": "https://google.com",
    "risk_score": 0.1,                      // Used as provided
    "region": "ASIA",
    "timestamp": "2024-01-15T10:30:45Z",
    "reported_by": "admin",
    "metadata": {
      "source": "manual_review",
      "verified": true
    },
    "use_ml_model": false
  }
}
```

### **Example 4: Bulk Input**

**Input:**
```json
{
  "reports": [
    {"url": "http://phishing1.tk", "region": "US"},
    {"url": "http://phishing2.tk", "region": "EU"},
    {"url": "https://google.com", "region": "ASIA", "risk_score": 0.05}
  ]
}
```

**Stored in ES:**
- 3 documents indexed (one in each regional index + phish-global)
- Risk scores calculated for first 2, third uses provided score

---

## 🔑 **KEY DIFFERENCES: Input vs Output**

| Aspect | Input | Output (Stored in ES) |
|--------|-------|------------------------|
| `risk_score` | Optional (can be null) | Always present (calculated if missing) |
| `timestamp` | Optional | Always present (auto-generated if missing) |
| `_id` | Not provided | Auto-generated by ES |
| `_index` | Not provided | Determined by `region` |
| `use_ml_model` | Optional (default: false) | Stored if provided |

---

## 📈 **DATA FLOW SUMMARY**

```
Client Input
    ↓
API Endpoint (/report or /report/bulk)
    ↓
Risk Score Calculation (if needed)
    ↓
Timestamp Addition (if needed)
    ↓
Elasticsearch Indexing
    ├─→ Regional Index (phish-us/eu/asia)
    └─→ Global Index (phish-global)
    ↓
Document Stored with _id and _index
    ↓
Queryable via /search endpoint
```

---

## 🎯 **SUMMARY**

**Input (API):**
- Minimal required: `url` + `region`
- Optional: `risk_score`, `timestamp`, `user_agent`, `reported_by`, `metadata`, `use_ml_model`

**Output (Elasticsearch):**
- Always includes: `url`, `risk_score`, `region`, `timestamp`
- May include: `user_agent`, `reported_by`, `metadata`, `use_ml_model`
- Auto-generated: `_id` (document ID), `_index` (index name)

**Transformation:**
- API calculates `risk_score` if not provided
- API adds `timestamp` if not provided
- API determines index based on `region`
- API indexes to both regional and global indices

