from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from elasticsearch import Elasticsearch, exceptions as es_exceptions
from elasticsearch.helpers import bulk
import logging
import numpy as np
import asyncio
from concurrent.futures import ThreadPoolExecutor

# Import cloud-aware configuration
from config import es_config, api_config

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="PhishNChips API",
    description="Distributed Phishing Intelligence Platform",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=api_config.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Elasticsearch client with cloud support
try:
    client_args = es_config.get_client_args()
    logger.info(f"Initializing Elasticsearch client: {es_config}")
    logger.info(f"Client args: {client_args}")
    
    es_client = Elasticsearch(**client_args)
    
    # Test connection
    if es_client.ping():
        info = es_client.info()
        logger.info(f"Connected to Elasticsearch {info['version']['number']}")
        logger.info(f"Cluster: {info['cluster_name']}")
    else:
        logger.error("Failed to ping Elasticsearch")
        
except Exception as e:
    logger.error(f"Failed to initialize Elasticsearch client: {e}")
    raise


# Pydantic models
class PhishingReport(BaseModel):
    """Model for incoming phishing reports (ML mode - no risk_score required)"""
    url: str = Field(..., description="The suspicious URL")
    risk_score: Optional[float] = Field(None, ge=0.0, le=1.0, description="Risk score (optional, will be calculated if missing)")
    region: str = Field(..., description="Geographic region (US, EU, ASIA)")
    timestamp: Optional[str] = Field(None, description="ISO format timestamp")
    user_agent: Optional[str] = Field(None, description="Browser user agent")
    reported_by: Optional[str] = Field(None, description="Reporter identifier")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")
    use_ml_model: Optional[bool] = Field(False, description="Use ML model for risk scoring (True) or rule-based (False)")


class QueryParams(BaseModel):
    """Model for query parameters"""
    region: Optional[str] = None
    min_risk_score: Optional[float] = 0.0
    max_risk_score: Optional[float] = 1.0
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class BulkPhishingReports(BaseModel):
    """Model for bulk phishing report submission"""
    reports: List[PhishingReport] = Field(..., min_items=1, max_items=5000, description="List of phishing reports (1-5000)")
    skip_duplicate_check: Optional[bool] = Field(False, description="Skip duplicate URL check for maximum throughput")


# Helper functions
def extract_url_features(url: str) -> Dict[str, float]:
    """
    Extract features from URL for ML model
    Returns a dictionary of features
    """
    import re
    from urllib.parse import urlparse
    
    url_lower = url.lower()
    parsed = urlparse(url)
    domain = parsed.netloc or parsed.path.split('/')[0]
    path = parsed.path
    
    features = {
        # Protocol features
        'has_https': 1.0 if url_lower.startswith('https') else 0.0,
        'has_http': 1.0 if url_lower.startswith('http') else 0.0,
        
        # URL structure features
        'url_length': float(len(url)),
        'domain_length': float(len(domain)),
        'path_length': float(len(path)),
        'num_dots': float(domain.count('.')),
        'num_hyphens': float(domain.count('-')),
        'num_slashes': float(url.count('/')),
        'num_question_marks': float(url.count('?')),
        'num_equals': float(url.count('=')),
        'num_ampersands': float(url.count('&')),
        
        # Domain features
        'subdomain_count': float(len(domain.split('.')) - 2) if '.' in domain else 0.0,
        'has_ip_address': 1.0 if re.search(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', url) else 0.0,
        
        # Suspicious TLDs
        'suspicious_tld': 1.0 if any(domain.endswith(tld) for tld in ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top', '.work', '.date', '.loan']) else 0.0,
        'legitimate_tld': 1.0 if any(domain.endswith(tld) for tld in ['.com', '.org', '.net', '.edu', '.gov']) else 0.0,
        
        # Suspicious keywords
        'has_login': 1.0 if 'login' in url_lower else 0.0,
        'has_verify': 1.0 if 'verify' in url_lower else 0.0,
        'has_account': 1.0 if 'account' in url_lower else 0.0,
        'has_update': 1.0 if 'update' in url_lower else 0.0,
        'has_confirm': 1.0 if 'confirm' in url_lower else 0.0,
        'has_secure': 1.0 if 'secure' in url_lower else 0.0,
        'has_banking': 1.0 if 'banking' in url_lower else 0.0,
        'has_suspended': 1.0 if 'suspended' in url_lower else 0.0,
        'has_urgent': 1.0 if 'urgent' in url_lower else 0.0,
        
        # Brand impersonation keywords
        'has_paypal': 1.0 if 'paypal' in url_lower else 0.0,
        'has_amazon': 1.0 if 'amazon' in url_lower else 0.0,
        'has_apple': 1.0 if 'apple' in url_lower else 0.0,
        'has_microsoft': 1.0 if 'microsoft' in url_lower else 0.0,
        'has_google': 1.0 if 'google' in url_lower else 0.0,
        
        # Path features
        'path_depth': float(len([p for p in path.split('/') if p])),
        'has_file_extension': 1.0 if '.' in path.split('/')[-1] and len(path.split('/')[-1].split('.')) > 1 else 0.0,
    }
    
    return features


def calculate_risk_score(url: str) -> float:
    """
    Rule-based risk score calculation (heuristic approach)
    Fast and deterministic, good for baseline scoring
    """
    import re
    
    url_lower = url.lower()
    risk_score = 0.1  # Base score
    
    # Feature 1: HTTPS check
    if not url_lower.startswith('https'):
        risk_score += 0.2
    
    # Feature 2: Suspicious keywords
    suspicious_keywords = ['login', 'verify', 'account', 'update', 'confirm', 'secure', 'banking']
    if any(keyword in url_lower for keyword in suspicious_keywords):
        risk_score += 0.3
    
    # Feature 3: Suspicious TLDs
    suspicious_tlds = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top']
    if any(url_lower.endswith(tld) for tld in suspicious_tlds):
        risk_score += 0.25
    
    # Feature 4: IP address in URL
    if re.search(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', url):
        risk_score += 0.3
    
    # Feature 5: Excessive subdomains
    domain_parts = url.split('://')[1].split('/')[0].split('.')
    if len(domain_parts) > 3:
        risk_score += 0.15
    
    # Normalize to 0.0-1.0
    risk_score = min(max(risk_score, 0.0), 1.0)
    
    return round(risk_score, 3)


def _get_feature_vector(features: Dict[str, float]) -> np.ndarray:
    """Convert features dictionary to normalized feature vector"""
    return np.array([
        features['has_https'],
        features['has_http'],
        features['url_length'] / 200.0,  # Normalize
        features['domain_length'] / 100.0,
        features['path_length'] / 100.0,
        features['num_dots'] / 10.0,
        features['num_hyphens'] / 10.0,
        features['subdomain_count'] / 5.0,
        features['has_ip_address'],
        features['suspicious_tld'],
        features['legitimate_tld'],
        features['has_login'],
        features['has_verify'],
        features['has_account'],
        features['has_update'],
        features['has_confirm'],
        features['has_secure'],
        features['has_banking'],
        features['has_suspended'],
        features['has_urgent'],
        features['has_paypal'],
        features['has_amazon'],
        features['has_apple'],
        features['has_microsoft'],
        features['has_google'],
        features['path_depth'] / 10.0,
        features['has_file_extension'],
    ], dtype=np.float32)


def _load_ml_model():
    """Load TensorFlow/Keras neural network model"""
    import os
    from pathlib import Path
    
    model_path = Path(__file__).parent / 'models' / 'phishing_nn_model.h5'
    
    try:
        import tensorflow as tf
        if model_path.exists():
            logger.info(f"Loading trained ML model from {model_path}")
            return tf.keras.models.load_model(model_path)
        else:
            # Create and return a default model if no trained model exists
            logger.warning(f"No trained model found at {model_path}, using default model")
            return _create_default_model()
    except ImportError:
        logger.warning("TensorFlow not installed, falling back to weighted linear model")
        return None
    except Exception as e:
        logger.error(f"Error loading ML model: {e}, falling back to weighted linear model")
        return None


def _create_default_model():
    """Create a default neural network model structure"""
    try:
        import tensorflow as tf
        from tensorflow import keras
        from tensorflow.keras import layers
        
        # Create model architecture
        model = keras.Sequential([
            layers.Dense(64, activation='relu', input_shape=(27,), name='dense_1'),
            layers.Dropout(0.3, name='dropout_1'),
            layers.Dense(32, activation='relu', name='dense_2'),
            layers.Dropout(0.2, name='dropout_2'),
            layers.Dense(16, activation='relu', name='dense_3'),
            layers.Dense(1, activation='sigmoid', name='output')
        ])
        
        # Compile model
        model.compile(
            optimizer='adam',
            loss='binary_crossentropy',
            metrics=['accuracy']
        )
        
        logger.info("Using default neural network model (not trained)")
        return model
        
    except ImportError:
        return None


def calculate_risk_score_ml(url: str) -> float:
    """
    ML-based risk score calculation using TensorFlow/Keras Neural Network
    Uses trained model if available, otherwise falls back to weighted linear model
    """
    import numpy as np
    
    # Extract features
    features = extract_url_features(url)
    
    # Convert to feature vector
    feature_vector = _get_feature_vector(features)
    feature_vector = feature_vector.reshape(1, -1)
    
    # Try to load and use TensorFlow/Keras model
    model = _load_ml_model()
    
    if model is not None:
        try:
            import tensorflow as tf
            # Predict using neural network
            prediction = model.predict(feature_vector, verbose=0)
            risk_score = float(prediction[0][0])
            
            risk_score = max(0.0, min(1.0, risk_score))
            
            logger.debug(f"Neural network predicted risk_score: {risk_score:.3f}")
            return round(risk_score, 3)
            
        except Exception as e:
            logger.warning(f"Neural network prediction failed: {e}, falling back to weighted linear")

    logger.debug("Using fallback weighted linear model")
    
    weights = np.array([
        -0.15, 0.20, 0.10, 0.05, 0.08, 0.12, 0.10, 0.15, 0.30, 0.25,
        -0.10, 0.25, 0.20, 0.15, 0.15, 0.15, 0.10, 0.20, 0.18, 0.15,
        0.22, 0.22, 0.22, 0.22, 0.22, 0.08, 0.05
    ], dtype=np.float32)
    
    raw_score = np.dot(feature_vector.flatten(), weights)
    risk_score = 1.0 / (1.0 + np.exp(-raw_score))
    risk_score = max(0.0, min(1.0, risk_score))
    
    return round(float(risk_score), 3)


def get_index_name(region: str) -> str:
    """Get index name for a given region"""
    region_lower = region.lower()
    if region_lower in ['us', 'eu', 'asia']:
        return f"phish-{region_lower}"
    raise ValueError(f"Invalid region: {region}")


def check_url_exists(url: str) -> Optional[Dict]:
    """
    Check if URL already exists in Elasticsearch
    Returns existing document if found, None otherwise
    """
    try:
        try:
            response = es_client.search(
                index="phish-global",
                query={
                    "term": {
                        "url": url  # Exact match (case-sensitive)
                    }
                },
                size=1,
                _source=["url", "risk_score", "region", "timestamp"]
            )
            
            hits = response['hits']['hits']
            if hits:
                existing_doc = hits[0]['_source']
                if existing_doc.get('url') == url:
                    logger.info(f"URL already exists in ES: {url[:50]}... (risk_score: {existing_doc.get('risk_score')})")
                    return existing_doc
        except Exception as e:
            logger.debug(f"Exact match search failed: {e}")
        
        try:
            response = es_client.search(
                index="phish-global",
                query={
                    "bool": {
                        "should": [
                            {"term": {"url": url.lower()}},  # Lowercase match
                            {"match": {"url": url}}  # Text match
                        ],
                        "minimum_should_match": 1
                    }
                },
                size=10, 
                _source=["url", "risk_score", "region", "timestamp"]
            )
            
            hits = response['hits']['hits']
            # Find exact match (case-insensitive)
            for hit in hits:
                existing_doc = hit['_source']
                if existing_doc.get('url', '').lower() == url.lower():
                    logger.info(f"URL already exists in ES (case-insensitive): {url[:50]}... (risk_score: {existing_doc.get('risk_score')})")
                    return existing_doc
        except Exception as e:
            logger.debug(f"Case-insensitive search failed: {e}")
        
        for region in ['us', 'eu', 'asia']:
            try:
                response = es_client.search(
                    index=f"phish-{region}",
                    query={
                        "term": {
                            "url": url.lower()
                        }
                    },
                    size=1,
                    _source=["url", "risk_score", "region", "timestamp"]
                )
                hits = response['hits']['hits']
                if hits:
                    existing_doc = hits[0]['_source']
                    logger.info(f"URL already exists in ES ({region}): {url[:50]}... (risk_score: {existing_doc.get('risk_score')})")
                    return existing_doc
            except Exception:
                continue
        
        return None
        
    except Exception as e:
        logger.warning(f"Error checking URL existence: {e}")
        return None


# API Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "PhishNChips API",
        "version": "1.0.0",
        "deployment": "cloud" if es_config.is_cloud() else "local",
        "status": "operational"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check Elasticsearch connection
        es_health = es_client.cluster.health()
        
        return {
            "status": "healthy",
            "deployment": "cloud" if es_config.is_cloud() else "local",
            "elasticsearch": {
                "cluster_status": es_health["status"],
                "nodes": es_health["number_of_nodes"],
                "active_shards": es_health["active_shards"]
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail=f"Service unhealthy: {str(e)}")


@app.get("/analyze")
async def analyze_url(url: str = Query(..., description="URL to analyze"), use_ml: bool = Query(True, description="Use ML model for scoring")):
    """
    Analyze a URL and return risk score without storing it.
    This endpoint is used by the browser extension for real-time analysis.
    """
    try:
        # Extract features
        features = extract_url_features(url)
        
        # Calculate risk score
        if use_ml:
            risk_score = calculate_risk_score_ml(url)
            method = "ml"
        else:
            risk_score = calculate_risk_score(url)
            method = "rule-based"
        
        # Convert features to a format compatible with the extension
        # Map backend feature names to extension feature names
        extension_features = {
            'hasHTTPS': bool(features.get('has_https', 0)),
            'isIPAddress': bool(features.get('has_ip_address', 0)),
            'hasSuspiciousKeyword': bool(
                features.get('has_login', 0) or
                features.get('has_verify', 0) or
                features.get('has_account', 0) or
                features.get('has_update', 0) or
                features.get('has_confirm', 0) or
                features.get('has_secure', 0) or
                features.get('has_banking', 0) or
                features.get('has_suspended', 0) or
                features.get('has_urgent', 0)
            ),
            'hasSuspiciousTLD': bool(features.get('suspicious_tld', 0)),
            'hasExcessiveSubdomains': bool(features.get('subdomain_count', 0) > 3),
            'isUrlShortener': False,  # Not in backend features, will be checked locally if needed
            'hasAtSymbol': '@' in url,
            'hasUnusualPort': False,  # Will be checked from URL parsing
            'domainLength': int(features.get('domain_length', 0))
        }
        
        return {
            "url": url,
            "risk_score": risk_score,
            "features": extension_features,
            "method": method,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error analyzing URL: {e}")
        raise HTTPException(status_code=500, detail=f"Error analyzing URL: {str(e)}")


@app.post("/report", status_code=201)
async def report_phishing(report: PhishingReport):
    """Submit a phishing report (checks ES first, calculates risk_score if not provided and URL is new)"""
    try:
        # Check if URL already exists in Elasticsearch
        existing_doc = check_url_exists(report.url)
        
        if existing_doc:
            # URL already exists - use existing risk_score
            logger.info(f"URL already exists in ES, using existing risk_score: {existing_doc.get('risk_score')}")
            return {
                "status": "success",
                "message": "URL already exists in Elasticsearch",
                "existing": True,
                "risk_score": existing_doc.get('risk_score'),
                "region": existing_doc.get('region'),
                "timestamp": existing_doc.get('timestamp')
            }
        
        # URL is new - proceed with indexing
        # Set timestamp if not provided
        if not report.timestamp:
            report.timestamp = datetime.utcnow().isoformat() + 'Z'
        
        # Get regional index
        index_name = get_index_name(report.region)
        
        # Prepare document
        doc = report.dict(exclude_none=True)  # Exclude None values
        
        # Calculate risk_score if not provided
        if report.risk_score is None:
            if report.use_ml_model:
                # Use ML model for risk scoring
                doc['risk_score'] = calculate_risk_score_ml(report.url)
                logger.info(f"ML model calculated risk_score: {doc['risk_score']:.3f} for new URL: {report.url[:50]}...")
            else:
                # Use rule-based heuristic
                doc['risk_score'] = calculate_risk_score(report.url)
                logger.info(f"Rule-based calculated risk_score: {doc['risk_score']:.3f} for new URL: {report.url[:50]}...")
        
        # Index to regional index (risk_score already calculated in Python)
        response = es_client.index(
            index=index_name,
            document=doc,
            refresh='wait_for'
        )
        
        # Also index to global index
        es_client.index(
            index="phish-global",
            document=doc
        )
        
        logger.info(f"Indexed new report {response['_id']} to {index_name}")
        
        return {
            "status": "success",
            "message": "Phishing report submitted successfully",
            "existing": False,
            "report_id": response['_id'],
            "index": index_name,
            "region": report.region,
            "risk_score": doc.get('risk_score')  # Return calculated score
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except es_exceptions.RequestError as e:
        logger.error(f"Elasticsearch request error: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid request: {str(e)}")
    except Exception as e:
        logger.error(f"Error indexing report: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.post("/report/bulk", status_code=201)
async def report_phishing_bulk(bulk_reports: BulkPhishingReports):
    try:
        if len(bulk_reports.reports) == 0:
            raise HTTPException(status_code=400, detail="No reports provided")
        
        if len(bulk_reports.reports) > 5000:
            raise HTTPException(status_code=400, detail="Maximum 5000 reports per bulk request")
        
        start_time = datetime.utcnow()
        timestamp_str = start_time.isoformat() + 'Z'
        
        # Prepare documents in parallel (CPU-bound operations)
        def prepare_document(report: PhishingReport) -> tuple:
            try:
                # Set timestamp if not provided
                if not report.timestamp:
                    report.timestamp = timestamp_str
                
                # Get regional index
                index_name = get_index_name(report.region)
                
                # Prepare document
                doc = report.dict(exclude_none=True)
                
                # Calculate risk_score if not provided
                if report.risk_score is None:
                    if report.use_ml_model:
                        doc['risk_score'] = calculate_risk_score_ml(report.url)
                    else:
                        doc['risk_score'] = calculate_risk_score(report.url)
                
                return (doc, index_name, None)
            except Exception as e:
                return (None, None, str(e))
        
        # Prepare all documents
        prepared_docs = []
        errors = []
        
        # Use thread pool for parallel document preparation
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = [loop.run_in_executor(executor, prepare_document, report) 
                      for report in bulk_reports.reports]
            results_list = await asyncio.gather(*futures)
        
        for i, (doc, index_name, error) in enumerate(results_list):
            if error:
                errors.append({
                    "index": i,
                    "url": bulk_reports.reports[i].url[:50] + "..." if len(bulk_reports.reports[i].url) > 50 else bulk_reports.reports[i].url,
                    "error": error
                })
            else:
                prepared_docs.append((doc, index_name, bulk_reports.reports[i].url))
        
        if not prepared_docs:
            return {
                "status": "completed",
                "total": len(bulk_reports.reports),
                "successful": 0,
                "failed": len(bulk_reports.reports),
                "new_urls": 0,
                "existing_urls": 0,
                "errors": errors
            }
        
        bulk_actions = []
        for doc, index_name, url in prepared_docs:
            # Regional index
            bulk_actions.append({
                "_index": index_name,
                "_source": doc
            })
            # Global index
            bulk_actions.append({
                "_index": "phish-global",
                "_source": doc
            })
        
        def execute_bulk():
            """Execute bulk indexing (runs in thread pool)"""
            try:
                success_count, failed_items = bulk(
                    es_client,
                    bulk_actions,
                    chunk_size=1000,  
                    request_timeout=120,
                    max_retries=3,
                    raise_on_error=False
                )
                return success_count, failed_items
            except Exception as e:
                logger.error(f"Bulk indexing error: {e}")
                return 0, []
        
        success_count, failed_items = await asyncio.to_thread(execute_bulk)
        
        documents_indexed = success_count // 2
        failed_count = len(failed_items) // 2 if failed_items else 0
        
        elapsed_time = (datetime.utcnow() - start_time).total_seconds()
        throughput = len(bulk_reports.reports) / elapsed_time if elapsed_time > 0 else 0
        
        logger.info(
            f"Bulk processing completed: {documents_indexed} documents indexed, "
            f"{failed_count} failed, throughput: {throughput:.0f} reports/sec"
        )
        
        return {
            "status": "completed",
            "total": len(bulk_reports.reports),
            "successful": documents_indexed,
            "failed": failed_count + len(errors),
            "new_urls": documents_indexed,
            "existing_urls": 0,  
            "throughput_reports_per_sec": round(throughput, 2),
            "elapsed_seconds": round(elapsed_time, 3),
            "errors": errors[:10] if errors else []  
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Bulk indexing error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Bulk indexing failed: {str(e)}")


@app.get("/search")
async def search_reports(
    q: Optional[str] = Query(None, description="Search query (searches URL field)"),
    region: Optional[str] = Query(None, description="Filter by region (US, EU, ASIA)"),
    min_risk: float = Query(0.0, ge=0.0, le=1.0, description="Minimum risk score"),
    max_risk: float = Query(1.0, ge=0.0, le=1.0, description="Maximum risk score"),
    size: int = Query(100, ge=1, le=1000, description="Number of results"),
    from_: int = Query(0, ge=0, description="Offset for pagination", alias="from")
):
    """Search phishing reports"""
    try:
        # Build query
        must_clauses = [
            {"range": {"risk_score": {"gte": min_risk, "lte": max_risk}}}
        ]
        
        if region:
            must_clauses.append({"term": {"region": region.upper()}})
        
        if q:
            url_query = {
                "bool": {
                    "should": [
                        {"term": {"url": q}}, 
                        {"match": {"url": q}}  
                    ],
                    "minimum_should_match": 1
                }
            }
            must_clauses.append(url_query)
        
        query_body = {
            "query": {
                "bool": {
                    "must": must_clauses
                }
            },
            "sort": [
                {"timestamp": "desc"},
                {"risk_score": "desc"}
            ],
            "size": size,
            "from": from_
        }
        
        # Determine index
        index = get_index_name(region) if region else "phish-*"
        
        # Execute search
        response = es_client.search(
            index=index,
            body=query_body
        )
        
        # Format results
        hits = response['hits']['hits']
        results = [
            {
                "id": hit['_id'],
                "index": hit['_index'],
                **hit['_source']
            }
            for hit in hits
        ]
        
        return {
            "total": response['hits']['total']['value'],
            "results": results,
            "query": {
                "q": q,
                "region": region,
                "min_risk": min_risk,
                "max_risk": max_risk
            }
        }
        
    except Exception as e:
        logger.error(f"Search error: {e}")
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.get("/stats")
async def get_statistics():
    """Get aggregate statistics"""
    try:
        stats = {
            "regions": {},
            "total": 0,
            "deployment": "cloud" if es_config.is_cloud() else "local"
        }
        
        for region in ['us', 'eu', 'asia']:
            index = f"phish-{region}"
            try:
                count = es_client.count(index=index)['count']
                stats['regions'][region.upper()] = count
                stats['total'] += count
            except es_exceptions.NotFoundError:
                stats['regions'][region.upper()] = 0
        
        agg_result = es_client.search(
            index='phish-*',
            size=0,
            body={
                'aggs': {
                    'risk_distribution': {
                        'histogram': {
                            'field': 'risk_score',
                            'interval': 0.1
                        }
                    },
                    'avg_risk': {
                        'avg': {'field': 'risk_score'}
                    }
                }
            }
        )
        
        stats['risk_distribution'] = agg_result['aggregations']['risk_distribution']['buckets']
        stats['avg_risk_score'] = agg_result['aggregations']['avg_risk']['value']
        
        return stats
        
    except Exception as e:
        logger.error(f"Statistics error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")


@app.get("/cluster/health")
async def cluster_health():
    """Get Elasticsearch cluster health"""
    try:
        health = es_client.cluster.health()
        stats = es_client.cluster.stats()
        
        return {
            "deployment": "cloud" if es_config.is_cloud() else "local",
            "cluster_name": health["cluster_name"],
            "status": health["status"],
            "nodes": {
                "total": health["number_of_nodes"],
                "data": health["number_of_data_nodes"]
            },
            "shards": {
                "active": health["active_shards"],
                "primary": health["active_primary_shards"],
                "relocating": health["relocating_shards"],
                "initializing": health["initializing_shards"],
                "unassigned": health["unassigned_shards"]
            },
            "indices": stats["indices"]["count"],
            "documents": stats["indices"]["docs"]["count"],
            "store_size_bytes": stats["indices"]["store"]["size_in_bytes"]
        }
        
    except Exception as e:
        logger.error(f"Cluster health error: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get cluster health: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=api_config.host,
        port=api_config.port,
        reload=api_config.reload
    )

