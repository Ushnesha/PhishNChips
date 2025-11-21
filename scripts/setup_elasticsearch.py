#!/usr/bin/env python3
"""
Setup Elasticsearch indices and templates for PhishNChips
"""
import requests
import json
import time
import argparse


def wait_for_elasticsearch(es_url: str, timeout: int = 60):
    """Wait for Elasticsearch to be ready"""
    print(f"Waiting for Elasticsearch at {es_url}...")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            response = requests.get(f"{es_url}/_cluster/health", timeout=5)
            if response.status_code == 200:
                health = response.json()
                print(f"Elasticsearch is ready! Status: {health['status']}")
                return True
        except:
            pass
        time.sleep(2)
        print(".", end="", flush=True)
    
    print("\nTimeout waiting for Elasticsearch")
    return False


def create_index_template(es_url: str, template_file: str):
    """Create index template from JSON file"""
    print(f"\nCreating index template from {template_file}...")
    
    try:
        with open(template_file, 'r') as f:
            template = json.load(f)
        
        # Extract template name from patterns
        template_name = "phishnchips-template"
        
        response = requests.put(
            f"{es_url}/_index_template/{template_name}",
            json=template,
            headers={'Content-Type': 'application/json'}
        )
        
        if response.status_code in [200, 201]:
            print(f"✓ Index template '{template_name}' created successfully")
            return True
        else:
            print(f"✗ Failed to create template: {response.text}")
            return False
    except Exception as e:
        print(f"✗ Error creating template: {e}")
        return False


def create_indices(es_url: str):
    """Create initial indices for each region"""
    indices = ['phish-us', 'phish-eu', 'phish-asia', 'phish-global']
    
    print("\nCreating regional indices...")
    
    for index in indices:
        try:
            # Check if index exists
            response = requests.head(f"{es_url}/{index}")
            if response.status_code == 200:
                print(f"  Index '{index}' already exists")
                continue
            
            # Create index (will use template settings)
            response = requests.put(
                f"{es_url}/{index}",
                headers={'Content-Type': 'application/json'}
            )
            
            if response.status_code in [200, 201]:
                print(f"✓ Index '{index}' created successfully")
            else:
                print(f"✗ Failed to create index '{index}': {response.text}")
        except Exception as e:
            print(f"✗ Error creating index '{index}': {e}")


def verify_cluster_setup(es_url: str):
    """Verify cluster configuration"""
    print("\n" + "="*60)
    print("Verifying Cluster Setup")
    print("="*60)
    
    try:
        # Cluster health
        response = requests.get(f"{es_url}/_cluster/health")
        health = response.json()
        print(f"\nCluster Health:")
        print(f"  Status: {health['status']}")
        print(f"  Nodes: {health['number_of_nodes']}")
        print(f"  Data Nodes: {health['number_of_data_nodes']}")
        print(f"  Active Shards: {health['active_shards']}")
        print(f"  Relocating Shards: {health['relocating_shards']}")
        print(f"  Unassigned Shards: {health['unassigned_shards']}")
        
        # List nodes
        response = requests.get(f"{es_url}/_cat/nodes?v&h=name,ip,heap.percent,ram.percent,cpu,load_1m,node.role")
        print(f"\nCluster Nodes:")
        print(response.text)
        
        # List indices
        response = requests.get(f"{es_url}/_cat/indices/phish-*?v&h=index,health,status,docs.count,store.size,pri,rep")
        print(f"\nPhishNChips Indices:")
        print(response.text)
        
        return True
    except Exception as e:
        print(f"Error verifying cluster: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(description='Setup Elasticsearch for PhishNChips')
    parser.add_argument('--es-url', default='http://localhost:9200', help='Elasticsearch URL')
    parser.add_argument('--template', default='../config/elasticsearch_template.json', 
                       help='Path to index template JSON')
    parser.add_argument('--skip-wait', action='store_true', help='Skip waiting for ES to be ready')
    
    args = parser.parse_args()
    
    print("="*60)
    print("PhishNChips Elasticsearch Setup")
    print("="*60)
    
    # Wait for Elasticsearch
    if not args.skip_wait:
        if not wait_for_elasticsearch(args.es_url):
            print("Failed to connect to Elasticsearch. Please ensure it's running.")
            return
    
    # Create index template
    create_index_template(args.es_url, args.template)
    
    # Create indices
    create_indices(args.es_url)
    
    # Verify setup
    time.sleep(2)  # Give ES a moment to settle
    verify_cluster_setup(args.es_url)
    
    print("\n" + "="*60)
    print("Setup Complete!")
    print("="*60)
    print("\nNext steps:")
    print("  1. Start the API service: cd backend && uvicorn main:app --reload")
    print("  2. Generate test data: python scripts/generate_data.py --count 1000 --send")
    print("  3. Access Kibana: http://localhost:5601")
    print("="*60)


if __name__ == '__main__':
    main()

