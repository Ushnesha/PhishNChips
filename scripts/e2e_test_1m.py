#!/usr/bin/env python3
"""
End-to-End Testing Suite with 1M Records
Demonstrates complete functionality of the PhishNChips distributed system
"""
import subprocess
import time
import json
import sys
from datetime import datetime
from elasticsearch import Elasticsearch
import argparse


class E2ETestSuite:
    def __init__(self, es_host='localhost:9200', record_count=1000000):
        self.es_host = es_host
        self.record_count = record_count
        self.es_client = Elasticsearch([f"http://{es_host}"])
        self.test_results = {}
        self.evidence_dir = "test_evidence"
        
    def log(self, message, level="INFO"):
        """Log test progress"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [{level}] {message}")
    
    def run_command(self, command, description):
        """Run a shell command and capture output"""
        self.log(f"Running: {description}")
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=3600
            )
            return result.returncode == 0, result.stdout, result.stderr
        except subprocess.TimeoutExpired:
            self.log(f"Command timed out: {command}", "ERROR")
            return False, "", "Timeout"
        except Exception as e:
            self.log(f"Command failed: {e}", "ERROR")
            return False, "", str(e)
    
    def check_cluster_health(self):
        """Check Elasticsearch cluster health"""
        self.log("="*80)
        self.log("PHASE 1: Cluster Health Check")
        self.log("="*80)
        
        try:
            health = self.es_client.cluster.health()
            
            self.log(f"Cluster Status: {health['status']}")
            self.log(f"Number of Nodes: {health['number_of_nodes']}")
            self.log(f"Active Shards: {health['active_shards']}")
            self.log(f"Relocating Shards: {health['relocating_shards']}")
            self.log(f"Unassigned Shards: {health['unassigned_shards']}")
            
            self.test_results['cluster_health'] = {
                'status': health['status'],
                'nodes': health['number_of_nodes'],
                'shards': health['active_shards'],
                'passed': health['status'] in ['green', 'yellow'] and health['number_of_nodes'] >= 3
            }
            
            if self.test_results['cluster_health']['passed']:
                self.log("✓ Cluster health check PASSED", "SUCCESS")
            else:
                self.log("✗ Cluster health check FAILED", "ERROR")
            
            return self.test_results['cluster_health']['passed']
            
        except Exception as e:
            self.log(f"Cluster health check failed: {e}", "ERROR")
            self.test_results['cluster_health'] = {'passed': False, 'error': str(e)}
            return False
    
    def load_data(self):
        """Load 1M records using bulk loader"""
        self.log("="*80)
        self.log(f"PHASE 2: Bulk Data Loading ({self.record_count:,} records)")
        self.log("="*80)
        
        start_time = time.time()
        
        command = (
            f"cd /Users/ushnesha/Documents/US\\ Admissions/Academic/Sem_1/"
            f"Distributed\\ database\\ Systems/Project/Proj_app && "
            f"python3 scripts/bulk_load_1m.py "
            f"--count {self.record_count} "
            f"--batch-size 2000 "
            f"--chunk-size 500 "
            f"--es-host {self.es_host} "
            f"--verify "
            f"--stats-file test_evidence/bulk_load_stats.json"
        )
        
        success, stdout, stderr = self.run_command(command, f"Bulk loading {self.record_count:,} records")
        
        load_time = time.time() - start_time
        
        if success:
            self.log(f"✓ Data loading completed in {load_time/60:.2f} minutes", "SUCCESS")
            
            # Parse stats
            try:
                with open('test_evidence/bulk_load_stats.json', 'r') as f:
                    stats = json.load(f)
                
                self.test_results['data_loading'] = {
                    'passed': True,
                    'records_loaded': stats['stats']['total_indexed'],
                    'time_seconds': stats['stats']['total_time_seconds'],
                    'throughput': stats['stats']['average_rate_per_sec']
                }
                
                self.log(f"  Records indexed: {stats['stats']['total_indexed']:,}")
                self.log(f"  Throughput: {stats['stats']['average_rate_per_sec']:.2f} docs/sec")
                
            except Exception as e:
                self.log(f"Could not parse stats: {e}", "WARNING")
                self.test_results['data_loading'] = {
                    'passed': True,
                    'time_seconds': load_time
                }
        else:
            self.log(f"✗ Data loading FAILED", "ERROR")
            self.log(f"Error: {stderr}", "ERROR")
            self.test_results['data_loading'] = {'passed': False, 'error': stderr}
            return False
        
        return True
    
    def test_query_performance(self):
        """Test query latency and performance"""
        self.log("="*80)
        self.log("PHASE 3: Query Performance Testing")
        self.log("="*80)
        
        test_queries = [
            {
                'name': 'Simple term query',
                'body': {'query': {'term': {'region': 'US'}}}
            },
            {
                'name': 'High-risk filter',
                'body': {'query': {'range': {'risk_score': {'gte': 0.8}}}}
            },
            {
                'name': 'Region aggregation',
                'body': {
                    'size': 0,
                    'aggs': {
                        'by_region': {
                            'terms': {'field': 'region'},
                            'aggs': {
                                'avg_risk': {'avg': {'field': 'risk_score'}},
                                'max_risk': {'max': {'field': 'risk_score'}}
                            }
                        }
                    }
                }
            },
            {
                'name': 'Risk histogram',
                'body': {
                    'size': 0,
                    'aggs': {
                        'risk_dist': {
                            'histogram': {
                                'field': 'risk_score',
                                'interval': 0.1
                            }
                        }
                    }
                }
            },
            {
                'name': 'Complex multi-region query',
                'body': {
                    'query': {
                        'bool': {
                            'must': [
                                {'range': {'risk_score': {'gte': 0.7}}},
                                {'terms': {'region': ['US', 'EU']}}
                            ]
                        }
                    },
                    'size': 100
                }
            }
        ]
        
        query_results = []
        
        for query_def in test_queries:
            self.log(f"Testing: {query_def['name']}")
            
            latencies = []
            for i in range(10):  # Run each query 10 times
                start = time.time()
                try:
                    result = self.es_client.search(
                        index='phish-*',
                        body=query_def['body'],
                        request_timeout=30
                    )
                    latency_ms = (time.time() - start) * 1000
                    latencies.append(latency_ms)
                except Exception as e:
                    self.log(f"  Query failed: {e}", "ERROR")
                    break
            
            if latencies:
                latencies.sort()
                avg_latency = sum(latencies) / len(latencies)
                p95_latency = latencies[int(len(latencies) * 0.95)]
                
                query_result = {
                    'name': query_def['name'],
                    'samples': len(latencies),
                    'avg_ms': avg_latency,
                    'p50_ms': latencies[len(latencies) // 2],
                    'p95_ms': p95_latency,
                    'max_ms': max(latencies)
                }
                
                query_results.append(query_result)
                
                self.log(f"  Avg: {avg_latency:.2f}ms | P50: {query_result['p50_ms']:.2f}ms | "
                        f"P95: {p95_latency:.2f}ms | Max: {query_result['max_ms']:.2f}ms")
        
        self.test_results['query_performance'] = {
            'passed': len(query_results) == len(test_queries),
            'queries': query_results
        }
        
        if self.test_results['query_performance']['passed']:
            self.log("✓ Query performance testing PASSED", "SUCCESS")
        else:
            self.log("✗ Some queries FAILED", "ERROR")
        
        return self.test_results['query_performance']['passed']
    
    def test_fault_tolerance(self):
        """Test fault tolerance by simulating node failure"""
        self.log("="*80)
        self.log("PHASE 4: Fault Tolerance Testing")
        self.log("="*80)
        
        try:
            # Get initial cluster state
            initial_health = self.es_client.cluster.health()
            initial_nodes = initial_health['number_of_nodes']
            
            self.log(f"Initial cluster state: {initial_nodes} nodes, status: {initial_health['status']}")
            
            # Stop one node
            self.log("Simulating node failure (stopping elasticsearch-asia)...")
            success, _, _ = self.run_command(
                "docker-compose stop elasticsearch-asia",
                "Stopping elasticsearch-asia node"
            )
            
            if not success:
                self.log("✗ Failed to stop node", "ERROR")
                return False
            
            # Wait for cluster to detect failure
            time.sleep(10)
            
            # Check cluster health during failure
            health_during_failure = self.es_client.cluster.health(wait_for_status='yellow', timeout='30s')
            
            self.log(f"Cluster during failure: {health_during_failure['number_of_nodes']} nodes, "
                    f"status: {health_during_failure['status']}")
            
            # Test if data is still accessible
            try:
                count = self.es_client.count(index='phish-*')['count']
                self.log(f"Data still accessible: {count:,} documents")
                data_available = True
            except Exception as e:
                self.log(f"Data access failed: {e}", "ERROR")
                data_available = False
            
            # Restart the node
            self.log("Restarting failed node...")
            success, _, _ = self.run_command(
                "docker-compose start elasticsearch-asia",
                "Restarting elasticsearch-asia node"
            )
            
            if not success:
                self.log("✗ Failed to restart node", "ERROR")
                return False
            
            # Wait for recovery
            self.log("Waiting for cluster recovery...")
            time.sleep(30)
            
            # Check final cluster state
            final_health = self.es_client.cluster.health(wait_for_status='green', timeout='60s')
            recovered = (final_health['number_of_nodes'] == initial_nodes and 
                        final_health['status'] == 'green')
            
            self.log(f"Final cluster state: {final_health['number_of_nodes']} nodes, "
                    f"status: {final_health['status']}")
            
            self.test_results['fault_tolerance'] = {
                'passed': recovered and data_available,
                'initial_nodes': initial_nodes,
                'nodes_during_failure': health_during_failure['number_of_nodes'],
                'final_nodes': final_health['number_of_nodes'],
                'data_available_during_failure': data_available,
                'cluster_recovered': recovered
            }
            
            if self.test_results['fault_tolerance']['passed']:
                self.log("✓ Fault tolerance testing PASSED", "SUCCESS")
            else:
                self.log("✗ Fault tolerance testing FAILED", "ERROR")
            
            return self.test_results['fault_tolerance']['passed']
            
        except Exception as e:
            self.log(f"Fault tolerance test error: {e}", "ERROR")
            self.test_results['fault_tolerance'] = {'passed': False, 'error': str(e)}
            return False
    
    def test_data_distribution(self):
        """Test data partitioning and distribution"""
        self.log("="*80)
        self.log("PHASE 5: Data Distribution Testing")
        self.log("="*80)
        
        try:
            # Check distribution across regional indices
            distribution = {}
            
            for region in ['us', 'eu', 'asia']:
                index = f'phish-{region}'
                count = self.es_client.count(index=index)['count']
                distribution[region] = count
                self.log(f"{index}: {count:,} documents")
            
            # Check global index
            global_count = self.es_client.count(index='phish-global')['count']
            distribution['global'] = global_count
            self.log(f"phish-global: {global_count:,} documents")
            
            # Check if distribution is relatively balanced
            regional_counts = [distribution['us'], distribution['eu'], distribution['asia']]
            avg_count = sum(regional_counts) / len(regional_counts)
            max_deviation = max(abs(c - avg_count) / avg_count for c in regional_counts)
            
            balanced = max_deviation < 0.2  # Within 20% of average
            
            self.log(f"Average regional count: {avg_count:,.0f}")
            self.log(f"Max deviation: {max_deviation*100:.1f}%")
            
            # Check shard distribution
            shards = self.es_client.cat.shards(index='phish-*', format='json')
            shard_distribution = {}
            
            for shard in shards:
                node = shard.get('node', 'unassigned')
                if node not in shard_distribution:
                    shard_distribution[node] = 0
                shard_distribution[node] += 1
            
            self.log("\nShard distribution across nodes:")
            for node, count in shard_distribution.items():
                self.log(f"  {node}: {count} shards")
            
            self.test_results['data_distribution'] = {
                'passed': balanced,
                'distribution': distribution,
                'shard_distribution': shard_distribution,
                'balanced': balanced
            }
            
            if balanced:
                self.log("✓ Data distribution testing PASSED", "SUCCESS")
            else:
                self.log("✗ Data distribution is imbalanced", "WARNING")
            
            return True
            
        except Exception as e:
            self.log(f"Data distribution test error: {e}", "ERROR")
            self.test_results['data_distribution'] = {'passed': False, 'error': str(e)}
            return False
    
    def generate_report(self):
        """Generate final test report"""
        self.log("="*80)
        self.log("FINAL TEST REPORT")
        self.log("="*80)
        
        report = {
            'timestamp': datetime.utcnow().isoformat(),
            'test_configuration': {
                'record_count': self.record_count,
                'es_host': self.es_host
            },
            'results': self.test_results
        }
        
        # Calculate overall pass/fail
        total_tests = len(self.test_results)
        passed_tests = sum(1 for r in self.test_results.values() if r.get('passed', False))
        
        self.log(f"\nTest Summary: {passed_tests}/{total_tests} phases passed")
        
        for phase, result in self.test_results.items():
            status = "✓ PASS" if result.get('passed', False) else "✗ FAIL"
            self.log(f"  {phase:30s} : {status}")
        
        # Save report
        report_file = 'test_evidence/e2e_test_report.json'
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2)
        
        self.log(f"\nFull report saved to: {report_file}")
        self.log("="*80)
        
        return passed_tests == total_tests
    
    def run_full_suite(self):
        """Run the complete end-to-end test suite"""
        self.log("="*80)
        self.log("PhishNChips End-to-End Test Suite")
        self.log(f"Testing with {self.record_count:,} records")
        self.log("="*80)
        
        # Create evidence directory
        subprocess.run("mkdir -p test_evidence", shell=True)
        
        # Run all test phases
        phases = [
            ('Cluster Health', self.check_cluster_health),
            ('Data Loading', self.load_data),
            ('Query Performance', self.test_query_performance),
            ('Data Distribution', self.test_data_distribution),
            ('Fault Tolerance', self.test_fault_tolerance)
        ]
        
        for phase_name, phase_func in phases:
            try:
                if not phase_func():
                    self.log(f"Phase '{phase_name}' failed, continuing...", "WARNING")
            except Exception as e:
                self.log(f"Phase '{phase_name}' error: {e}", "ERROR")
        
        # Generate final report
        success = self.generate_report()
        
        return success


def main():
    parser = argparse.ArgumentParser(description='End-to-end testing with 1M records')
    parser.add_argument('--count', type=int, default=1000000, help='Number of records to test with')
    parser.add_argument('--es-host', type=str, default='localhost:9200', help='Elasticsearch host')
    parser.add_argument('--skip-load', action='store_true', help='Skip data loading (use existing data)')
    
    args = parser.parse_args()
    
    suite = E2ETestSuite(es_host=args.es_host, record_count=args.count)
    
    success = suite.run_full_suite()
    
    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()

