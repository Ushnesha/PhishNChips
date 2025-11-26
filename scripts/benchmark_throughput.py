#!/usr/bin/env python3
"""
Benchmark script to test indexing throughput
Target: >1000 reports/sec (single client), >5000 reports/sec (multi-client)
"""
import requests
import time
import json
import argparse
from typing import List, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed
import random


def generate_test_report(index: int) -> Dict:
    """Generate a test phishing report"""
    regions = ['US', 'EU', 'ASIA']
    suspicious_tlds = ['.tk', '.ml', '.ga', '.cf', '.gq', '.xyz']
    legitimate_tlds = ['.com', '.org', '.net']
    
    # Mix of suspicious and legitimate URLs
    is_suspicious = random.random() > 0.3
    tld = random.choice(suspicious_tlds if is_suspicious else legitimate_tlds)
    
    url = f"http://test-site-{index}{tld}/path-{random.randint(1000, 9999)}"
    
    return {
        "url": url,
        "region": random.choice(regions),
        "risk_score": round(random.uniform(0.1, 0.9), 3),
        "timestamp": None,  # Will be auto-generated
        "use_ml_model": False
    }


def send_bulk_request(api_url: str, reports: List[Dict], batch_num: int) -> Dict:
    """Send a bulk request to the API"""
    try:
        start_time = time.time()
        response = requests.post(
            f"{api_url}/report/bulk",
            json={"reports": reports, "skip_duplicate_check": True},
            timeout=300
        )
        elapsed = time.time() - start_time
        
        if response.status_code in [200, 201]:
            result = response.json()
            return {
                "batch": batch_num,
                "success": True,
                "total": len(reports),
                "successful": result.get('successful', 0),
                "failed": result.get('failed', 0),
                "elapsed": elapsed,
                "throughput": len(reports) / elapsed if elapsed > 0 else 0,
                "api_throughput": result.get('throughput_reports_per_sec', 0)
            }
        else:
            return {
                "batch": batch_num,
                "success": False,
                "total": len(reports),
                "error": f"HTTP {response.status_code}",
                "elapsed": elapsed
            }
    except Exception as e:
        return {
            "batch": batch_num,
            "success": False,
            "total": len(reports),
            "error": str(e),
            "elapsed": 0
        }


def single_client_test(api_url: str, total_reports: int, batch_size: int = 1000):
    """Test single client throughput"""
    print(f"\n{'='*70}")
    print(f"SINGLE CLIENT THROUGHPUT TEST")
    print(f"{'='*70}")
    print(f"Total reports: {total_reports:,}")
    print(f"Batch size: {batch_size:,}")
    print(f"Target: >1000 reports/sec")
    print(f"{'='*70}\n")
    
    # Generate all reports
    print("Generating test reports...")
    all_reports = [generate_test_report(i) for i in range(total_reports)]
    
    # Send in batches
    batches = []
    for i in range(0, total_reports, batch_size):
        batches.append(all_reports[i:i + batch_size])
    
    print(f"Sending {len(batches)} batches...\n")
    
    start_time = time.time()
    results = []
    
    for i, batch in enumerate(batches, 1):
        result = send_bulk_request(api_url, batch, i)
        results.append(result)
        
        if result['success']:
            print(f"Batch {i:3d}/{len(batches)}: "
                  f"{result['successful']:,} successful, "
                  f"{result['failed']:,} failed, "
                  f"Throughput: {result['throughput']:.0f} reports/sec "
                  f"(API: {result.get('api_throughput', 0):.0f} reports/sec)")
        else:
            print(f"Batch {i:3d}/{len(batches)}: FAILED - {result.get('error', 'Unknown error')}")
    
    total_time = time.time() - start_time
    
    # Calculate statistics
    total_successful = sum(r.get('successful', 0) for r in results if r['success'])
    total_failed = sum(r.get('failed', 0) for r in results if r['success'])
    overall_throughput = total_reports / total_time if total_time > 0 else 0
    
    print(f"\n{'='*70}")
    print(f"RESULTS - Single Client")
    print(f"{'='*70}")
    print(f"Total reports: {total_reports:,}")
    print(f"Successful: {total_successful:,}")
    print(f"Failed: {total_failed:,}")
    print(f"Total time: {total_time:.2f} seconds")
    print(f"Overall throughput: {overall_throughput:.0f} reports/sec")
    print(f"Target met: {'YES' if overall_throughput > 1000 else 'NO'} (>1000 reports/sec)")
    print(f"{'='*70}\n")
    
    return {
        "total_reports": total_reports,
        "successful": total_successful,
        "failed": total_failed,
        "total_time": total_time,
        "throughput": overall_throughput,
        "target_met": overall_throughput > 1000
    }


def multi_client_test(api_url: str, total_reports: int, num_clients: int = 5, batch_size: int = 1000):
    """Test multi-client throughput"""
    print(f"\n{'='*70}")
    print(f"MULTI-CLIENT THROUGHPUT TEST")
    print(f"{'='*70}")
    print(f"Total reports: {total_reports:,}")
    print(f"Number of clients: {num_clients}")
    print(f"Batch size per client: {batch_size:,}")
    print(f"Target: >5000 reports/sec")
    print(f"{'='*70}\n")
    
    # Generate all reports
    print("Generating test reports...")
    all_reports = [generate_test_report(i) for i in range(total_reports)]
    
    # Distribute reports across clients
    reports_per_client = total_reports // num_clients
    client_batches = []
    
    for client_id in range(num_clients):
        start_idx = client_id * reports_per_client
        end_idx = start_idx + reports_per_client if client_id < num_clients - 1 else total_reports
        client_reports = all_reports[start_idx:end_idx]
        
        # Split into batches
        batches = []
        for i in range(0, len(client_reports), batch_size):
            batches.append(client_reports[i:i + batch_size])
        client_batches.append((client_id, batches))
    
    print(f"Sending from {num_clients} clients in parallel...\n")
    
    start_time = time.time()
    all_results = []
    
    def run_client(client_id: int, batches: List[List[Dict]]):
        """Run a single client"""
        client_results = []
        for i, batch in enumerate(batches, 1):
            result = send_bulk_request(api_url, batch, i)
            result['client_id'] = client_id
            client_results.append(result)
        return client_results
    
    # Run clients in parallel
    with ThreadPoolExecutor(max_workers=num_clients) as executor:
        futures = {executor.submit(run_client, client_id, batches): client_id 
                  for client_id, batches in client_batches}
        
        for future in as_completed(futures):
            client_id = futures[future]
            try:
                results = future.result()
                all_results.extend(results)
                print(f"Client {client_id} completed: {len(results)} batches")
            except Exception as e:
                print(f"Client {client_id} failed: {e}")
    
    total_time = time.time() - start_time
    
    # Calculate statistics
    total_successful = sum(r.get('successful', 0) for r in all_results if r.get('success'))
    total_failed = sum(r.get('failed', 0) for r in all_results if r.get('success'))
    overall_throughput = total_reports / total_time if total_time > 0 else 0
    
    print(f"\n{'='*70}")
    print(f"RESULTS - Multi-Client")
    print(f"{'='*70}")
    print(f"Total reports: {total_reports:,}")
    print(f"Number of clients: {num_clients}")
    print(f"Successful: {total_successful:,}")
    print(f"Failed: {total_failed:,}")
    print(f"Total time: {total_time:.2f} seconds")
    print(f"Overall throughput: {overall_throughput:.0f} reports/sec")
    print(f"Target met: {'YES' if overall_throughput > 5000 else 'NO'} (>5000 reports/sec)")
    print(f"{'='*70}\n")
    
    return {
        "total_reports": total_reports,
        "num_clients": num_clients,
        "successful": total_successful,
        "failed": total_failed,
        "total_time": total_time,
        "throughput": overall_throughput,
        "target_met": overall_throughput > 5000
    }


def main():
    parser = argparse.ArgumentParser(description='Benchmark indexing throughput')
    parser.add_argument('--api-url', type=str, default='http://localhost:8000',
                       help='API URL (default: http://localhost:8000)')
    parser.add_argument('--mode', type=str, choices=['single', 'multi', 'both'],
                       default='both', help='Test mode')
    parser.add_argument('--total', type=int, default=10000,
                       help='Total reports to send (default: 10000)')
    parser.add_argument('--batch-size', type=int, default=1000,
                       help='Batch size (default: 1000)')
    parser.add_argument('--clients', type=int, default=5,
                       help='Number of clients for multi-client test (default: 5)')
    
    args = parser.parse_args()
    
    # Test API connection
    try:
        response = requests.get(f"{args.api_url}/health", timeout=5)
        if response.status_code != 200:
            print(f"API health check failed: HTTP {response.status_code}")
            return
    except Exception as e:
        print(f"Cannot connect to API at {args.api_url}: {e}")
        return
    
    print("API is reachable")
    
    results = {}
    
    if args.mode in ['single', 'both']:
        results['single'] = single_client_test(
            args.api_url, 
            args.total, 
            args.batch_size
        )
    
    if args.mode in ['multi', 'both']:
        results['multi'] = multi_client_test(
            args.api_url,
            args.total,
            args.clients,
            args.batch_size
        )
    
    # Save results
    with open('throughput_benchmark_results.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    print("Results saved to throughput_benchmark_results.json")


if __name__ == '__main__':
    main()

