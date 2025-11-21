"""
PhishNChips FastAPI Backend
Main API service for distributed phishing intelligence platform
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from elasticsearch import Elasticsearch, exceptions as es_exceptions
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="PhishNChips API",
    description="Distributed Phishing Intelligence Platform",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Elasticsearch configuration
ES_HOSTS = os.getenv("ELASTICSEARCH_HOSTS", "http://localhost:9200").split(",")
es_client = Elasticsearch(
    ES_HOSTS,
    retry_on_timeout=True,
    max_retries=3,
    request_timeout=30
)

# Pydantic models
class PhishingReport(BaseModel):
    """Model for incoming phishing reports"""
    url: str = Field(..., description="The suspicious URL")
    risk_score: float = Field(..., ge=0.0, le=1.0, description="Risk score between 0 and 1")
    region: str = Field(..., description="Geographic region (US, EU, ASIA)")
    timestamp: Optional[str] = Field(None, description="ISO format timestamp")
    user_agent: Optional[str] = Field(None, description="Browser user agent")
    reported_by: Optional[str] = Field(None, description="Reporter identifier")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata")
    
    @validator('timestamp', pre=True, always=True)
    def set_timestamp(cls, v):
        return v or datetime.utcnow().isoformat()
    
    @validator('region')
    def validate_region(cls, v):
        valid_regions = ['US', 'EU', 'ASIA', 'us', 'eu', 'asia']
        if v.upper() not in [r.upper() for r in valid_regions]:
            raise ValueError(f"Region must be one of {valid_regions}")
        return v.upper()


class ThreatResponse(BaseModel):
    """Model for threat query responses"""
    total_threats: int
    threats: List[Dict[str, Any]]
    query_time_ms: int


class HotspotResponse(BaseModel):
    """Model for hotspot aggregation responses"""
    region: str
    threat_count: int
    avg_risk_score: float
    high_risk_count: int


# Helper functions
def get_index_name(region: str) -> str:
    """Get the index name for a specific region"""
    region_lower = region.lower()
    if region_lower in ['us', 'usa', 'us-east']:
        return "phish-us"
    elif region_lower in ['eu', 'europe', 'eu-central']:
        return "phish-eu"
    elif region_lower in ['asia', 'asia-south']:
        return "phish-asia"
    return "phish-global"


def ensure_indices():
    """Ensure all required indices exist with proper mappings"""
    indices = ['phish-us', 'phish-eu', 'phish-asia', 'phish-global']
    
    mapping = {
        "mappings": {
            "properties": {
                "url": {"type": "keyword"},
                "risk_score": {"type": "float"},
                "region": {"type": "keyword"},
                "timestamp": {"type": "date"},
                "user_agent": {"type": "text"},
                "reported_by": {"type": "keyword"},
                "metadata": {"type": "object"},
                "location": {"type": "geo_point"}
            }
        },
        "settings": {
            "number_of_shards": 2,
            "number_of_replicas": 2,
            "refresh_interval": "1s"
        }
    }
    
    for index in indices:
        try:
            if not es_client.indices.exists(index=index):
                es_client.indices.create(index=index, body=mapping)
                logger.info(f"Created index: {index}")
            else:
                logger.info(f"Index already exists: {index}")
        except Exception as e:
            logger.error(f"Error creating index {index}: {e}")


# API Endpoints
@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    logger.info("Starting PhishNChips API...")
    logger.info(f"Connecting to Elasticsearch hosts: {ES_HOSTS}")
    
    # Check Elasticsearch connection
    try:
        info = es_client.info()
        logger.info(f"Connected to Elasticsearch cluster: {info['cluster_name']}")
    except Exception as e:
        logger.error(f"Failed to connect to Elasticsearch: {e}")
        raise
    
    # Ensure indices exist
    ensure_indices()
    logger.info("PhishNChips API is ready!")


@app.get("/")
async def root():
    """Health check endpoint"""
    try:
        cluster_health = es_client.cluster.health()
        return {
            "status": "online",
            "service": "PhishNChips API",
            "version": "1.0.0",
            "cluster_health": cluster_health['status'],
            "nodes": cluster_health['number_of_nodes']
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "degraded",
            "service": "PhishNChips API",
            "error": str(e)
        }


@app.post("/report", status_code=201)
async def report_phishing(report: PhishingReport):
    """
    Submit a phishing report
    
    This endpoint receives phishing reports from browser extensions
    and indexes them in the appropriate regional Elasticsearch index.
    """
    try:
        # Determine target index based on region
        index_name = get_index_name(report.region)
        
        # Prepare document
        doc = report.dict()
        
        # Index to Elasticsearch
        response = es_client.index(
            index=index_name,
            document=doc,
            refresh='wait_for'  # Wait for the document to be searchable
        )
        
        # Also index to global index for cross-regional queries
        es_client.index(
            index="phish-global",
            document=doc
        )
        
        logger.info(f"Indexed report {response['_id']} to {index_name}")
        
        return {
            "status": "success",
            "message": "Phishing report submitted successfully",
            "report_id": response['_id'],
            "index": index_name,
            "region": report.region
        }
    
    except es_exceptions.RequestError as e:
        logger.error(f"Elasticsearch request error: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid request: {str(e)}")
    except Exception as e:
        logger.error(f"Error submitting report: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to submit report: {str(e)}")


@app.get("/threats", response_model=ThreatResponse)
async def get_threats(
    region: Optional[str] = Query(None, description="Filter by region (US, EU, ASIA)"),
    min_risk_score: float = Query(0.0, ge=0.0, le=1.0, description="Minimum risk score"),
    hours: int = Query(24, ge=1, le=168, description="Look back hours"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum results to return")
):
    """
    Retrieve recent phishing threats
    
    Query recent phishing reports with optional filtering by region and risk score.
    """
    try:
        # Determine which index to query
        if region:
            index_name = get_index_name(region)
        else:
            index_name = "phish-*"  # Query all regional indices
        
        # Build query
        time_threshold = datetime.utcnow() - timedelta(hours=hours)
        
        query = {
            "bool": {
                "must": [
                    {"range": {"risk_score": {"gte": min_risk_score}}},
                    {"range": {"timestamp": {"gte": time_threshold.isoformat()}}}
                ]
            }
        }
        
        if region:
            query["bool"]["must"].append({"term": {"region": region.upper()}})
        
        # Execute search
        start_time = datetime.utcnow()
        response = es_client.search(
            index=index_name,
            query=query,
            size=limit,
            sort=[{"timestamp": {"order": "desc"}}]
        )
        query_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)
        
        # Format results
        threats = []
        for hit in response['hits']['hits']:
            threat = hit['_source']
            threat['id'] = hit['_id']
            threat['index'] = hit['_index']
            threats.append(threat)
        
        return ThreatResponse(
            total_threats=response['hits']['total']['value'],
            threats=threats,
            query_time_ms=query_time
        )
    
    except Exception as e:
        logger.error(f"Error querying threats: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to query threats: {str(e)}")


@app.get("/hotspots", response_model=List[HotspotResponse])
async def get_hotspots(
    hours: int = Query(24, ge=1, le=168, description="Look back hours")
):
    """
    Get aggregated threat statistics by region
    
    Returns threat counts and average risk scores for each geographic region.
    """
    try:
        time_threshold = datetime.utcnow() - timedelta(hours=hours)
        
        # Aggregation query
        query = {
            "bool": {
                "must": [
                    {"range": {"timestamp": {"gte": time_threshold.isoformat()}}}
                ]
            }
        }
        
        aggs = {
            "regions": {
                "terms": {"field": "region", "size": 10},
                "aggs": {
                    "avg_risk": {"avg": {"field": "risk_score"}},
                    "high_risk": {
                        "filter": {"range": {"risk_score": {"gte": 0.8}}}
                    }
                }
            }
        }
        
        # Execute search
        response = es_client.search(
            index="phish-*",
            query=query,
            aggs=aggs,
            size=0
        )
        
        # Format results
        hotspots = []
        for bucket in response['aggregations']['regions']['buckets']:
            hotspot = HotspotResponse(
                region=bucket['key'],
                threat_count=bucket['doc_count'],
                avg_risk_score=round(bucket['avg_risk']['value'], 3) if bucket['avg_risk']['value'] else 0.0,
                high_risk_count=bucket['high_risk']['doc_count']
            )
            hotspots.append(hotspot)
        
        return hotspots
    
    except Exception as e:
        logger.error(f"Error getting hotspots: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get hotspots: {str(e)}")


@app.get("/cluster/health")
async def cluster_health():
    """
    Get Elasticsearch cluster health information
    
    Returns detailed cluster health metrics for monitoring and debugging.
    """
    try:
        health = es_client.cluster.health()
        stats = es_client.cluster.stats()
        
        return {
            "cluster_name": health['cluster_name'],
            "status": health['status'],
            "number_of_nodes": health['number_of_nodes'],
            "number_of_data_nodes": health['number_of_data_nodes'],
            "active_shards": health['active_shards'],
            "relocating_shards": health['relocating_shards'],
            "initializing_shards": health['initializing_shards'],
            "unassigned_shards": health['unassigned_shards'],
            "number_of_pending_tasks": health['number_of_pending_tasks'],
            "indices_count": stats['indices']['count']
        }
    
    except Exception as e:
        logger.error(f"Error getting cluster health: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get cluster health: {str(e)}")


@app.get("/stats")
async def get_statistics():
    """
    Get overall system statistics
    
    Returns comprehensive statistics about the phishing intelligence network.
    """
    try:
        # Get index statistics
        indices_stats = es_client.indices.stats(index="phish-*")
        
        total_docs = indices_stats['_all']['primaries']['docs']['count']
        total_size_bytes = indices_stats['_all']['primaries']['store']['size_in_bytes']
        
        # Get recent activity (last hour)
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)
        recent_query = {
            "bool": {
                "must": [
                    {"range": {"timestamp": {"gte": one_hour_ago.isoformat()}}}
                ]
            }
        }
        
        recent_response = es_client.count(index="phish-*", query=recent_query)
        
        return {
            "total_reports": total_docs,
            "total_size_mb": round(total_size_bytes / (1024 * 1024), 2),
            "reports_last_hour": recent_response['count'],
            "indices": list(indices_stats['indices'].keys()),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get statistics: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

