#!/usr/bin/env python3
"""
Bulk Load 1M Records - Optimized for High-Volume Data Ingestion
Uses Elasticsearch Bulk API for efficient insertion
"""
import random
import json
from datetime import datetime, timedelta
from typing import List, Dict, Generator
import time
import argparse
from elasticsearch import Elasticsearch, helpers
from elasticsearch.exceptions import BulkIndexError


# Phishing URL patterns
SUSPICIOUS_DOMAINS = [
    'secure-login', 'account-verify', 'update-info', 'confirm-details',
    'banking-secure', 'paypal-security', 'apple-verify', 'amazon-update',
    'microsoft-account', 'google-security', 'facebook-login', 'netflix-payment'
]

SUSPICIOUS_TLDS = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz', '.top', '.work', '.date', '.loan']
LEGITIMATE_TLDS = ['.com', '.org', '.net', '.edu', '.gov']

SUSPICIOUS_KEYWORDS = [
    'login', 'signin', 'verify', 'account', 'suspended', 'confirm',
    'update', 'secure', 'banking', 'password-reset', 'urgent', 'alert'
]

IP_ADDRESSES = [
    '192.168.1.100', '10.0.0.50', '172.16.0.1', '203.0.113.0',
    '198.51.100.0', '93.184.216.34', '151.101.1.140'
]

REGIONS = ['US', 'EU', 'ASIA']

LEGITIMATE_DOMAINS = [
    'google.com', 'github.com', 'stackoverflow.com', 'amazon.com',
    'microsoft.com', 'apple.com', 'wikipedia.org', 'reddit.com',
    'twitter.com', 'linkedin.com', 'youtube.com', 'facebook.com'
]


def generate_phishing_url() -> tuple:
    """Generate a suspicious phishing URL with high risk score"""
    risk_score = random.uniform(0.7, 1.0)
    url_type = random.choice(['domain', 'ip', 'subdomain', 'keyword'])
    
    if url_type == 'ip':
        ip = random.choice(IP_ADDRESSES)
        path = f"/{random.choice(SUSPICIOUS_KEYWORDS)}"
        url = f"http://{ip}{path}"
        risk_score = max(risk_score, 0.85)
    elif url_type == 'subdomain':
        subdomains = '.'.join([random.choice(SUSPICIOUS_DOMAINS) for _ in range(random.randint(3, 5))])
        tld = random.choice(SUSPICIOUS_TLDS)
        url = f"http://{subdomains}{tld}"
        risk_score = max(risk_score, 0.75)
    elif url_type == 'keyword':
        domain = random.choice(SUSPICIOUS_DOMAINS)
        keyword = random.choice(SUSPICIOUS_KEYWORDS)
        tld = random.choice(SUSPICIOUS_TLDS + LEGITIMATE_TLDS)
        protocol = 'http' if random.random() > 0.3 else 'https'
        url = f"{protocol}://{domain}{tld}/{keyword}"
        risk_score = max(risk_score, 0.70)
    else:
        domain = random.choice(SUSPICIOUS_DOMAINS)
        tld = random.choice(SUSPICIOUS_TLDS)
        protocol = 'http' if random.random() > 0.4 else 'https'
        url = f"{protocol}://{domain}{tld}"
        risk_score = max(risk_score, 0.70)
    
    return url, round(risk_score, 3)


def generate_legitimate_url() -> tuple:
    """Generate a legitimate URL with low risk score"""
    domain = random.choice(LEGITIMATE_DOMAINS)
    protocol = 'https' if random.random() > 0.1 else 'http'
    paths = ['', '/about', '/products', '/services', '/contact', '/blog', '/docs']
    path = random.choice(paths)
    url = f"{protocol}://{domain}{path}"
    risk_score = round(random.uniform(0.0, 0.3), 3)
    return url, risk_score


def generate_moderate_url() -> tuple:
    """Generate a URL with moderate risk score"""
    domain = f"{random.choice(['my', 'user', 'account', 'app'])}-{random.choice(LEGITIMATE_DOMAINS)}"
    tld = random.choice(LEGITIMATE_TLDS)
    protocol = 'http' if random.random() > 0.5 else 'https'
    url = f"{protocol}://{domain}"
    risk_score = round(random.uniform(0.4, 0.6), 3)
    return url, risk_score


def generate_report(region: str = None) -> Dict:
    """Generate a single phishing report"""
    if region is None:
        region = random.choice(REGIONS)
    
    url_category = random.choices(
        ['phishing', 'legitimate', 'moderate'],
        weights=[0.3, 0.5, 0.2],
        k=1
    )[0]
    
    if url_category == 'phishing':
        url, risk_score = generate_phishing_url()
    elif url_category == 'legitimate':
        url, risk_score = generate_legitimate_url()
    else:
        url, risk_score = generate_moderate_url()
    
    days_ago = random.uniform(0, 30)
    timestamp = datetime.utcnow() - timedelta(days=days_ago)
    
    report = {
        'url': url,
        'risk_score': risk_score,
        'region': region,
        'timestamp': timestamp.isoformat() + 'Z',
        'user_agent': random.choice([
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/120.0.0.0',
            'Mozilla/5.0 (X11; Linux x86_64) Firefox/121.0',
            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Safari/605.1'
        ]),
        'reported_by': random.choice(['browser-extension', 'api-test', 'automated-scan']),
        'metadata': {
            'auto_detected': random.choice([True, False]),
            'category': url_category
        }
    }
    
    return report


def get_index_name(region: str) -> str:
    """Get index name for region"""
    return f"phish-{region.lower()}"


def generate_bulk_actions(total_count: int, batch_size: int = 1000) -> Generator:
    """
    Generate documents in bulk format for Elasticsearch
    Yields batches of actions for bulk API
    """
    count = 0
    batch = []
    
    # Distribute evenly across regions
    regions_cycle = [r for r in REGIONS for _ in range(total_count // len(REGIONS))]
    remaining = total_count % len(REGIONS)
    regions_cycle.extend([REGIONS[i % len(REGIONS)] for i in range(remaining)])
    
    for region in regions_cycle:
        doc = generate_report(region)
        index_name = get_index_name(region)
        
        # Create action for regional index
        action = {
            '_index': index_name,
            '_source': doc
        }
        batch.append(action)
        
        # Also index to global
        action_global = {
            '_index': 'phish-global',
            '_source': doc
        }
        batch.append(action_global)
        
        count += 1
        
        if len(batch) >= batch_size:
            yield batch
            batch = []
        
        if count >= total_count:
            break
    
    # Yield remaining
    if batch:
        yield batch


def bulk_index_data(es_client: Elasticsearch, total_count: int, batch_size: int = 1000, chunk_size: int = 500):
    """
    Bulk index data to Elasticsearch with progress tracking
    """
    print(f"\n{'='*70}")
    print(f"Starting bulk indexing of {total_count:,} records")
    print(f"Batch size: {batch_size}, Chunk size: {chunk_size}")
    print(f"{'='*70}\n")
    
    start_time = time.time()
    total_indexed = 0
    total_failed = 0
    batch_times = []
    
    for batch_num, batch in enumerate(generate_bulk_actions(total_count, batch_size), 1):
        batch_start = time.time()
        
        try:
            # Use helpers.bulk for efficient indexing
            success, failed = helpers.bulk(
                es_client,
                batch,
                chunk_size=chunk_size,
                request_timeout=60,
                max_retries=3,
                raise_on_error=False
            )
            
            total_indexed += success
            total_failed += len(failed) if isinstance(failed, list) else 0
            
            batch_time = time.time() - batch_start
            batch_times.append(batch_time)
            
            # Progress reporting
            elapsed = time.time() - start_time
            rate = total_indexed / elapsed if elapsed > 0 else 0
            eta = (total_count - total_indexed) / rate if rate > 0 else 0
            
            print(f"Batch {batch_num:4d} | "
                  f"Indexed: {total_indexed:8,} / {total_count:,} | "
                  f"Rate: {rate:6.0f} docs/sec | "
                  f"Batch time: {batch_time:5.2f}s | "
                  f"ETA: {eta/60:5.1f}m")
            
        except BulkIndexError as e:
            print(f"Bulk index error in batch {batch_num}: {e}")
            total_failed += len(e.errors)
        except Exception as e:
            print(f"Error in batch {batch_num}: {e}")
            total_failed += len(batch)
    
    total_time = time.time() - start_time
    
    print(f"\n{'='*70}")
    print(f"Bulk Indexing Completed!")
    print(f"{'='*70}")
    print(f"Total indexed:     {total_indexed:,} documents")
    print(f"Total failed:      {total_failed:,} documents")
    print(f"Total time:        {total_time/60:.2f} minutes ({total_time:.1f} seconds)")
    print(f"Average rate:      {total_indexed/total_time:.0f} docs/sec")
    print(f"Peak rate:         {total_indexed/min(batch_times) if batch_times else 0:.0f} docs/sec")
    print(f"{'='*70}\n")
    
    return {
        'total_indexed': total_indexed,
        'total_failed': total_failed,
        'total_time': total_time,
        'average_rate': total_indexed/total_time,
        'batch_times': batch_times
    }


def verify_data(es_client: Elasticsearch):
    """Verify the indexed data"""
    print("\n" + "="*70)
    print("Verifying Indexed Data")
    print("="*70 + "\n")
    
    # Refresh indices
    es_client.indices.refresh(index="phish-*")
    
    # Get counts
    for region in REGIONS:
        index_name = get_index_name(region)
        count = es_client.count(index=index_name)['count']
        print(f"{index_name:15s} : {count:10,} documents")
    
    global_count = es_client.count(index='phish-global')['count']
    print(f"{'phish-global':15s} : {global_count:10,} documents")
    
    # Sample queries
    print("\n" + "-"*70)
    print("Sample Query: High-Risk Phishing URLs (risk_score >= 0.8)")
    print("-"*70)
    
    high_risk = es_client.count(
        index='phish-*',
        body={
            'query': {
                'range': {
                    'risk_score': {'gte': 0.8}
                }
            }
        }
    )['count']
    print(f"High-risk URLs: {high_risk:,} documents")
    
    # Region distribution
    print("\n" + "-"*70)
    print("Region Distribution (Aggregation)")
    print("-"*70)
    
    agg_result = es_client.search(
        index='phish-global',
        size=0,
        body={
            'aggs': {
                'regions': {
                    'terms': {
                        'field': 'region',
                        'size': 10
                    }
                }
            }
        }
    )
    
    for bucket in agg_result['aggregations']['regions']['buckets']:
        print(f"{bucket['key']:10s} : {bucket['doc_count']:10,} documents")
    
    print("\n" + "="*70 + "\n")


def main():
    parser = argparse.ArgumentParser(description='Bulk load 1M phishing records')
    parser.add_argument('--count', type=int, default=1000000, help='Number of records to generate')
    parser.add_argument('--batch-size', type=int, default=2000, help='Batch size for bulk operations')
    parser.add_argument('--chunk-size', type=int, default=500, help='Chunk size for helpers.bulk')
    parser.add_argument('--es-host', type=str, default='localhost:9200', help='Elasticsearch host')
    parser.add_argument('--verify', action='store_true', help='Verify data after indexing')
    parser.add_argument('--stats-file', type=str, help='Save statistics to JSON file')
    
    args = parser.parse_args()
    
    # Connect to Elasticsearch
    print(f"Connecting to Elasticsearch at {args.es_host}...")
    es_client = Elasticsearch([f"http://{args.es_host}"], timeout=60, max_retries=3, retry_on_timeout=True)
    
    # Check cluster health
    health = es_client.cluster.health()
    print(f"Cluster health: {health['status']}")
    print(f"Number of nodes: {health['number_of_nodes']}")
    print(f"Active shards: {health['active_shards']}\n")
    
    # Bulk index data
    stats = bulk_index_data(es_client, args.count, args.batch_size, args.chunk_size)
    
    # Verify if requested
    if args.verify:
        time.sleep(2)  # Wait for refresh
        verify_data(es_client)
    
    # Save stats if requested
    if args.stats_file:
        stats_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'total_count': args.count,
            'batch_size': args.batch_size,
            'chunk_size': args.chunk_size,
            'stats': {
                'total_indexed': stats['total_indexed'],
                'total_failed': stats['total_failed'],
                'total_time_seconds': stats['total_time'],
                'average_rate_per_sec': stats['average_rate']
            }
        }
        with open(args.stats_file, 'w') as f:
            json.dump(stats_data, f, indent=2)
        print(f"Statistics saved to {args.stats_file}")


if __name__ == '__main__':
    main()

