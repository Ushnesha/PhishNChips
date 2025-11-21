"""
Cloud-ready FastAPI backend for PhishNChips
Supports both local Docker and cloud Elasticsearch deployments
"""
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from elasticsearch import Elasticsearch, exceptions as es_exceptions
import logging

# Import cloud-aware configuration
from config_cloud import es_config, api_config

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
        logger.info(f"✓ Connected to Elasticsearch {info['version']['number']}")
        logger.info(f"✓ Cluster: {info['cluster_name']}")
    else:
        logger.error("✗ Failed to ping Elasticsearch")
        
except Exception as e:
    logger.error(f"Failed to initialize Elasticsearch client: {e}")
    raise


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


class QueryParams(BaseModel):
    """Model for query parameters"""
    region: Optional[str] = None
    min_risk_score: Optional[float] = 0.0
    max_risk_score: Optional[float] = 1.0
    start_date: Optional[str] = None
    end_date: Optional[str] = None


# Helper functions
def get_index_name(region: str) -> str:
    """Get index name for a given region"""
    region_lower = region.lower()
    if region_lower in ['us', 'eu', 'asia']:
        return f"phish-{region_lower}"
    raise ValueError(f"Invalid region: {region}")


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


@app.post("/report", status_code=201)
async def report_phishing(report: PhishingReport):
    """Submit a phishing report"""
    try:
        # Set timestamp if not provided
        if not report.timestamp:
            report.timestamp = datetime.utcnow().isoformat() + 'Z'
        
        # Get regional index
        index_name = get_index_name(report.region)
        
        # Prepare document
        doc = report.dict()
        
        # Index to regional index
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
        
        logger.info(f"Indexed report {response['_id']} to {index_name}")
        
        return {
            "status": "success",
            "message": "Phishing report submitted successfully",
            "report_id": response['_id'],
            "index": index_name,
            "region": report.region
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except es_exceptions.RequestError as e:
        logger.error(f"Elasticsearch request error: {e}")
        raise HTTPException(status_code=400, detail=f"Invalid request: {str(e)}")
    except Exception as e:
        logger.error(f"Error indexing report: {e}")
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@app.get("/search")
async def search_reports(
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
        # Get counts per region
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
        
        # Get risk score distribution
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
        "main_cloud_ready:app",
        host=api_config.host,
        port=api_config.port,
        reload=api_config.reload
    )

