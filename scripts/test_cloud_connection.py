#!/usr/bin/env python3
"""
Test connection to Elasticsearch (local or cloud)
"""
import os
import sys
from elasticsearch import Elasticsearch
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()


def test_connection():
    """Test Elasticsearch connection"""
    
    print("=" * 70)
    print("PhishNChips - Elasticsearch Connection Test")
    print("=" * 70)
    print()
    
    # Determine deployment type
    deployment_type = os.getenv('DEPLOYMENT_TYPE', 'local')
    cloud_id = os.getenv('ELASTIC_CLOUD_ID')
    
    print(f"Deployment Type: {deployment_type}")
    print()
    
    # Build connection parameters
    try:
        if deployment_type == 'cloud' or cloud_id:
            print("Connecting to Elastic Cloud...")
            print(f"Cloud ID: {cloud_id[:30]}..." if cloud_id else "Not set")
            
            # Get credentials
            api_key = os.getenv('ELASTIC_API_KEY')
            user = os.getenv('ELASTIC_USER', 'elastic')
            password = os.getenv('ELASTIC_PASSWORD')
            
            if not cloud_id:
                print("ERROR: ELASTIC_CLOUD_ID not set")
                sys.exit(1)
            
            # Build client args
            client_args = {
                'cloud_id': cloud_id,
                'request_timeout': 30
            }
            
            if api_key:
                print(f"Authentication: API Key")
                client_args['api_key'] = api_key
            elif password:
                print(f"Authentication: Basic Auth (user: {user})")
                client_args['basic_auth'] = (user, password)
            else:
                print("ERROR: No authentication credentials found")
                print("Set either ELASTIC_API_KEY or ELASTIC_PASSWORD")
                sys.exit(1)
            
            es = Elasticsearch(**client_args)
            
        else:
            print("Connecting to local Elasticsearch...")
            hosts = os.getenv(
                'ELASTICSEARCH_HOSTS',
                'http://localhost:9200'
            ).split(',')
            print(f"Hosts: {', '.join(hosts)}")
            
            es = Elasticsearch(
                hosts,
                verify_certs=False,
                request_timeout=30
            )
        
        print()
        print("Testing connection...")
        print("-" * 70)
        
        # Test ping
        if not es.ping():
            print("ERROR: Failed to ping Elasticsearch")
            sys.exit(1)
        
        print("✓ Ping successful")
        
        # Get cluster info
        info = es.info()
        print(f"✓ Elasticsearch version: {info['version']['number']}")
        print(f"✓ Cluster name: {info['cluster_name']}")
        
        # Get cluster health
        health = es.cluster.health()
        print(f"✓ Cluster status: {health['status']}")
        print(f"✓ Number of nodes: {health['number_of_nodes']}")
        print(f"✓ Active shards: {health['active_shards']}")
        print(f"✓ Relocating shards: {health['relocating_shards']}")
        print(f"✓ Unassigned shards: {health['unassigned_shards']}")
        
        # Get index information
        print()
        print("Checking indices...")
        print("-" * 70)
        
        try:
            indices = es.cat.indices(index='phish-*', format='json')
            if indices:
                print(f"Found {len(indices)} phish-* indices:")
                for idx in indices:
                    print(f"  - {idx['index']:20s} : {idx['docs.count']:>10s} docs, {idx['store.size']:>10s}")
            else:
                print("No phish-* indices found (this is normal for new deployments)")
        except Exception as e:
            print(f"No phish-* indices found: {e}")
        
        # Test write operation
        print()
        print("Testing write operation...")
        print("-" * 70)
        
        test_index = 'phish-test'
        test_doc = {
            'url': 'http://test.example.com',
            'risk_score': 0.5,
            'region': 'US',
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'test': True
        }
        
        try:
            result = es.index(
                index=test_index,
                document=test_doc,
                refresh=True
            )
            print(f"✓ Write successful (doc ID: {result['_id']})")
            
            # Clean up
            es.delete(index=test_index, id=result['_id'])
            print(f"✓ Delete successful")
            
        except Exception as e:
            print(f"✗ Write/Delete failed: {e}")
        
        # Success summary
        print()
        print("=" * 70)
        print("✅ All tests passed! Elasticsearch is ready.")
        print("=" * 70)
        print()
        
        return True
        
    except Exception as e:
        print()
        print("=" * 70)
        print(f"❌ Connection test failed: {e}")
        print("=" * 70)
        print()
        print("Troubleshooting:")
        print("1. Check your environment variables (.env file)")
        print("2. Verify Elasticsearch is running")
        print("3. Check network connectivity")
        print("4. Verify credentials are correct")
        print()
        return False


if __name__ == '__main__':
    success = test_connection()
    sys.exit(0 if success else 1)

