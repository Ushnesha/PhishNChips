#!/usr/bin/env python3
"""
Setup Elasticsearch indices and templates for PhishNChips
Supports both local and cloud Elasticsearch deployments
"""
import os
import json
import time
import argparse
from pathlib import Path
from elasticsearch import Elasticsearch
from dotenv import load_dotenv

# Load .env file
load_dotenv()


def get_es_client():
    """Get Elasticsearch client based on environment configuration"""
    deployment_type = os.getenv('DEPLOYMENT_TYPE', 'local')
    cloud_id = os.getenv('ELASTIC_CLOUD_ID')
    
    print(f"Deployment type: {deployment_type}")
    
    if deployment_type == 'cloud' or cloud_id:
        # Cloud deployment
        print(f"Connecting to Elastic Cloud...")
        api_key = os.getenv('ELASTIC_API_KEY')
        user = os.getenv('ELASTIC_USER', 'elastic')
        password = os.getenv('ELASTIC_PASSWORD')
        
        if not cloud_id:
            raise ValueError("ELASTIC_CLOUD_ID not set for cloud deployment")
        
        print(f"Cloud ID: {cloud_id[:30]}...")
        
        client_args = {
            'cloud_id': cloud_id,
            'request_timeout': 30
        }
        
        if api_key:
            print("Using API key authentication")
            client_args['api_key'] = api_key
        elif password:
            print(f"Using basic authentication (user: {user})")
            client_args['basic_auth'] = (user, password)
        else:
            raise ValueError("No authentication credentials found. Set ELASTIC_API_KEY or ELASTIC_PASSWORD")
        
        return Elasticsearch(**client_args)
    else:
        # Local deployment
        print("Connecting to local Elasticsearch...")
        hosts = os.getenv('ELASTICSEARCH_HOSTS', 'http://localhost:9200').split(',')
        print(f"Hosts: {', '.join(hosts)}")
        return Elasticsearch(hosts, verify_certs=False, request_timeout=30)


def wait_for_elasticsearch(es_client: Elasticsearch, timeout: int = 60):
    """Wait for Elasticsearch to be ready"""
    print(f"\nWaiting for Elasticsearch to be ready (timeout: {timeout}s)...")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            if es_client.ping():
                health = es_client.cluster.health()
                info = es_client.info()
                print(f"✓ Elasticsearch is ready!")
                print(f"  Version: {info['version']['number']}")
                print(f"  Cluster: {health['cluster_name']}")
                print(f"  Status: {health['status']}")
                print(f"  Nodes: {health['number_of_nodes']}")
                return True
        except Exception as e:
            pass
        time.sleep(2)
        print(".", end="", flush=True)
    
    print("\n✗ Timeout waiting for Elasticsearch")
    return False


def create_index_template(es_client: Elasticsearch, template_file: str):
    """Create index template from JSON file"""
    print(f"\nCreating index template from {template_file}...")
    
    try:
        # Resolve template file path
        if not Path(template_file).exists():
            # Try relative to script location
            script_dir = Path(__file__).parent
            template_file = script_dir.parent / 'config' / 'elasticsearch_template.json'
        
        with open(template_file, 'r') as f:
            template = json.load(f)
        
        # Extract template name
        template_name = "phishnchips-template"
        
        # Create or update template
        es_client.indices.put_index_template(
            name=template_name,
            body=template
        )
        
        print(f"✓ Index template '{template_name}' created successfully")
        return True
    except FileNotFoundError as e:
        print(f"✗ Template file not found: {template_file}")
        print(f"  Skipping template creation...")
        return False
    except Exception as e:
        print(f"✗ Error creating template: {e}")
        return False


def setup_indices(es_client: Elasticsearch):
    """Setup all PhishNChips indices"""
    print("\n" + "="*70)
    print("Creating PhishNChips Indices")
    print("="*70 + "\n")
    
    # Indices to create
    indices = [
        'phish-us',
        'phish-eu',
        'phish-asia',
        'phish-global'
    ]
    
    for index in indices:
        try:
            # Check if index exists
            if es_client.indices.exists(index=index):
                print(f"  ℹ Index '{index}' already exists")
                continue
            
            # Create index (will use template settings if template exists)
            es_client.indices.create(
                index=index,
                body={
                    "settings": {
                        "number_of_shards": 2,
                        "number_of_replicas": 1
                    }
                }
            )
            print(f"✓ Index '{index}' created successfully")
        except Exception as e:
            print(f"✗ Error creating index '{index}': {e}")


def verify_cluster_setup(es_client: Elasticsearch):
    """Verify cluster configuration"""
    print("\n" + "="*70)
    print("Verifying Cluster Setup")
    print("="*70)
    
    try:
        # Cluster health
        health = es_client.cluster.health()
        print(f"\nCluster Health:")
        print(f"  Status: {health['status']}")
        print(f"  Nodes: {health['number_of_nodes']}")
        print(f"  Data Nodes: {health['number_of_data_nodes']}")
        print(f"  Active Shards: {health['active_shards']}")
        print(f"  Relocating Shards: {health['relocating_shards']}")
        print(f"  Unassigned Shards: {health['unassigned_shards']}")
        
        # List nodes
        try:
            nodes = es_client.cat.nodes(format='json')
            print(f"\nCluster Nodes:")
            for node in nodes:
                name = node.get('name', 'N/A')
                role = node.get('node.role', node.get('r', 'N/A'))
                heap = node.get('heap.percent', node.get('hp', 'N/A'))
                print(f"  - {name:25s} | Role: {role:10s} | Heap: {heap}%")
        except Exception as e:
            print(f"  (Node details not available: {e})")
        
        # List indices
        try:
            indices = es_client.cat.indices(index='phish-*', format='json')
            print(f"\nPhishNChips Indices:")
            for idx in indices:
                name = idx['index']
                health_status = idx['health']
                docs = idx.get('docs.count', '0')
                size = idx.get('store.size', 'N/A')
                print(f"  - {name:20s} | Health: {health_status:6s} | Docs: {docs:>8s} | Size: {size}")
        except Exception as e:
            print(f"  (Index details not available: {e})")
        
        return True
    except Exception as e:
        print(f"Error verifying cluster: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Setup Elasticsearch for PhishNChips')
    parser.add_argument('--template', default='../config/elasticsearch_template.json', 
                       help='Path to index template JSON')
    parser.add_argument('--skip-wait', action='store_true', help='Skip waiting for ES to be ready')
    
    args = parser.parse_args()
    
    print("="*70)
    print("PhishNChips Elasticsearch Setup")
    print("="*70)
    print()
    
    try:
        # Get Elasticsearch client (auto-detects local vs cloud)
        es_client = get_es_client()
        
        # Wait for Elasticsearch to be ready
        if not args.skip_wait:
            if not wait_for_elasticsearch(es_client):
                print("\n✗ Failed to connect to Elasticsearch.")
                print("   Please check your configuration:")
                print("   - For local: Ensure Docker containers are running")
                print("   - For cloud: Check your .env file has correct credentials")
                return 1
        
        # Create index template
        create_index_template(es_client, args.template)
        
        # Setup indices
        setup_indices(es_client)
        
        # Verify setup
        verify_cluster_setup(es_client)
        
        print("\n" + "="*70)
        print("✓ Elasticsearch setup completed successfully!")
        print("="*70 + "\n")
        
        return 0
    except Exception as e:
        print(f"\n✗ Setup failed: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit(main())

