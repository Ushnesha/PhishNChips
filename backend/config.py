"""
Configuration management for PhishNChips API
"""
import os
from typing import List


class Settings:
    """Application settings"""
    
    # API Settings
    API_TITLE: str = "PhishNChips API"
    API_VERSION: str = "1.0.0"
    API_DESCRIPTION: str = "Distributed Phishing Intelligence Platform"
    
    # Elasticsearch Settings
    ELASTICSEARCH_HOSTS: List[str] = os.getenv(
        "ELASTICSEARCH_HOSTS",
        "http://localhost:9200"
    ).split(",")
    
    ES_REQUEST_TIMEOUT: int = int(os.getenv("ES_REQUEST_TIMEOUT", "30"))
    ES_MAX_RETRIES: int = int(os.getenv("ES_MAX_RETRIES", "3"))
    
    # Index Settings
    INDEX_PREFIX: str = "phish"
    GLOBAL_INDEX: str = "phish-global"
    
    # Regional Settings
    REGIONS: List[str] = ["US", "EU", "ASIA"]
    DEFAULT_REGION: str = os.getenv("DEFAULT_REGION", "US")
    
    # Performance Settings
    MAX_QUERY_SIZE: int = int(os.getenv("MAX_QUERY_SIZE", "1000"))
    DEFAULT_QUERY_SIZE: int = int(os.getenv("DEFAULT_QUERY_SIZE", "100"))
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    @classmethod
    def get_index_for_region(cls, region: str) -> str:
        """Get index name for a specific region"""
        region_map = {
            "US": "phish-us",
            "EU": "phish-eu",
            "ASIA": "phish-asia"
        }
        return region_map.get(region.upper(), cls.GLOBAL_INDEX)


settings = Settings()

