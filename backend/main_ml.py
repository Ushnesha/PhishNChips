"""
PhishNChips FastAPI Backend with ML-based Risk Scoring
Main API service with Elasticsearch ML inference
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any
from datetime import datetime
from elasticsearch import Elasticsearch
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="PhishNChips ML API",
    description="ML-powered Phishing Intelligence Platform",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ES_HOSTS = os.getenv("ELASTICSEARCH_HOSTS", "http://localhost:9200").split(",")
es_client = Elasticsearch(
    ES_HOSTS,
    retry_on_timeout=True,
    max_retries=3,
    request_timeout=30
)

# NEW: Pydantic model WITHOUT risk_score (ML will calculate it)
class PhishingReportML(BaseModel):
    """Model for incoming phishing reports - ML calculates risk_score"""
    url: str = Field(..., description="The suspicious URL")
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


@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    logger.info("Starting PhishNChips ML API...")
    
    # Check Elasticsearch connection
    try:
        info = es_client.info()
        logger.info(f"Connected to Elasticsearch cluster: {info['cluster_name']}")
    except Exception as e:
        logger.error(f"Failed to connect to Elasticsearch: {e}")
        raise
    
    # Setup ML inference pipeline
    setup_ml_pipeline()
    logger.info("PhishNChips ML API is ready!")


def setup_ml_pipeline():
    """Setup the ML inference pipeline"""
    try:
        # Check if pipeline exists
        if es_client.ingest.get_pipeline(id="phishing-ml-pipeline", ignore=[404]):
            logger.info("ML pipeline already exists")
            return
        
        # Create the pipeline (simplified version for demo)
        pipeline_config = {
            "description": "PhishNChips ML risk scoring",
            "processors": [
                {
                    "script": {
                        "description": "Calculate risk score using heuristics (ML placeholder)",
                        "lang": "painless",
                        "source": """
                            String url = ctx.url;
                            double score = 0.0;
                            
                            // Check HTTPS
                            if (!url.startsWith('https://')) {
                                score += 0.2;
                            }
                            
                            // Check suspicious keywords
                            String lowerUrl = url.toLowerCase();
                            if (lowerUrl.contains('login') || lowerUrl.contains('verify') || 
                                lowerUrl.contains('account') || lowerUrl.contains('update')) {
                                score += 0.3;
                            }
                            
                            // Check IP address
                            if (url.matches('.*\\\\d{1,3}\\\\.\\\\d{1,3}\\\\.\\\\d{1,3}\\\\.\\\\d{1,3}.*')) {
                                score += 0.3;
                            }
                            
                            // Check suspicious TLDs
                            if (url.endsWith('.tk') || url.endsWith('.ml') || 
                                url.endsWith('.ga') || url.endsWith('.xyz')) {
                                score += 0.2;
                            }
                            
                            // Check @ symbol
                            if (url.contains('@')) {
                                score += 0.2;
                            }
                            
                            // Normalize and add some randomness for demo
                            ctx.risk_score = Math.min(score + (Math.random() * 0.1), 1.0);
                        """
                    }
                },
                {
                    "set": {
                        "field": "ml_processed",
                        "value": true
                    }
                }
            ]
        }
        
        es_client.ingest.put_pipeline(id="phishing-ml-pipeline", body=pipeline_config)
        logger.info("ML pipeline created successfully")
        
    except Exception as e:
        logger.error(f"Error setting up ML pipeline: {e}")


@app.post("/report", status_code=201)
async def report_phishing_ml(report: PhishingReportML):
    """
    Submit a phishing report (ML calculates risk_score)
    
    The URL is sent WITHOUT risk_score.
    Elasticsearch ML pipeline calculates it during indexing.
    """
    try:
        # Determine target index based on region
        index_name = get_index_name(report.region)
        
        # Prepare document (NO risk_score - ML will add it)
        doc = report.dict()
        
        # Index to Elasticsearch WITH pipeline
        # The pipeline will add risk_score automatically
        response = es_client.index(
            index=index_name,
            document=doc,
            pipeline="phishing-ml-pipeline",  # ML pipeline processes the document
            refresh='wait_for'
        )
        
        # Retrieve the document to get the ML-calculated risk_score
        indexed_doc = es_client.get(index=index_name, id=response['_id'])
        calculated_risk_score = indexed_doc['_source'].get('risk_score', 0.0)
        
        # Also index to global index
        es_client.index(
            index="phish-global",
            document=indexed_doc['_source'],
            pipeline="phishing-ml-pipeline"
        )
        
        logger.info(f"Indexed report {response['_id']} with ML risk_score: {calculated_risk_score}")
        
        return {
            "status": "success",
            "message": "Phishing report submitted and processed by ML",
            "report_id": response['_id'],
            "index": index_name,
            "region": report.region,
            "risk_score": calculated_risk_score,  # Return ML-calculated score
            "ml_processed": True
        }
    
    except Exception as e:
        logger.error(f"Error submitting report: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to submit report: {str(e)}")


@app.get("/")
async def root():
    """Health check endpoint"""
    try:
        cluster_health = es_client.cluster.health()
        return {
            "status": "online",
            "service": "PhishNChips ML API",
            "version": "2.0.0",
            "ml_enabled": True,
            "cluster_health": cluster_health['status'],
            "nodes": cluster_health['number_of_nodes']
        }
    except Exception as e:
        return {
            "status": "degraded",
            "service": "PhishNChips ML API",
            "error": str(e)
        }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

