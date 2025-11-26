#!/usr/bin/env python3
"""
Ingest pre-generated JSON data directly into Elasticsearch (cloud or local)
"""
import json
import sys
import os
from pathlib import Path
from typing import List, Dict
import time

# Add parent directory to path to import config
sys.path.insert(0, str(Path(__file__).parent.parent / 'backend'))

try:
    from elasticsearch import Elasticsearch
    from elasticsearch.helpers import bulk
    from config_cloud import es_config
    ES_AVAILABLE = True
except ImportError as e:
    print(f"❌ Error importing Elasticsearch: {e}")
    print("Install: pip install elasticsearch")
    ES_AVAILABLE = False
    sys.exit(1)


def load_json_data(file_path: str) -> List[Dict]:
    """Load JSON data from file"""
    print(f"📂 Loading data from {file_path}...")
    
    if not Path(file_path).exists():
        print(f"❌ Error: File {file_path} not found")
        sys.exit(1)
    
    with open(file_path, 'r') as f:
        data = json.load(f)
    
    if not isinstance(data, list):
        print(f"❌ Error: JSON file must contain an array of documents")
        sys.exit(1)
    
    print(f"✅ Loaded {len(data):,} documents")
    return data


def ingest_to_elasticsearch(reports: List[Dict], batch_size: int = 10000):
    """Ingest reports directly to Elasticsearch"""
    if not ES_AVAILABLE:
        print("❌ Elasticsearch not available")
        return 0, len(reports)
    
    print(f"🔌 Connecting to Elasticsearch...")
    print(f"   Type: {'Cloud' if es_config.is_cloud() else 'Local'}")
    
    try:
        es_client = Elasticsearch(**es_config.get_client_args())
        
        # Test connection
        if not es_client.ping():
            print("❌ Error: Cannot connect to Elasticsearch")
            return 0, len(reports)
        
        print("✅ Connected to Elasticsearch")
        
        success_count = 0
        fail_count = 0
        total_batches = (len(reports) + batch_size - 1) // batch_size
        start_time = time.time()
        
        print(f"📤 Ingesting {len(reports):,} documents in batches of {batch_size:,}...")
        print("=" * 70)
        
        for i in range(0, len(reports), batch_size):
            batch = reports[i:i + batch_size]
            batch_num = i // batch_size + 1
            actions = []
            
            for report in batch:
                region = report.get('region', 'US').upper()
                index_name = f"phish-{region.lower()}"
                
                # Also index to global index
                action = {
                    "_index": index_name,
                    "_source": report
                }
                actions.append(action)
                
                # Add to global index
                global_action = {
                    "_index": "phish-global",
                    "_source": report
                }
                actions.append(global_action)
            
            # Bulk index
            try:
                success, failed = bulk(es_client, actions, refresh='wait_for' if batch_num == total_batches else False)
                success_count += success
                fail_count += len(failed) if failed else 0
                
                # Progress update
                if batch_num % 10 == 0 or batch_num == total_batches:
                    elapsed = time.time() - start_time
                    rate = (i + len(batch)) / elapsed if elapsed > 0 else 0
                    print(f"  Batch {batch_num:,}/{total_batches:,} "
                          f"({i + len(batch):,}/{len(reports):,} docs) "
                          f"[{rate:.0f} docs/s]")
                
            except Exception as e:
                fail_count += len(batch) * 2  # *2 because we index to both regional and global
                print(f"  ❌ Batch {batch_num} error: {str(e)[:100]}")
        
        elapsed = time.time() - start_time
        
        print("=" * 70)
        print(f"✅ Ingestion complete!")
        print(f"   Total documents processed: {len(reports):,}")
        print(f"   Successfully indexed: {success_count:,}")
        print(f"   Failed: {fail_count:,}")
        print(f"   Time: {elapsed:.2f} seconds")
        print(f"   Rate: {len(reports)/elapsed:.0f} documents/second")
        print("=" * 70)
        
        return success_count, fail_count
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 0, len(reports)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Ingest JSON data directly into Elasticsearch'
    )
    parser.add_argument('--file', type=str, required=True,
                       help='JSON file containing reports (must be an array)')
    parser.add_argument('--batch-size', type=int, default=10000,
                       help='Batch size for ingestion (default: 10000)')
    
    args = parser.parse_args()
    
    # Load data
    reports = load_json_data(args.file)
    
    # Ingest to Elasticsearch
    success, failed = ingest_to_elasticsearch(reports, args.batch_size)
    
    if failed > 0:
        print(f"⚠️  Warning: {failed:,} documents failed to index")
        sys.exit(1)
    else:
        print("✅ All documents indexed successfully!")
        sys.exit(0)


if __name__ == '__main__':
    main()