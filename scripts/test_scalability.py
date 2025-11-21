#!/usr/bin/env python3
"""
PhishNChips Scalability Testing
Tests horizontal scalability by adding nodes and measuring performance improvements
"""
import requests
import time
import subprocess
import json
from datetime import datetime
from typing import Dict, List
import argparse
import concurrent.futures


class ScalabilityTester:
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.api_url = api_url
        self.results = []
    
    def get_cluster_stats(self) -> Dict:
        """Get cluster statistics"""
        try:
            response = requests.get(f"{self.api_url}/cluster/health", timeout=10)
            return response.json() if response.status_code == 200 else {}
        except:
            return {}
    
    def submit_report_batch(self, count: int) -> tuple:
        """Submit multiple reports and measure throughput"""
        from generate_data import generate_report
        
        start_time = time.time()
        successes = 0
        failures = 0
        
        for _ in range(count):
            report = generate_report()
            try:
                response = requests.post(
                    f"{self.api_url}/report",
                    json=report,
                    timeout=5
                )
                if response.status_code == 201:
                    successes += 1
                else:
                    failures += 1
            except:
                failures += 1
        
        elapsed = time.time() - start_time
        throughput = count / elapsed if elapsed > 0 else 0
        
        return successes, failures, elapsed, throughput
    
    def submit_concurrent(self, total_requests: int, workers: int = 10):
        """Submit reports concurrently to measure throughput"""
        from generate_data import generate_report
        
        def send_single_report():
            report = generate_report()
            try:
                response = requests.post(
                    f"{self.api_url}/report",
                    json=report,
                    timeout=10
                )
                return response.status_code == 201
            except:
                return False
        
        print(f"Sending {total_requests} requests with {workers} concurrent workers...")
        start_time = time.time()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            futures = [executor.submit(send_single_report) for _ in range(total_requests)]
            results = [f.result() for f in concurrent.futures.as_completed(futures)]
        
        elapsed = time.time() - start_time
        successes = sum(results)
        failures = len(results) - successes
        throughput = total_requests / elapsed if elapsed > 0 else 0
        
        return successes, failures, elapsed, throughput
    
    def query_performance_test(self, iterations: int = 100):
        """Test query performance"""
        latencies = []
        successes = 0
        
        print(f"Running {iterations} query tests...")
        for i in range(iterations):
            start = time.time()
            try:
                response = requests.get(f"{self.api_url}/threats?limit=100", timeout=10)
                latency = (time.time() - start) * 1000
                if response.status_code == 200:
                    successes += 1
                    latencies.append(latency)
            except:
                pass
            
            if (i + 1) % 20 == 0:
                print(f"  Progress: {i+1}/{iterations}")
        
        if latencies:
            latencies.sort()
            return {
                'success_rate': successes / iterations,
                'p50': latencies[len(latencies)//2],
                'p95': latencies[int(len(latencies)*0.95)],
                'p99': latencies[int(len(latencies)*0.99)],
                'avg': sum(latencies) / len(latencies),
                'min': min(latencies),
                'max': max(latencies)
            }
        return {}
    
    def test_configuration(self, config_name: str, requests_count: int = 500):
        """Test a specific cluster configuration"""
        print(f"\n{'='*60}")
        print(f"Testing Configuration: {config_name}")
        print(f"{'='*60}")
        
        # Get cluster stats
        stats = self.get_cluster_stats()
        nodes = stats.get('number_of_nodes', 0)
        print(f"Active Nodes: {nodes}")
        print(f"Cluster Status: {stats.get('status', 'unknown')}")
        
        # Test ingestion throughput
        print(f"\n--- Ingestion Throughput Test ---")
        print(f"Sending {requests_count} requests sequentially...")
        success, fail, elapsed, throughput = self.submit_report_batch(requests_count)
        
        print(f"Results:")
        print(f"  Successes: {success}")
        print(f"  Failures: {fail}")
        print(f"  Time: {elapsed:.2f}s")
        print(f"  Throughput: {throughput:.2f} reports/sec")
        
        # Test concurrent ingestion
        print(f"\n--- Concurrent Ingestion Test ---")
        concurrent_requests = 1000
        workers = 20
        c_success, c_fail, c_elapsed, c_throughput = self.submit_concurrent(
            concurrent_requests, workers
        )
        
        print(f"Results:")
        print(f"  Successes: {c_success}")
        print(f"  Failures: {c_fail}")
        print(f"  Time: {c_elapsed:.2f}s")
        print(f"  Throughput: {c_throughput:.2f} reports/sec")
        
        # Test query performance
        print(f"\n--- Query Performance Test ---")
        query_metrics = self.query_performance_test(iterations=100)
        
        if query_metrics:
            print(f"Results:")
            print(f"  Success Rate: {query_metrics['success_rate']*100:.1f}%")
            print(f"  P50 Latency: {query_metrics['p50']:.1f}ms")
            print(f"  P95 Latency: {query_metrics['p95']:.1f}ms")
            print(f"  P99 Latency: {query_metrics['p99']:.1f}ms")
            print(f"  Avg Latency: {query_metrics['avg']:.1f}ms")
        
        # Store results
        result = {
            'config_name': config_name,
            'nodes': nodes,
            'cluster_status': stats.get('status'),
            'ingestion': {
                'sequential_throughput': throughput,
                'sequential_success_rate': success / requests_count,
                'concurrent_throughput': c_throughput,
                'concurrent_success_rate': c_success / concurrent_requests
            },
            'query': query_metrics,
            'timestamp': datetime.utcnow().isoformat()
        }
        
        self.results.append(result)
        return result
    
    def add_node(self, node_name: str, node_config: Dict) -> bool:
        """Add a new node to the cluster (placeholder for actual implementation)"""
        print(f"Note: Adding nodes requires Docker Compose configuration updates")
        print(f"Please manually add node '{node_name}' and restart the cluster")
        return False
    
    def print_comparison(self):
        """Print comparison of all test results"""
        print("\n" + "="*60)
        print("SCALABILITY TEST COMPARISON")
        print("="*60)
        
        print(f"\n{'Configuration':<20} {'Nodes':<10} {'Throughput':<15} {'Query P95':<15}")
        print("-" * 60)
        
        for result in self.results:
            config = result['config_name']
            nodes = result['nodes']
            throughput = result['ingestion']['concurrent_throughput']
            query_p95 = result['query'].get('p95', 0)
            
            print(f"{config:<20} {nodes:<10} {throughput:>10.1f} r/s  {query_p95:>10.1f} ms")
        
        # Calculate improvements
        if len(self.results) >= 2:
            baseline = self.results[0]
            final = self.results[-1]
            
            baseline_throughput = baseline['ingestion']['concurrent_throughput']
            final_throughput = final['ingestion']['concurrent_throughput']
            throughput_improvement = ((final_throughput - baseline_throughput) / baseline_throughput * 100)
            
            baseline_latency = baseline['query'].get('p95', 0)
            final_latency = final['query'].get('p95', 0)
            latency_improvement = ((baseline_latency - final_latency) / baseline_latency * 100) if baseline_latency > 0 else 0
            
            print(f"\n{'='*60}")
            print(f"IMPROVEMENTS:")
            print(f"  Throughput: {throughput_improvement:+.1f}%")
            print(f"  Query Latency: {latency_improvement:+.1f}%")
        
        # Save results
        filename = f"scalability_results_{int(time.time())}.json"
        with open(filename, 'w') as f:
            json.dump(self.results, f, indent=2)
        print(f"\nDetailed results saved to: {filename}")


def main():
    parser = argparse.ArgumentParser(description='Test PhishNChips scalability')
    parser.add_argument('--api-url', default='http://localhost:8000', help='API endpoint')
    parser.add_argument('--requests', type=int, default=500, help='Number of test requests')
    
    args = parser.parse_args()
    
    tester = ScalabilityTester(api_url=args.api_url)
    
    print("=" * 60)
    print("PhishNChips Scalability Test Suite")
    print("=" * 60)
    print("\nThis test measures performance with different cluster configurations")
    print("Make sure your cluster is running with the desired configuration")
    print("\nRecommended test sequence:")
    print("  1. Test with 3-node cluster (baseline)")
    print("  2. Add a 4th node and retest")
    print("  3. Compare results\n")
    
    input("Press Enter to start baseline test with current cluster configuration...")
    
    # Test current configuration
    tester.test_configuration("3-node-cluster", requests_count=args.requests)
    
    # Print results
    tester.print_comparison()
    
    print("\n" + "="*60)
    print("Test completed!")
    print("\nTo test with more nodes:")
    print("  1. Update docker-compose.yml to add a 4th node")
    print("  2. Restart the cluster: docker-compose up -d")
    print("  3. Run this script again")
    print("="*60)


if __name__ == '__main__':
    main()

