#!/usr/bin/env python3
"""
Measure Data Availability During Failure
Calculates the percentage of time data remains queryable under node failures.

Targets:
- > 99.9% availability with 1 node failure
- > 95% availability with 2 nodes failure

This validates DDS fault tolerance capabilities.
"""
import requests
import time
import json
import argparse
from datetime import datetime
from typing import Dict, List, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import subprocess
import sys
from pathlib import Path

# Add backend to path for config import
backend_path = Path(__file__).parent.parent / 'backend'
sys.path.insert(0, str(backend_path))

from elasticsearch import Elasticsearch
from config import es_config


class DataAvailabilityMeasurer:
    def __init__(self, api_url: str = "http://localhost:8000", 
                 query_interval: float = 0.5,
                 test_duration: int = 300):
        """
        Initialize data availability measurer
        
        Args:
            api_url: API endpoint URL
            query_interval: Time between queries (seconds)
            test_duration: Total test duration (seconds)
        """
        self.api_url = api_url
        self.query_interval = query_interval
        self.test_duration = test_duration
        self.es_client = None
        self.results = {
            'test_start': datetime.utcnow().isoformat(),
            'scenarios': []
        }
        
        # Initialize ES client
        try:
            client_args = es_config.get_client_args()
            self.es_client = Elasticsearch(**client_args)
            if not self.es_client.ping():
                raise Exception("Cannot connect to Elasticsearch")
            print(f"✓ Connected to Elasticsearch")
        except Exception as e:
            print(f"⚠ Warning: Could not connect to Elasticsearch directly: {e}")
            print("  Will use API endpoint for queries")
    
    def check_data_availability(self) -> Tuple[bool, float, str]:
        """
        Check if data is queryable
        
        Returns:
            (success, latency_ms, error_message)
        """
        start_time = time.time()
        
        # Try multiple query types to ensure data is truly available
        queries = [
            # Query 1: Count documents
            self._query_count,
            # Query 2: Search recent documents
            self._query_search,
            # Query 3: Aggregation query
            self._query_aggregation
        ]
        
        errors = []
        for query_func in queries:
            try:
                success, latency, error = query_func()
                if not success:
                    errors.append(error)
                    return (False, latency, error)
            except Exception as e:
                errors.append(str(e))
                latency = (time.time() - start_time) * 1000
                return (False, latency, str(e))
        
        latency = (time.time() - start_time) * 1000
        return (True, latency, None)
    
    def _query_count(self) -> Tuple[bool, float, str]:
        """Query 1: Count documents"""
        try:
            if self.es_client:
                start = time.time()
                result = self.es_client.count(index='phish-*')
                latency = (time.time() - start) * 1000
                if 'count' in result:
                    return (True, latency, None)
                return (False, latency, "Count query returned invalid result")
            else:
                # Use API endpoint
                start = time.time()
                response = requests.get(
                    f"{self.api_url}/search?size=0",
                    timeout=5
                )
                latency = (time.time() - start) * 1000
                if response.status_code == 200:
                    return (True, latency, None)
                return (False, latency, f"API returned {response.status_code}")
        except Exception as e:
            latency = (time.time() - start) * 1000 if 'start' in locals() else 0
            return (False, latency, str(e))
    
    def _query_search(self) -> Tuple[bool, float, str]:
        """Query 2: Search for documents"""
        try:
            if self.es_client:
                start = time.time()
                result = self.es_client.search(
                    index='phish-*',
                    size=10,
                    query={"match_all": {}}
                )
                latency = (time.time() - start) * 1000
                if 'hits' in result:
                    return (True, latency, None)
                return (False, latency, "Search query returned invalid result")
            else:
                # Use API endpoint
                start = time.time()
                response = requests.get(
                    f"{self.api_url}/search?size=10",
                    timeout=5
                )
                latency = (time.time() - start) * 1000
                if response.status_code == 200:
                    return (True, latency, None)
                return (False, latency, f"API returned {response.status_code}")
        except Exception as e:
            latency = (time.time() - start) * 1000 if 'start' in locals() else 0
            return (False, latency, str(e))
    
    def _query_aggregation(self) -> Tuple[bool, float, str]:
        """Query 3: Aggregation query"""
        try:
            if self.es_client:
                start = time.time()
                result = self.es_client.search(
                    index='phish-*',
                    size=0,
                    aggs={
                        "by_region": {
                            "terms": {"field": "region.keyword", "size": 10}
                        }
                    }
                )
                latency = (time.time() - start) * 1000
                if 'aggregations' in result:
                    return (True, latency, None)
                return (False, latency, "Aggregation query returned invalid result")
            else:
                # Use API endpoint (simpler query)
                start = time.time()
                response = requests.get(
                    f"{self.api_url}/hotspots",
                    timeout=5
                )
                latency = (time.time() - start) * 1000
                if response.status_code == 200:
                    return (True, latency, None)
                return (False, latency, f"API returned {response.status_code}")
        except Exception as e:
            latency = (time.time() - start) * 1000 if 'start' in locals() else 0
            return (False, latency, str(e))
    
    def get_cluster_nodes(self) -> List[str]:
        """Get list of cluster node names"""
        try:
            if self.es_client:
                nodes = self.es_client.cat.nodes(format='json', h='name')
                return [node['name'] for node in nodes]
            else:
                # Try to get from API
                response = requests.get(f"{self.api_url}/cluster/health", timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    # For ES Cloud, we can't directly stop nodes
                    # Return placeholder for simulation
                    return ['node-1', 'node-2', 'node-3']
        except Exception as e:
            print(f"Warning: Could not get node list: {e}")
            return []
    
    def simulate_node_failure_cloud(self, num_nodes: int = 1) -> bool:
        """
        Simulate node failure for ES Cloud using allocation exclude
        
        Note: This doesn't actually stop nodes, but excludes them from allocation
        """
        try:
            if not self.es_client:
                return False
            
            nodes = self.es_client.cat.nodes(format='json', h='name')
            if len(nodes) < num_nodes:
                print(f"Error: Cluster has {len(nodes)} nodes, cannot fail {num_nodes}")
                return False
            
            # Get node names to exclude
            nodes_to_exclude = [nodes[i]['name'] for i in range(num_nodes)]
            exclude_names = ','.join(nodes_to_exclude)
            
            print(f"Excluding {num_nodes} node(s) from allocation: {exclude_names}")
            
            # Exclude nodes from allocation
            self.es_client.cluster.put_settings(
                body={
                    'persistent': {
                        'cluster.routing.allocation.exclude._name': exclude_names
                    }
                }
            )
            
            # Wait for shards to relocate
            print("Waiting for shards to relocate...")
            time.sleep(15)
            
            return True
        except Exception as e:
            print(f"Error simulating node failure: {e}")
            return False
    
    def restore_nodes_cloud(self) -> bool:
        """Restore excluded nodes"""
        try:
            if not self.es_client:
                return False
            
            # Remove exclusion
            self.es_client.cluster.put_settings(
                body={
                    'persistent': {
                        'cluster.routing.allocation.exclude._name': ''
                    }
                }
            )
            
            print("Restored node allocation")
            time.sleep(10)  # Wait for reallocation
            return True
        except Exception as e:
            print(f"Error restoring nodes: {e}")
            return False
    
    def simulate_node_failure_local(self, node_names: List[str]) -> bool:
        """Simulate node failure for local Docker deployment"""
        try:
            for node_name in node_names:
                print(f"Stopping node: {node_name}")
                result = subprocess.run(
                    ['docker', 'stop', node_name],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                if result.returncode != 0:
                    print(f"Warning: Failed to stop {node_name}: {result.stderr}")
                    return False
            
            # Wait for cluster to detect failure
            print("Waiting for cluster to detect failure...")
            time.sleep(10)
            return True
        except Exception as e:
            print(f"Error stopping nodes: {e}")
            return False
    
    def restore_nodes_local(self, node_names: List[str]) -> bool:
        """Restore stopped nodes"""
        try:
            for node_name in node_names:
                print(f"Starting node: {node_name}")
                result = subprocess.run(
                    ['docker', 'start', node_name],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                if result.returncode != 0:
                    print(f"Warning: Failed to start {node_name}: {result.stderr}")
            
            # Wait for cluster to recover
            print("Waiting for cluster to recover...")
            time.sleep(15)
            return True
        except Exception as e:
            print(f"Error starting nodes: {e}")
            return False
    
    def measure_availability_during_failure(self, 
                                           num_failed_nodes: int = 1,
                                           failure_nodes: List[str] = None) -> Dict:
        """
        Measure data availability during node failure
        
        Args:
            num_failed_nodes: Number of nodes to fail (1 or 2)
            failure_nodes: Specific node names to fail (for local Docker)
        
        Returns:
            Dictionary with availability metrics
        """
        print(f"\n{'='*80}")
        print(f"MEASURING DATA AVAILABILITY DURING {num_failed_nodes}-NODE FAILURE")
        print(f"{'='*80}")
        
        is_cloud = es_config.is_cloud()
        
        # Baseline: Measure availability before failure
        print("\n[1] BASELINE MEASUREMENT (Before Failure)")
        print("-" * 80)
        baseline_queries = 20
        baseline_success = 0
        baseline_latencies = []
        
        for i in range(baseline_queries):
            success, latency, error = self.check_data_availability()
            if success:
                baseline_success += 1
                baseline_latencies.append(latency)
            if (i + 1) % 5 == 0:
                print(f"  Baseline query {i+1}/{baseline_queries}: "
                      f"{baseline_success}/{i+1} successful")
            time.sleep(self.query_interval)
        
        baseline_availability = baseline_success / baseline_queries
        baseline_avg_latency = sum(baseline_latencies) / len(baseline_latencies) if baseline_latencies else 0
        
        print(f"\nBaseline Results:")
        print(f"  Availability: {baseline_availability*100:.2f}%")
        print(f"  Average Latency: {baseline_avg_latency:.2f}ms")
        
        # Simulate failure
        print(f"\n[2] SIMULATING {num_failed_nodes}-NODE FAILURE")
        print("-" * 80)
        
        if is_cloud:
            if not self.simulate_node_failure_cloud(num_failed_nodes):
                return {
                    'error': 'Failed to simulate node failure',
                    'availability': 0.0
                }
        else:
            if not failure_nodes:
                # Get node names automatically
                nodes = self.get_cluster_nodes()
                if len(nodes) < num_failed_nodes:
                    return {
                        'error': f'Not enough nodes ({len(nodes)}) to fail {num_failed_nodes}',
                        'availability': 0.0
                    }
                failure_nodes = nodes[:num_failed_nodes]
            
            if not self.simulate_node_failure_local(failure_nodes):
                return {
                    'error': 'Failed to stop nodes',
                    'availability': 0.0
                }
        
        # Measure availability during failure
        print(f"\n[3] MEASURING AVAILABILITY DURING FAILURE")
        print("-" * 80)
        print(f"Duration: {self.test_duration} seconds")
        print(f"Query interval: {self.query_interval} seconds")
        print(f"Expected queries: ~{int(self.test_duration / self.query_interval)}")
        print()
        
        failure_start = time.time()
        total_queries = 0
        successful_queries = 0
        failed_queries = 0
        latencies = []
        errors = []
        
        last_print_time = time.time()
        print_interval = 10  # Print status every 10 seconds
        
        try:
            while time.time() - failure_start < self.test_duration:
                success, latency, error = self.check_data_availability()
                total_queries += 1
                
                if success:
                    successful_queries += 1
                    latencies.append(latency)
                else:
                    failed_queries += 1
                    if error:
                        errors.append(error)
                
                # Print progress
                elapsed = time.time() - failure_start
                if time.time() - last_print_time >= print_interval:
                    current_availability = successful_queries / total_queries if total_queries > 0 else 0
                    print(f"  [{elapsed:.0f}s] Queries: {total_queries}, "
                          f"Success: {successful_queries}, "
                          f"Failed: {failed_queries}, "
                          f"Availability: {current_availability*100:.2f}%")
                    last_print_time = time.time()
                
                time.sleep(self.query_interval)
        
        except KeyboardInterrupt:
            print("\n\nTest interrupted by user")
        
        failure_duration = time.time() - failure_start
        
        # Calculate metrics
        availability = successful_queries / total_queries if total_queries > 0 else 0.0
        avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
        p95_latency = sorted(latencies)[int(len(latencies) * 0.95)] if len(latencies) > 0 else 0.0
        p99_latency = sorted(latencies)[int(len(latencies) * 0.99)] if len(latencies) > 0 else 0.0
        
        # Restore nodes
        print(f"\n[4] RESTORING NODES")
        print("-" * 80)
        if is_cloud:
            self.restore_nodes_cloud()
        else:
            if failure_nodes:
                self.restore_nodes_local(failure_nodes)
        
        # Wait for recovery
        print("Waiting for cluster recovery...")
        time.sleep(15)
        
        # Verify recovery
        print("\n[5] VERIFYING RECOVERY")
        print("-" * 80)
        recovery_queries = 10
        recovery_success = 0
        
        for i in range(recovery_queries):
            success, _, _ = self.check_data_availability()
            if success:
                recovery_success += 1
            time.sleep(self.query_interval)
        
        recovery_availability = recovery_success / recovery_queries
        
        # Compile results
        results = {
            'num_failed_nodes': num_failed_nodes,
            'test_duration_seconds': failure_duration,
            'baseline': {
                'availability': baseline_availability,
                'avg_latency_ms': baseline_avg_latency,
                'queries': baseline_queries
            },
            'during_failure': {
                'total_queries': total_queries,
                'successful_queries': successful_queries,
                'failed_queries': failed_queries,
                'availability_percent': availability * 100,
                'avg_latency_ms': avg_latency,
                'p95_latency_ms': p95_latency,
                'p99_latency_ms': p99_latency,
                'error_samples': errors[:10] if errors else []
            },
            'recovery': {
                'availability': recovery_availability,
                'queries': recovery_queries
            },
            'target_met': (
                (num_failed_nodes == 1 and availability >= 0.999) or
                (num_failed_nodes == 2 and availability >= 0.95)
            )
        }
        
        # Print summary
        print(f"\n{'='*80}")
        print(f"RESULTS - {num_failed_nodes}-NODE FAILURE")
        print(f"{'='*80}")
        print(f"Test Duration: {failure_duration:.1f} seconds")
        print(f"Total Queries: {total_queries}")
        print(f"Successful: {successful_queries}")
        print(f"Failed: {failed_queries}")
        print(f"\nData Availability: {availability*100:.3f}%")
        print(f"Target: {'>99.9%' if num_failed_nodes == 1 else '>95%'}")
        print(f"Target Met: {'✓ YES' if results['target_met'] else '✗ NO'}")
        print(f"\nLatency Metrics:")
        print(f"  Average: {avg_latency:.2f}ms")
        print(f"  P95: {p95_latency:.2f}ms")
        print(f"  P99: {p99_latency:.2f}ms")
        print(f"\nRecovery Availability: {recovery_availability*100:.2f}%")
        print(f"{'='*80}\n")
        
        return results
    
    def run_all_scenarios(self) -> Dict:
        """Run all failure scenarios"""
        print("\n" + "="*80)
        print("DATA AVAILABILITY MEASUREMENT - ALL SCENARIOS")
        print("="*80)
        
        scenarios = []
        
        # Scenario 1: 1-node failure
        print("\n" + "="*80)
        print("SCENARIO 1: 1-NODE FAILURE")
        print("="*80)
        result_1 = self.measure_availability_during_failure(num_failed_nodes=1)
        scenarios.append({
            'scenario': '1-node-failure',
            **result_1
        })
        
        # Wait between scenarios
        print("\nWaiting 30 seconds before next scenario...")
        time.sleep(30)
        
        # Scenario 2: 2-node failure (if cluster has enough nodes)
        nodes = self.get_cluster_nodes()
        if len(nodes) >= 3:
            print("\n" + "="*80)
            print("SCENARIO 2: 2-NODE FAILURE")
            print("="*80)
            result_2 = self.measure_availability_during_failure(num_failed_nodes=2)
            scenarios.append({
                'scenario': '2-node-failure',
                **result_2
            })
        else:
            print(f"\n⚠ Skipping 2-node failure test: Cluster has only {len(nodes)} nodes")
            scenarios.append({
                'scenario': '2-node-failure',
                'skipped': True,
                'reason': f'Cluster has only {len(nodes)} nodes'
            })
        
        self.results['scenarios'] = scenarios
        self.results['test_end'] = datetime.utcnow().isoformat()
        
        return self.results


def main():
    parser = argparse.ArgumentParser(
        description='Measure data availability during node failures'
    )
    parser.add_argument(
        '--api-url',
        type=str,
        default='http://localhost:8000',
        help='API endpoint URL'
    )
    parser.add_argument(
        '--scenario',
        type=str,
        choices=['1-node', '2-node', 'all'],
        default='all',
        help='Failure scenario to test'
    )
    parser.add_argument(
        '--duration',
        type=int,
        default=300,
        help='Test duration in seconds (default: 300)'
    )
    parser.add_argument(
        '--query-interval',
        type=float,
        default=0.5,
        help='Time between queries in seconds (default: 0.5)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='data_availability_results.json',
        help='Output file for results'
    )
    parser.add_argument(
        '--nodes',
        type=str,
        nargs='+',
        help='Specific node names to fail (for local Docker)'
    )
    
    args = parser.parse_args()
    
    measurer = DataAvailabilityMeasurer(
        api_url=args.api_url,
        query_interval=args.query_interval,
        test_duration=args.duration
    )
    
    if args.scenario == 'all':
        results = measurer.run_all_scenarios()
    elif args.scenario == '1-node':
        results = {
            'test_start': datetime.utcnow().isoformat(),
            'scenarios': [{
                'scenario': '1-node-failure',
                **measurer.measure_availability_during_failure(
                    num_failed_nodes=1,
                    failure_nodes=args.nodes
                )
            }],
            'test_end': datetime.utcnow().isoformat()
        }
    elif args.scenario == '2-node':
        results = {
            'test_start': datetime.utcnow().isoformat(),
            'scenarios': [{
                'scenario': '2-node-failure',
                **measurer.measure_availability_during_failure(
                    num_failed_nodes=2,
                    failure_nodes=args.nodes
                )
            }],
            'test_end': datetime.utcnow().isoformat()
        }
    
    # Save results
    with open(args.output, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nResults saved to: {args.output}")
    
    # Print final summary
    print("\n" + "="*80)
    print("FINAL SUMMARY")
    print("="*80)
    for scenario in results['scenarios']:
        if 'skipped' in scenario:
            print(f"\n{scenario['scenario']}: SKIPPED - {scenario.get('reason', 'Unknown')}")
        else:
            avail = scenario.get('during_failure', {}).get('availability_percent', 0)
            target_met = scenario.get('target_met', False)
            print(f"\n{scenario['scenario']}:")
            print(f"  Availability: {avail:.3f}%")
            print(f"  Target Met: {'✓ YES' if target_met else '✗ NO'}")
    print("="*80)


if __name__ == '__main__':
    main()

