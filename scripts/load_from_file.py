#!/usr/bin/env python3
"""
Load pre-generated data from JSON file and send to Elasticsearch via API
Useful for loading 1M records that were generated and saved to file
"""
import json
import requests
from pathlib import Path
import time
import argparse
import sys


def load_and_send(data_file: str, api_url: str, batch_size: int = 500, delay: float = 0.1):
    """Load data from file and send to API in batches"""
    
    print(f"Loading data from {data_file}...")
    
    if not Path(data_file).exists():
        print(f"❌ Error: File {data_file} not found")
        return
    
    with open(data_file, 'r') as f:
        reports = json.load(f)
    
    total = len(reports)
    print(f"✅ Loaded {total:,} reports")
    print(f"📤 Sending to API: {api_url}")
    print(f"📦 Batch size: {batch_size}")
    print(f"⏱️  Delay between batches: {delay}s")
    print("=" * 70)
    
    success = 0
    failed = 0
    existing = 0
    new = 0
    start_time = time.time()
    
    for i in range(0, total, batch_size):
        batch = reports[i:i + batch_size]
        
        try:
            response = requests.post(
                f"{api_url}/report/bulk",
                json={"reports": batch},
                timeout=60
            )
            
            if response.status_code in [200, 201]:
                result = response.json()
                batch_new = result.get('new_urls', 0)
                batch_existing = result.get('existing_urls', 0)
                batch_failed = result.get('failed', 0)
                
                new += batch_new
                existing += batch_existing
                success += batch_new + batch_existing
                failed += batch_failed
                
                # Progress update
                if (i + batch_size) % 10000 == 0 or (i + batch_size) >= total:
                    elapsed = time.time() - start_time
                    rate = (i + batch_size) / elapsed if elapsed > 0 else 0
                    print(f"  Progress: {i + batch_size:,}/{total:,} "
                          f"({success:,} success, {failed:,} failed, "
                          f"{existing:,} existing) "
                          f"[{rate:.0f} rec/s]")
            else:
                failed += len(batch)
                print(f"  ❌ Batch {i//batch_size + 1} failed: HTTP {response.status_code}")
                
        except Exception as e:
            failed += len(batch)
            print(f"  ❌ Batch {i//batch_size + 1} error: {str(e)[:50]}")
        
        # Delay between batches
        if delay > 0 and (i + batch_size) < total:
            time.sleep(delay)
    
    elapsed = time.time() - start_time
    
    print("=" * 70)
    print(f"✅ Completed!")
    print(f"   Total: {total:,}")
    print(f"   New URLs indexed: {new:,}")
    print(f"   Existing URLs (skipped): {existing:,}")
    print(f"   Failed: {failed:,}")
    print(f"   Time: {elapsed:.2f} seconds")
    print(f"   Rate: {total/elapsed:.0f} records/second")
    print("=" * 70)


def main():
    parser = argparse.ArgumentParser(
        description='Load pre-generated data from JSON file and send to Elasticsearch via API'
    )
    parser.add_argument('--file', type=str, required=True,
                       help='JSON file containing reports')
    parser.add_argument('--api-url', type=str, default='http://localhost:8000',
                       help='API URL (default: http://localhost:8000)')
    parser.add_argument('--batch-size', type=int, default=500,
                       help='Batch size for sending (default: 500)')
    parser.add_argument('--delay', type=float, default=0.1,
                       help='Delay between batches in seconds (default: 0.1)')
    
    args = parser.parse_args()
    
    load_and_send(args.file, args.api_url, args.batch_size, args.delay)


if __name__ == '__main__':
    main()

