"""
Cloud-aware configuration for PhishNChips API
Supports both local Docker and cloud Elasticsearch deployments
"""
import os
from typing import List, Optional
from dotenv import load_dotenv

load_dotenv()

class ElasticsearchConfig:
    """Elasticsearch connection configuration"""
    
    def __init__(self):
        # Deployment type: 'local' or 'cloud'
        self.deployment_type = os.getenv('DEPLOYMENT_TYPE', 'local')
        
        # Cloud-specific settings
        self.cloud_id = os.getenv('ELASTIC_CLOUD_ID')
        self.elastic_user = os.getenv('ELASTIC_USER', 'elastic')
        self.elastic_password = os.getenv('ELASTIC_PASSWORD')
        self.elastic_api_key = os.getenv('ELASTIC_API_KEY')
        
        # Local/custom endpoint settings
        self.hosts = self._parse_hosts()
        
        # Connection settings
        self.request_timeout = int(os.getenv('ES_REQUEST_TIMEOUT', '30'))
        self.max_retries = int(os.getenv('ES_MAX_RETRIES', '3'))
        self.retry_on_timeout = os.getenv('ES_RETRY_ON_TIMEOUT', 'true').lower() == 'true'
    
    def _parse_hosts(self) -> List[str]:
        """Parse Elasticsearch hosts from environment"""
        hosts_str = os.getenv(
            'ELASTICSEARCH_HOSTS',
            'http://elasticsearch-us:9200,http://elasticsearch-eu:9200,http://elasticsearch-asia:9200'
        )
        return [h.strip() for h in hosts_str.split(',')]
    
    def is_cloud(self) -> bool:
        """Check if using cloud deployment"""
        return self.deployment_type == 'cloud' or self.cloud_id is not None
    
    def get_client_args(self) -> dict:
        """Get arguments for Elasticsearch client initialization"""
        if self.is_cloud() and self.cloud_id:
            # Cloud deployment with Cloud ID
            args = {
                'cloud_id': self.cloud_id,
                'request_timeout': self.request_timeout,
                'max_retries': self.max_retries,
                'retry_on_timeout': self.retry_on_timeout
            }
            
            # Authentication
            if self.elastic_api_key:
                args['api_key'] = self.elastic_api_key
            else:
                args['basic_auth'] = (self.elastic_user, self.elastic_password)
            
            return args
        
        else:
            # Local or custom endpoint deployment
            args = {
                'hosts': self.hosts,
                'request_timeout': self.request_timeout,
                'max_retries': self.max_retries,
                'retry_on_timeout': self.retry_on_timeout
            }
            
            # Check if HTTPS (cloud endpoint without cloud_id)
            if any(h.startswith('https://') for h in self.hosts):
                args['verify_certs'] = True
                
                if self.elastic_api_key:
                    args['api_key'] = self.elastic_api_key
                elif self.elastic_password:
                    args['basic_auth'] = (self.elastic_user, self.elastic_password)
            else:
                # Local HTTP - no auth needed
                args['verify_certs'] = False
            
            return args
    
    def __repr__(self):
        if self.is_cloud():
            return f"ElasticsearchConfig(type=cloud, cloud_id={self.cloud_id[:20]}...)"
        else:
            return f"ElasticsearchConfig(type=local, hosts={self.hosts})"


class APIConfig:
    """API server configuration"""
    
    def __init__(self):
        self.port = int(os.getenv('API_PORT', '8000'))
        self.host = os.getenv('API_HOST', '0.0.0.0')
        self.reload = os.getenv('API_RELOAD', 'false').lower() == 'true'
        self.cors_origins = self._parse_cors_origins()
    
    def _parse_cors_origins(self) -> List[str]:
        """Parse CORS origins from environment"""
        origins_str = os.getenv('CORS_ORIGINS', '*')
        if origins_str == '*':
            return ['*']
        return [o.strip() for o in origins_str.split(',')]


# Global configuration instances
es_config = ElasticsearchConfig()
api_config = APIConfig()

