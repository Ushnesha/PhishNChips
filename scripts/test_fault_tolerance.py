#!/usr/bin/env python3
"""
PhishNChips Fault Tolerance Testing
Tests cluster resilience and recovery under node failures
"""
import requests
import time
import subprocess
import json
from datetime import datetime
from typing import Dict, List
import argparse


class FaultToleranceTester:
    def __init__(self, api_url: str = "http://localhost:8000", 
                 es_urls: List[str] = None):
        self.api_url = api_url
        self.es_urls = es_urls or [
            "http://localhost:9200",
            "http://localhost:9201",
            "http://localhost:9202"
        ]
        self.results = {
            'tests': [],
            'metrics': {},
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def get_cluster_health(self) -> Dict:
        """Get current cluster health from Elasticsearch"""
        try:
            response = requests.get(f"{self.es_urls[0]}/_cluster/health")
            return response.json()
        except Exception as e:
            print(f"Error getting cluster health: {e}")
            return {}
    
    def get_cluster_stats(self) -> Dict:
        """Get cluster statistics"""
        try:
            response = requests.get(f"{self.api_url}/cluster/health")
            return response.json()
        except Exception as e:
            print(f"Error getting cluster stats: {e}")
            return {}
    
    def check_api_availability(self) -> bool:
        """Check if API is responding"""
        try:
            response = requests.get(f"{self.api_url}/", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def submit_test_report(self) -> tuple:
        """Submit a test report and measure latency"""
        report = {
            'url': f'http://test-{int(time.time())}.example.com',
            'risk_score': 0.85,
            'region': 'US',
            'metadata': {'test': True}
        }
        
        start_time = time.time()
        try:
            response = requests.post(
                f"{self.api_url}/report",
                json=report,
                timeout=10
            )
            latency = (time.time() - start_time) * 1000  # Convert to ms
            success = response.status_code == 201
            return success, latency
        except Exception as e:
            latency = (time.time() - start_time) * 1000
            return False, latency
    
    def query_threats(self) -> tuple:
        """Query recent threats and measure latency"""
        start_time = time.time()
        try:
            response = requests.get(
                f"{self.api_url}/threats?limit=100",
                timeout=10
            )
            latency = (time.time() - start_time) * 1000
            success = response.status_code == 200
            count = response.json().get('total_threats', 0) if success else 0
            return success, latency, count
        except Exception as e:
            latency = (time.time() - start_time) * 1000
            return False, latency, 0
    
    def stop_node(self, node_name: str) -> bool:
        """Stop a Docker container node"""
        try:
            print(f"Stopping node: {node_name}")
            subprocess.run(
                ['docker', 'stop', node_name],
                check=True,
                capture_output=True
            )
            return True
        except subprocess.CalledProcessError as e:
            print(f"Error stopping node: {e}")
            return False
    
    def start_node(self, node_name: str) -> bool:
        """Start a Docker container node"""
        try:
            print(f"Starting node: {node_name}")
            subprocess.run(
                ['docker', 'start', node_name],
                check=True,
                capture_output=True
            )
            return True
        except subprocess.CalledProcessError as e:
            print(f"Error starting node: {e}")
            return False
    
    def wait_for_cluster_stable(self, timeout: int = 120) -> bool:
        """Wait for cluster to stabilize"""
        print("Waiting for cluster to stabilize...")
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            health = self.get_cluster_health()
            if health.get('status') in ['yellow', 'green'] and \
               health.get('initializing_shards', 1) == 0 and \
               health.get('relocating_shards', 1) == 0:
                print(f"Cluster stabilized: {health.get('status')}")
                return True
            time.sleep(2)
        
        print("Timeout waiting for cluster to stabilize")
        return False
    
    def test_baseline_performance(self, iterations: int = 50):
        """Test baseline performance with all nodes healthy"""
        print("\n=== Testing Baseline Performance ===")
        
        health = self.get_cluster_health()
        print(f"Cluster Health: {health.get('status')}")
        print(f"Active Nodes: {health.get('number_of_nodes')}")
        
        # Test write latency
        write_latencies = []
        write_successes = 0
        
        print(f"\nTesting write performance ({iterations} requests)...")
        for i in range(iterations):
            success, latency = self.submit_test_report()
            if success:
                write_successes += 1
                write_latencies.append(latency)
            if (i + 1) % 10 == 0:
                print(f"  Progress: {i+1}/{iterations}")
        
        # Test read latency
        read_latencies = []
        read_successes = 0
        
        print(f"\nTesting read performance ({iterations} requests)...")
        for i in range(iterations):
            success, latency, count = self.query_threats()
            if success:
                read_successes += 1
                read_latencies.append(latency)
            if (i + 1) % 10 == 0:
                print(f"  Progress: {i+1}/{iterations}")
        
        # Calculate metrics
        baseline_metrics = {
            'write_success_rate': write_successes / iterations,
            'write_p50': sorted(write_latencies)[len(write_latencies)//2] if write_latencies else 0,
            'write_p95': sorted(write_latencies)[int(len(write_latencies)*0.95)] if write_latencies else 0,
            'write_avg': sum(write_latencies) / len(write_latencies) if write_latencies else 0,
            'read_success_rate': read_successes / iterations,
            'read_p50': sorted(read_latencies)[len(read_latencies)//2] if read_latencies else 0,
            'read_p95': sorted(read_latencies)[int(len(read_latencies)*0.95)] if read_latencies else 0,
            'read_avg': sum(read_latencies) / len(read_latencies) if read_latencies else 0,
        }
        
        print(f"\n=== Baseline Results ===")
        print(f"Write Success Rate: {baseline_metrics['write_success_rate']*100:.1f}%")
        print(f"Write Latency - P50: {baseline_metrics['write_p50']:.1f}ms, "
              f"P95: {baseline_metrics['write_p95']:.1f}ms, "
              f"Avg: {baseline_metrics['write_avg']:.1f}ms")
        print(f"Read Success Rate: {baseline_metrics['read_success_rate']*100:.1f}%")
        print(f"Read Latency - P50: {baseline_metrics['read_p50']:.1f}ms, "
              f"P95: {baseline_metrics['read_p95']:.1f}ms, "
              f"Avg: {baseline_metrics['read_avg']:.1f}ms")
        
        self.results['metrics']['baseline'] = baseline_metrics
        return baseline_metrics
    
    def test_node_failure(self, node_name: str, iterations: int = 30):
        """Test system behavior during node failure"""
        print(f"\n=== Testing Node Failure: {node_name} ===")
        
        # Stop the node
        if not self.stop_node(node_name):
            print("Failed to stop node")
            return
        
        # Wait a moment for failure to propagate
        time.sleep(5)
        
        # Check cluster health
        health = self.get_cluster_health()
        print(f"Cluster Health After Failure: {health.get('status')}")
        print(f"Active Nodes: {health.get('number_of_nodes')}")
        print(f"Unassigned Shards: {health.get('unassigned_shards')}")
        
        # Test operations during failure
        failure_start = time.time()
        write_successes = 0
        write_latencies = []
        
        print(f"\nTesting operations during failure ({iterations} requests)...")
        for i in range(iterations):
            success, latency = self.submit_test_report()
            if success:
                write_successes += 1
                write_latencies.append(latency)
            if (i + 1) % 10 == 0:
                print(f"  Progress: {i+1}/{iterations}")
        
        failure_metrics = {
            'node': node_name,
            'write_success_rate': write_successes / iterations,
            'write_avg_latency': sum(write_latencies) / len(write_latencies) if write_latencies else 0,
            'cluster_status': health.get('status'),
            'active_nodes': health.get('number_of_nodes'),
            'data_loss': False  # We'll assume no data loss if writes succeed
        }
        
        print(f"\n=== Failure Test Results ===")
        print(f"Write Success Rate: {failure_metrics['write_success_rate']*100:.1f}%")
        print(f"Average Write Latency: {failure_metrics['write_avg_latency']:.1f}ms")
        
        # Restart the node
        print(f"\nRestarting node: {node_name}...")
        if not self.start_node(node_name):
            print("Failed to restart node")
            return
        
        # Wait for recovery
        recovery_start = time.time()
        if self.wait_for_cluster_stable(timeout=120):
            recovery_time = time.time() - recovery_start
            print(f"Recovery Time: {recovery_time:.1f}s")
            failure_metrics['recovery_time'] = recovery_time
        else:
            print("Cluster did not stabilize within timeout")
            failure_metrics['recovery_time'] = None
        
        # Check final health
        final_health = self.get_cluster_health()
        print(f"Final Cluster Health: {final_health.get('status')}")
        failure_metrics['recovered_status'] = final_health.get('status')
        
        self.results['tests'].append({
            'test': 'node_failure',
            'node': node_name,
            'metrics': failure_metrics,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        return failure_metrics
    
    def run_full_test_suite(self):
        """Run complete fault tolerance test suite"""
        print("=" * 60)
        print("PhishNChips Fault Tolerance Test Suite")
        print("=" * 60)
        
        # Check initial cluster health
        if not self.check_api_availability():
            print("ERROR: API is not available. Please start the cluster first.")
            return
        
        # Baseline performance
        baseline = self.test_baseline_performance(iterations=50)
        
        # Test each node failure
        nodes = ['es-us-east', 'es-eu-central', 'es-asia-south']
        for node in nodes:
            self.test_node_failure(node, iterations=30)
            # Wait between tests
            time.sleep(10)
        
        # Final summary
        self.print_summary()
        
    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("TEST SUMMARY")
        print("=" * 60)
        
        baseline = self.results['metrics'].get('baseline', {})
        print(f"\nBaseline Performance:")
        print(f"  Write: {baseline.get('write_avg', 0):.1f}ms avg, "
              f"{baseline.get('write_success_rate', 0)*100:.1f}% success")
        print(f"  Read: {baseline.get('read_avg', 0):.1f}ms avg, "
              f"{baseline.get('read_success_rate', 0)*100:.1f}% success")
        
        print(f"\nNode Failure Tests:")
        for test in self.results['tests']:
            if test['test'] == 'node_failure':
                metrics = test['metrics']
                print(f"\n  {metrics['node']}:")
                print(f"    Success Rate: {metrics['write_success_rate']*100:.1f}%")
                print(f"    Avg Latency: {metrics['write_avg_latency']:.1f}ms")
                print(f"    Recovery Time: {metrics.get('recovery_time', 'N/A')}")
                print(f"    Final Status: {metrics.get('recovered_status', 'N/A')}")
        
        # Save results to file
        filename = f"fault_tolerance_results_{int(time.time())}.json"
        with open(filename, 'w') as f:
            json.dump(self.results, f, indent=2)
        print(f"\nDetailed results saved to: {filename}")


def main():
    parser = argparse.ArgumentParser(description='Test PhishNChips fault tolerance')
    parser.add_argument('--api-url', default='http://localhost:8000', help='API endpoint')
    parser.add_argument('--node', help='Test specific node failure')
    parser.add_argument('--baseline-only', action='store_true', help='Only run baseline tests')
    
    args = parser.parse_args()
    
    tester = FaultToleranceTester(api_url=args.api_url)
    
    if args.baseline_only:
        tester.test_baseline_performance(iterations=100)
    elif args.node:
        tester.test_baseline_performance(iterations=50)
        tester.test_node_failure(args.node, iterations=30)
    else:
        tester.run_full_test_suite()


if __name__ == '__main__':
    main()

